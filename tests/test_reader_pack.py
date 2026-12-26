from contextlib import closing
import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zlib

from kanjidb import reader_pack


def raw_deflate(data):
    return zlib.compress(data, level=6, wbits=-15)


def make_source(path):
    dictionary, explanations = {}, {}
    with closing(sqlite3.connect(path)) as conn:
        conn.executescript(f"""
            PRAGMA application_id={reader_pack.APPLICATION_ID};
            PRAGMA user_version=1;
            PRAGMA foreign_keys=ON;
            CREATE TABLE kanjidic_glyph (scalar INTEGER PRIMARY KEY, decoded_size INTEGER NOT NULL, payload BLOB NOT NULL);
            CREATE TABLE reading (reading TEXT PRIMARY KEY, scalar INTEGER REFERENCES kanjidic_glyph(scalar));
            CREATE VIEW lookup AS SELECT r.reading,g.scalar FROM reading r JOIN kanjidic_glyph g ON g.scalar=r.scalar;
            CREATE INDEX reading_scalar ON reading(scalar);
            CREATE TABLE explainer_block (id INTEGER PRIMARY KEY, decoded_size INTEGER NOT NULL, payload BLOB NOT NULL);
            CREATE TABLE explainer_glyph (scalar INTEGER PRIMARY KEY, block_id INTEGER REFERENCES explainer_block(id),
                                          byte_offset INTEGER NOT NULL, byte_length INTEGER NOT NULL);
            CREATE TABLE asset (name TEXT PRIMARY KEY,data BLOB NOT NULL) WITHOUT ROWID;
            INSERT INTO asset VALUES ('NOTICE.txt',x'4e4f54494345');
        """)
        block = bytearray()
        ranges = []
        for index in range(20):
            scalar = 0x4E00 + index
            literal = chr(scalar)
            dictionary[scalar] = json.dumps({"literal": literal, "other": "a" * (40000 if index >= 18 else 5)}).encode()
            explanations[scalar] = json.dumps({"character": literal, "geometry": "test" * 8000}).encode()
            conn.execute("INSERT INTO kanjidic_glyph VALUES (?,?,?)",
                         (scalar, len(dictionary[scalar]), raw_deflate(dictionary[scalar])))
            conn.execute("INSERT INTO reading VALUES (?,?)", (f"reading {index}", scalar))
            ranges.append((scalar, 1, len(block), len(explanations[scalar])))
            block.extend(explanations[scalar])
        conn.execute("INSERT INTO explainer_block VALUES (?,?,?)", (1, len(block), raw_deflate(block)))
        conn.executemany("INSERT INTO explainer_glyph VALUES (?,?,?,?)", ranges)
        manifest = {"formatVersion": 1, "generation": "0" * 64, "dictionaryCharacters": 20, "glyphs": 20}
        conn.execute("INSERT INTO asset VALUES ('manifest.json',?)", (json.dumps(manifest).encode(),))
        conn.execute("ANALYZE")
        conn.commit()
    return dictionary, explanations, manifest


@unittest.skipUnless(find_spec("brotli"), "install the optional Reader pack dependencies")
class ReaderPackTests(unittest.TestCase):
    def test_packs_and_reopens_all_records_deterministically(self):
        import brotli

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = root / "source.sqlite"
            dictionary, explanations, manifest = make_source(original)
            digest = hashlib.sha256(original.read_bytes()).hexdigest()
            output = root / "packed"
            receipt = reader_pack.pack_reader(original, digest, output)
            self.assertEqual(receipt, reader_pack.pack_reader(original, digest, root / "repeat"))
            self.assertEqual(receipt, json.loads((output / "receipt.json").read_bytes()))
            self.assertEqual(digest, hashlib.sha256(original.read_bytes()).hexdigest())
            installed = output / receipt["sqlite"]["filename"]
            transfer = (output / receipt["transfer"]["filename"]).read_bytes()
            self.assertEqual(installed.read_bytes(), brotli.decompress(transfer))
            self.assertEqual(receipt["transfer"]["sha256"], hashlib.sha256(transfer).hexdigest())
            self.assertEqual(receipt["sqlite"]["sha256"], hashlib.sha256(installed.read_bytes()).hexdigest())
            with closing(sqlite3.connect(installed.as_uri() + "?mode=ro", uri=True)) as conn:
                conn.execute("PRAGMA trusted_schema=OFF")
                self.assertEqual(conn.execute("PRAGMA user_version").fetchone(), (2,))
                self.assertEqual(conn.execute("SELECT data FROM asset WHERE name='NOTICE.txt'").fetchone(), (b"NOTICE",))
                new_manifest = conn.execute("SELECT data FROM asset WHERE name='manifest.json'").fetchone()[0]
                self.assertEqual(json.loads(new_manifest), manifest | {"formatVersion": 2})
                self.assertEqual(conn.execute("SELECT count(*) FROM lookup").fetchone(), (20,))
                sizes = [count for count, in conn.execute("""
                    SELECT count(*) FROM kanjidic_glyph GROUP BY block_id ORDER BY block_id
                """)]
                self.assertEqual(sizes, [16, 3, 1])
                self.assertEqual(conn.execute("SELECT count(*) FROM explainer_block").fetchone(), (5,))
                self.assertLessEqual(conn.execute("SELECT max(decoded_size) FROM explainer_block").fetchone()[0],
                                     reader_pack.EXPLAINER_TARGET_BYTES)
                rows = conn.execute("""
                    SELECT g.scalar,g.byte_offset,g.decoded_size,b.payload FROM kanjidic_glyph g
                    JOIN kanjidic_block b ON b.id=g.block_id
                """)
                self.assertEqual(dictionary, {scalar: zlib.decompress(payload, -15)[offset:offset + size]
                                              for scalar, offset, size, payload in rows})
                rows = conn.execute("""
                    SELECT g.scalar,g.byte_offset,g.byte_length,b.payload FROM explainer_glyph g
                    JOIN explainer_block b ON b.id=g.block_id
                """)
                self.assertEqual(explanations, {scalar: brotli.decompress(payload)[offset:offset + size]
                                                for scalar, offset, size, payload in rows})
            with self.assertRaises(FileExistsError):
                reader_pack.pack_reader(original, digest, output)

    def test_single_glyph_larger_than_the_target_does_not_create_an_empty_block(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = root / "input.sqlite"
            make_source(original)
            digest = hashlib.sha256(original.read_bytes()).hexdigest()
            with patch.object(reader_pack, "EXPLAINER_TARGET_BYTES", 1024):
                receipt = reader_pack.pack_reader(original, digest, root / "packed")
            installed = root / "packed" / receipt["sqlite"]["filename"]
            with closing(sqlite3.connect(installed.as_uri() + "?mode=ro", uri=True)) as conn:
                count, smallest = conn.execute("SELECT count(*),min(decoded_size) FROM explainer_block").fetchone()
                self.assertEqual(count, 20)
                self.assertGreater(smallest, 1024)

    def test_rejects_truncated_and_extended_source_blocks_and_invalid_offsets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cases = [
                ("dictionary-truncated", "UPDATE kanjidic_glyph SET payload=substr(payload,1,length(payload)-1)"),
                ("explainer-trailing", "UPDATE explainer_block SET payload=CAST(payload || x'00' AS BLOB)"),
                ("explainer-offset", "UPDATE explainer_glyph SET byte_offset=-1 WHERE scalar=19968"),
            ]
            for case, damage in cases:
                with self.subTest(case=case):
                    original = root / f"{case}.sqlite"
                    make_source(original)
                    with closing(sqlite3.connect(original)) as conn:
                        conn.execute(damage)
                        conn.commit()
                    digest = hashlib.sha256(original.read_bytes()).hexdigest()
                    output = root / f"{case}-packed"
                    with self.assertRaises(ValueError):
                        reader_pack.pack_reader(original, digest, output)
                    self.assertFalse(output.exists())

    def test_brotli_decoder_checks_full_stream_and_output_bound(self):
        import brotli

        data = b"abc" * 128
        payload = brotli.compress(data)
        self.assertEqual(reader_pack._brotli_decode(brotli, payload, len(data), "test", limit=1024), data)
        for sample, size in ((payload[:-1], len(data)), (payload + b"!", len(data)), (payload, len(data) - 1)):
            with self.subTest(len=len(sample), size=size), self.assertRaises(ValueError):
                reader_pack._brotli_decode(brotli, sample, size, "test", limit=1024)
