"""Convert a checksum-pinned v1 release to Reader's packed v2 representation."""
from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
from itertools import groupby, zip_longest
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import zlib

from .learner import (
    APPLICATION_ID,
    MAX_EXPLAINER_BLOCK_BYTES,
    MAX_EXPLAINER_GLYPH_BYTES,
    MAX_KANJIDIC_COMPRESSED_BYTES,
    MAX_KANJIDIC_GLYPH_BYTES,
    MAX_LEARNER_DATABASE_BYTES,
    decode_lookup_payload,
    lookup_payload_rows,
    verify_integrity,
)
from .learner_kanjidic import compact_json

SOURCE_SCHEMA_VERSION = 1
READER_SCHEMA_VERSION = 2
GLYPHS_PER_BLOCK = 16
MAX_KANJIDIC_BLOCK_BYTES = 64 * 1024
EXPLAINER_TARGET_BYTES = 128 * 1024
EXPLAINER_TARGET_GLYPHS = 32


def _require_brotli():
    try:
        import brotli
    except ImportError as exc:
        raise ValueError("install the reader-pack extra (Brotli 1.2.0) to pack a Reader snapshot") from exc
    return brotli


def _manifest(connection, version):
    if (connection.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID
            or connection.execute("PRAGMA user_version").fetchone()[0] != version):
        raise ValueError(f"expected learner SQLite schema {version}")
    row = connection.execute("SELECT data FROM asset WHERE name='manifest.json'").fetchone()
    if row is None:
        raise ValueError("learner snapshot is missing its manifest")
    manifest = json.loads(row[0])
    if not isinstance(manifest, dict) or type(manifest.get("formatVersion")) is not int or manifest["formatVersion"] != version:
        raise ValueError(f"expected learner manifest formatVersion {version}")
    for field, table in (("dictionaryCharacters", "kanjidic_glyph"), ("glyphs", "explainer_glyph")):
        count = connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        if type(manifest.get(field)) is not int or manifest[field] != count or count == 0:
            raise ValueError(f"learner manifest count differs from {table}")
    return manifest


def _dictionary_records(connection):
    # Keep the scalar order explicit so grouping and parity do not depend on the query plan.
    rows = connection.execute("""
        SELECT scalar,decoded_size,
               CASE WHEN typeof(payload) = 'blob' AND length(payload) BETWEEN 1 AND ? THEN payload END
        FROM kanjidic_glyph ORDER BY scalar
    """, (MAX_KANJIDIC_COMPRESSED_BYTES,))
    for scalar, size, payload in rows:
        label = f"dictionary glyph U+{scalar:04X}"
        raw = decode_lookup_payload(payload, size, label, max_decoded=MAX_KANJIDIC_GLYPH_BYTES)
        record = json.loads(raw)
        if not isinstance(record, dict) or record.get("literal") != chr(scalar):
            raise ValueError(f"{label} does not match its index")
        yield scalar, raw


def _write_dictionary_block(connection, block_id, rows, data):
    packed = zlib.compress(data, level=6, wbits=-15)
    connection.execute("INSERT INTO kanjidic_block VALUES (?,?,?)", (block_id, len(data), packed))
    connection.executemany("INSERT INTO packed_kanjidic_glyph VALUES (?,?,?,?)", rows)


def _pack_dictionary(source, packed):
    packed.executescript(f"""
        CREATE TABLE kanjidic_block (
            id INTEGER PRIMARY KEY,
            decoded_size INTEGER NOT NULL CHECK(decoded_size BETWEEN 1 AND {MAX_KANJIDIC_BLOCK_BYTES}),
            payload BLOB NOT NULL
        );
        CREATE TABLE packed_kanjidic_glyph (
            scalar INTEGER PRIMARY KEY,
            decoded_size INTEGER NOT NULL CHECK(decoded_size BETWEEN 1 AND {MAX_KANJIDIC_GLYPH_BYTES}),
            block_id INTEGER NOT NULL REFERENCES kanjidic_block(id),
            byte_offset INTEGER NOT NULL CHECK(byte_offset BETWEEN 0 AND {MAX_KANJIDIC_BLOCK_BYTES - 1})
        );
    """)
    block_id, rows, data = 1, [], bytearray()
    for scalar, raw in _dictionary_records(source):
        if len(rows) == GLYPHS_PER_BLOCK or len(data) + len(raw) > MAX_KANJIDIC_BLOCK_BYTES:
            _write_dictionary_block(packed, block_id, rows, data)
            block_id += 1
            rows, data = [], bytearray()
        rows.append((scalar, len(raw), block_id, len(data)))
        data.extend(raw)
    if rows:
        _write_dictionary_block(packed, block_id, rows, data)

    # Referencing tables and views continue to resolve the same scalar key.
    # Legacy rename permits replacing the table without rewriting those views.
    packed.execute("PRAGMA legacy_alter_table=ON")
    packed.execute("DROP TABLE kanjidic_glyph")
    packed.execute("ALTER TABLE packed_kanjidic_glyph RENAME TO kanjidic_glyph")
    packed.execute("PRAGMA legacy_alter_table=OFF")
    if source.execute("SELECT 1 FROM sqlite_schema WHERE name='sqlite_stat1'").fetchone():
        # SQLite clears the old table's estimate on DROP. The scalar key and row count are unchanged.
        packed.executemany("INSERT INTO sqlite_stat1 VALUES (?,?,?)", source.execute(
            "SELECT tbl,idx,stat FROM sqlite_stat1 WHERE tbl='kanjidic_glyph'"
        ))


def _brotli_decode(codec, payload, size, label, *, limit):
    if (type(size) is not int or not 0 < size <= limit
            or not isinstance(payload, bytes) or not 0 < len(payload) <= limit):
        raise ValueError(f"invalid Brotli block sizes for {label}")
    try:
        decoder = codec.Decompressor()
        raw = decoder.process(payload, output_buffer_limit=size + 1)
        if len(raw) != size or not decoder.is_finished():
            raise ValueError(f"invalid decoded length or incomplete Brotli stream for {label}")
        return raw
    except codec.error as exc:
        raise ValueError(f"invalid Brotli stream for {label}") from exc


def _explanation_blocks(connection, decode):
    for block_id, size, payload in lookup_payload_rows(
        connection, "explainer_block", "id", MAX_EXPLAINER_BLOCK_BYTES,
    ):
        label = f"explainer block {block_id}"
        data = decode(payload, size, label)
        end = 0
        ranges = []
        for scalar, offset, length in connection.execute("""
            SELECT scalar,byte_offset,byte_length FROM explainer_glyph
            WHERE block_id=? ORDER BY byte_offset
        """, (block_id,)):
            if (type(offset) is not int or type(length) is not int or offset != end
                    or not 0 < length <= MAX_EXPLAINER_GLYPH_BYTES or offset + length > len(data)):
                raise ValueError(f"invalid explainer glyph range in {label}")
            end = offset + length
            record = json.loads(data[offset:end])
            if not isinstance(record, dict) or record.get("character") != chr(scalar):
                raise ValueError(f"explainer glyph U+{scalar:04X} does not match its index")
            ranges.append((scalar, offset, length))
        if end != len(data):
            raise ValueError(f"unindexed bytes in {label}")
        yield block_id, data, ranges


def _decode_source_explainer(payload, size, label):
    return decode_lookup_payload(payload, size, label, max_decoded=MAX_EXPLAINER_BLOCK_BYTES)


def _write_explainer_block(packed, block_id, data, codec):
    payload = codec.compress(data, quality=10, lgwin=18)
    packed.execute("""
        INSERT INTO explainer_block VALUES (?,?,?) ON CONFLICT(id) DO UPDATE
            SET decoded_size=excluded.decoded_size,payload=excluded.payload
    """, (block_id, len(data), payload))


def _pack_explanations(source, packed, codec):
    next_block_id = source.execute("SELECT max(id) FROM explainer_block").fetchone()[0] + 1
    for block_id, data, ranges in _explanation_blocks(source, _decode_source_explainer):
        if len(data) <= EXPLAINER_TARGET_BYTES and len(ranges) <= EXPLAINER_TARGET_GLYPHS:
            _write_explainer_block(packed, block_id, data, codec)
            continue
        start = 0
        glyphs = 0
        for scalar, offset, length in ranges:
            # One unusually large but legal glyph gets its own block.
            if glyphs and (glyphs == EXPLAINER_TARGET_GLYPHS or offset + length - start > EXPLAINER_TARGET_BYTES):
                _write_explainer_block(packed, block_id, data[start:offset], codec)
                block_id = next_block_id
                next_block_id += 1
                start = offset
                glyphs = 0
            packed.execute("UPDATE explainer_glyph SET block_id=?,byte_offset=? WHERE scalar=?",
                           (block_id, offset - start, scalar))
            glyphs += 1
        _write_explainer_block(packed, block_id, data[start:], codec)


def _packed_dictionary_records(connection):
    rows = connection.execute("""
        SELECT b.id,b.decoded_size,b.payload,g.scalar,g.decoded_size,g.byte_offset
        FROM kanjidic_block b LEFT JOIN kanjidic_glyph g ON g.block_id=b.id
        ORDER BY b.id,g.byte_offset
    """)
    for block_id, block_rows in groupby(rows, key=lambda row: row[0]):
        end = 0
        count = 0
        for _, size, payload, scalar, length, offset in block_rows:
            count += 1
            if count == 1:
                label = f"dictionary block {block_id}"
                if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_KANJIDIC_COMPRESSED_BYTES:
                    raise ValueError(f"invalid compressed size for {label}")
                data = decode_lookup_payload(payload, size, label, max_decoded=MAX_KANJIDIC_BLOCK_BYTES)
            if (scalar is None or type(offset) is not int or type(length) is not int or offset != end
                    or not 0 < length <= MAX_KANJIDIC_GLYPH_BYTES or offset + length > len(data)):
                raise ValueError(f"invalid glyph range in {label}")
            end = offset + length
            yield scalar, data[offset:end]
        if count > GLYPHS_PER_BLOCK or end != len(data):
            raise ValueError(f"unexpected glyph count or unindexed bytes in {label}")


def _assert_same_rows(source_rows, packed_rows, label):
    for before, after in zip_longest(source_rows, packed_rows):
        if before != after:
            raise ValueError(f"packed SQLite changed {label}")


def _verify_packed(source, packed, manifest, codec):
    verify_integrity(packed)
    if _manifest(packed, READER_SCHEMA_VERSION) != manifest:
        raise ValueError("packed SQLite changed manifest contents")
    _assert_same_rows(_dictionary_records(source), _packed_dictionary_records(packed), "dictionary records")

    def decode_explainer(payload, size, label):
        return _brotli_decode(codec, payload, size, label, limit=MAX_EXPLAINER_BLOCK_BYTES)

    # Some published v1 releases use 128-glyph blocks. Compare every indexed
    # record by scalar after rechunking rather than requiring the same block IDs.
    explanations = {
        scalar: data[offset:offset + length]
        for _, data, ranges in _explanation_blocks(source, _decode_source_explainer)
        for scalar, offset, length in ranges
    }
    for _, data, ranges in _explanation_blocks(packed, decode_explainer):
        for scalar, offset, length in ranges:
            if explanations.pop(scalar, None) != data[offset:offset + length]:
                raise ValueError(f"packed SQLite changed explainer glyph U+{scalar:04X}")
    if explanations:
        raise ValueError("packed SQLite omitted explainer glyphs")
    schema = """SELECT type,name,sql FROM sqlite_schema
                WHERE name NOT IN ('kanjidic_glyph','kanjidic_block') ORDER BY type,name"""
    _assert_same_rows(source.execute(schema), packed.execute(schema), "lookup schema and indexes")
    for kind, name, _ in source.execute(schema):
        if kind not in ("table", "view") or name in ("explainer_block", "explainer_glyph"):
            continue
        identifier = '"' + name.replace('"', '""') + '"'
        sql = f"SELECT * FROM {identifier}"
        if name == "asset":
            sql += " WHERE name <> 'manifest.json'"
        column_count = len(source.execute(sql + " LIMIT 0").description)
        sql += " ORDER BY " + ",".join(map(str, range(1, column_count + 1)))
        _assert_same_rows(source.execute(sql), packed.execute(sql), name)


def _read_snapshot(connection, raw):
    connection.deserialize(raw)
    connection.execute("PRAGMA trusted_schema=OFF")
    connection.execute("PRAGMA query_only=ON")


def pack_reader(source_path: Path, expected_sha256: str, output: Path) -> dict:
    """Write a verified SQLite, its transfer, and a receipt to a new output directory."""
    codec = _require_brotli()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
        raise ValueError("expected a complete source SQLite SHA-256")
    source_path = source_path.resolve(strict=True)
    for suffix in ("-wal", "-shm", "-journal"):
        if os.path.lexists(source_path.with_name(source_path.name + suffix)):
            raise ValueError("expected a standalone source SQLite without sidecars")
    with source_path.open("rb") as stream:
        original = stream.read(MAX_LEARNER_DATABASE_BYTES)
    if not 0 < len(original) < MAX_LEARNER_DATABASE_BYTES:
        raise ValueError("source SQLite exceeds the Reader size limit or is empty")
    source_digest = hashlib.sha256(original).hexdigest()
    if source_digest != expected_sha256.lower():
        raise ValueError(f"source SQLite checksum mismatch: {source_digest}")
    output = output.parent.resolve(strict=True) / output.name
    if os.path.lexists(output):
        raise FileExistsError(f"output directory already exists: {output}")

    with closing(sqlite3.connect(":memory:")) as source, closing(sqlite3.connect(":memory:")) as packed:
        _read_snapshot(source, original)
        verify_integrity(source)
        manifest = _manifest(source, SOURCE_SCHEMA_VERSION)
        manifest["formatVersion"] = READER_SCHEMA_VERSION
        packed.deserialize(original)
        packed.execute("PRAGMA foreign_keys=OFF")  # Validate again after replacing the referenced table.
        _pack_dictionary(source, packed)
        _pack_explanations(source, packed, codec)
        packed.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (compact_json(manifest).encode(),))
        packed.execute(f"PRAGMA user_version={READER_SCHEMA_VERSION}")
        packed.commit()
        packed.execute("VACUUM")
        installed = packed.serialize()
        if not 0 < len(installed) < MAX_LEARNER_DATABASE_BYTES:
            raise ValueError("packed SQLite exceeds the Reader size limit")
        _read_snapshot(packed, installed)
        _verify_packed(source, packed, manifest, codec)

    transfer = codec.compress(installed, quality=9, lgwin=24)
    if _brotli_decode(codec, transfer, len(installed), "SQLite transfer", limit=MAX_LEARNER_DATABASE_BYTES) != installed:
        raise ValueError("Brotli transfer did not round-trip to the packed SQLite")
    packed_digest = hashlib.sha256(installed).hexdigest()
    filename = f"manabi-kanji-{packed_digest}.sqlite"
    receipt = {
        "source": {"bytes": len(original), "sha256": source_digest},
        "sqlite": {"filename": filename, "bytes": len(installed), "sha256": packed_digest},
        "transfer": {"filename": f"{filename}.br", "bytes": len(transfer),
                     "sha256": hashlib.sha256(transfer).hexdigest()},
    }
    with tempfile.TemporaryDirectory(prefix=".reader-pack-", dir=output.parent) as scratch:
        staging = Path(scratch)
        (staging / filename).write_bytes(installed)
        (staging / f"{filename}.br").write_bytes(transfer)
        (staging / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        output.mkdir()  # Refuse to replace any existing destination, including a symlink.
        published = []
        try:
            for item in (filename, f"{filename}.br", "receipt.json"):
                destination = output / item
                os.link(staging / item, destination)
                published.append(destination)
        except OSError:
            for destination in published:
                destination.unlink()
            output.rmdir()
            raise
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="published v1 learner SQLite")
    parser.add_argument("--sha256", required=True, help="expected SHA-256 of the source SQLite")
    parser.add_argument("--output", required=True, type=Path, help="new directory for the two artifacts and receipt")
    args = parser.parse_args()
    try:
        receipt = pack_reader(args.source, args.sha256, args.output)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"reader-pack: {exc}\n")
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
