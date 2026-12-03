"""Project BabelStone's Japanese-source ideographic descriptions into the learner."""
from __future__ import annotations

from collections import Counter
import gzip
import hashlib
from pathlib import Path
import re
import sqlite3

REVISION = "2025-06-27"
SOURCE_FILE = Path(f"sources/babelstone-ids-{REVISION}.txt.gz")
SOURCE_URL = "https://www.babelstone.co.uk/CJK/IDS.TXT"
SOURCE_ID = f"babelstone-ids-{REVISION}"
REFERENCE_ID = f"babelstone-ids-{REVISION}-japanese"
SHA256 = "cc2a0a97e6a51ed6ebe59870ef2af66e83f3c3c27387d79b4441bb2d791d78b1"
ARCHIVE_SHA256 = "52ac7139fd3f444cffcf28fc1e832de7f2a5ac7d705823b11e29f5e48572b6d2"
SOURCE_BINDING = (SOURCE_URL, "LicenseRef-BabelStone-IDS-Waiver", "data-only personal and commercial use and presentation waiver", SOURCE_URL, REVISION, SHA256)
REFERENCE_BINDING = (SOURCE_ID, SOURCE_URL, "IDS.TXT", REVISION, SHA256)

STATUS_FIELDS = {
    "complete": "japaneseStructureCompleteCharacters",
    "partial": "japaneseStructurePartialCharacters",
    "self-only": "japaneseStructureSelfOnlyCharacters",
    "unrepresentable": "japaneseStructureUnrepresentableCharacters",
    "unavailable": "japaneseStructureUnavailableCharacters",
}
COUNT_FIELDS = (*STATUS_FIELDS.values(), "japaneseStructureComponentOccurrences")

SCHEMA = f"""
CREATE TABLE japanese_ids_entry(
    scalar INTEGER PRIMARY KEY REFERENCES kanjidic_glyph(scalar),
    status TEXT NOT NULL CHECK(status IN ('complete', 'partial', 'self-only', 'unrepresentable')),
    ids TEXT NOT NULL,
    source_flags TEXT NOT NULL,
    source_line INTEGER NOT NULL UNIQUE CHECK(source_line > 0),
    source_field INTEGER NOT NULL CHECK(source_field >= 3)
);
CREATE TABLE japanese_ids_component(
    scalar INTEGER NOT NULL REFERENCES japanese_ids_entry(scalar),
    position_path TEXT NOT NULL,
    component_scalar INTEGER NOT NULL CHECK(component_scalar BETWEEN 0 AND 1114111),
    component_kind TEXT NOT NULL CHECK(component_kind IN ('ideograph', 'radical', 'stroke')),
    PRIMARY KEY(scalar, position_path)
) WITHOUT ROWID;
CREATE INDEX japanese_ids_by_component ON japanese_ids_component(component_scalar, scalar);
CREATE VIEW japanese_structure AS
SELECT d.scalar, coalesce(i.status, 'unavailable') AS status, i.ids, i.source_flags,
       i.source_line, i.source_field,
       CASE WHEN i.scalar IS NOT NULL THEN '{REFERENCE_ID}' END AS reference_id
FROM kanjidic_glyph d LEFT JOIN japanese_ids_entry i ON i.scalar=d.scalar;
"""
OBJECTS = {
    "japanese_ids_entry": "table",
    "japanese_ids_component": "table",
    "japanese_ids_by_component": "index",
    "japanese_structure": "view",
}
IDS_FIELD = re.compile(r"\^(.+)\$\(((?:UCS2003|[GHMTJKPVUSBXZ]|\[[GHMTJKPVUSB]\])+)\)")
VIRTUAL_SOURCE = re.compile(r"\[[GHMTJKPVUSB]\]")
TOKEN = re.compile(r"\{[1-9][0-9]*\}|.")
CJK_UNIFIED_RANGES = (
    (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0x20000, 0x2A6DF), (0x2A700, 0x2EE5F),
    (0x30000, 0x323AF),
)
# Despite their block, these twelve scalars are unified ideographs.
UNIFIED_IN_COMPATIBILITY_BLOCK = set("﨎﨏﨑﨓﨔﨟﨡﨣﨤﨧﨨﨩")
ARITIES = dict.fromkeys("⿰⿱⿴⿵⿶⿷⿸⿹⿺⿻⿼⿽㇯", 2) | dict.fromkeys("⿲⿳", 3) | dict.fromkeys("⿾⿿", 1)


def _component_kind(token: str) -> str:
    code = ord(token)
    if 0x2E80 <= code <= 0x2EFF:
        return "radical"
    if 0x31C0 <= code <= 0x31EF:
        return "stroke"
    if token in UNIFIED_IN_COMPATIBILITY_BLOCK or any(lo <= code <= hi for lo, hi in CJK_UNIFIED_RANGES):
        return "ideograph"
    raise ValueError(f"unknown IDS operand {token!r}")


def _parse_structure(ids: str, literal: str):
    if ids == literal:
        return "self-only", []
    if ids == "？":
        return "unrepresentable", []

    approximate = ids.startswith("〾")
    expression = ids[1:] if approximate else ids
    if not expression or expression[0] not in ARITIES:
        raise ValueError("expected an IDS operator")
    tokens = iter(TOKEN.findall(expression))
    components = []
    partial = approximate

    def visit(path, indexable):
        nonlocal partial
        token = next(tokens, None)
        if token is None:
            raise ValueError("missing IDS operand")
        if token in ARITIES:
            # Overlay and subtraction do not specify exact placement or retention.
            # Mirrored and rotated leaves likewise do not retain their written shape.
            if token in "⿻㇯":
                partial = True
            for branch in range(1, ARITIES[token] + 1):
                visit((*path, branch), indexable and token not in "⿻㇯⿾⿿")
        elif token == "？" or token.startswith("{") and len(token) > 1:
            partial = True
        else:
            kind = _component_kind(token)
            if indexable and token != literal:
                components.append((".".join(map(str, path)), ord(token), kind))

    visit((), not approximate)
    if next(tokens, None) is not None:
        raise ValueError("extra IDS operand")
    return "partial" if partial else "complete", components


def _source_text(root: Path) -> str:
    path = root / SOURCE_FILE
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{path}: missing pinned BabelStone IDS snapshot")
    archive = path.read_bytes()
    if hashlib.sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError(f"{path}: unexpected BabelStone IDS archive digest")
    data = gzip.decompress(archive)
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"{path}: unexpected BabelStone IDS text digest")
    return data.decode("utf-8-sig")


def _records(text: str, scalars: set[int]):
    entries, components = [], []
    seen = set()
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("U+"):
            continue
        code, literal, *fields = line.split("\t")
        scalar = int(code[2:], 16)
        if scalar not in scalars:
            continue
        if literal != chr(scalar) or code != f"U+{scalar:04X}" or scalar in seen:
            raise ValueError(f"BabelStone IDS line {line_number}: invalid or duplicate character")
        seen.add(scalar)
        japanese = []
        for field_number, field in enumerate(fields, 3):
            if field.startswith("*"):
                break
            match = IDS_FIELD.fullmatch(field)
            if not match:
                raise ValueError(f"BabelStone IDS line {line_number}: invalid source field {field_number}")
            ids, flags = match.groups()
            if "J" in VIRTUAL_SOURCE.sub("", flags):
                japanese.append((ids, flags, field_number))
        if len(japanese) > 1:
            raise ValueError(f"BabelStone IDS line {line_number}: more than one Japanese source field")
        if japanese:
            ids, flags, field_number = japanese[0]
            try:
                status, found = _parse_structure(ids, literal)
            except ValueError as exc:
                raise ValueError(f"BabelStone IDS line {line_number}: {exc}") from exc
            entries.append((scalar, status, ids, flags, line_number, field_number))
            components.extend((scalar, *occurrence) for occurrence in found)
    return sorted(entries), sorted(components)


def _expected(conn: sqlite3.Connection, root: Path):
    scalars = {scalar for scalar, in conn.execute("SELECT scalar FROM kanjidic_glyph")}
    entries, components = _records(_source_text(root), scalars)
    statuses = Counter(entry[1] for entry in entries)
    statuses["unavailable"] = len(scalars) - len(entries)
    counts = {key: statuses[status] for status, key in STATUS_FIELDS.items()}
    counts["japaneseStructureComponentOccurrences"] = len(components)
    return scalars, entries, components, counts


def build_structure(conn: sqlite3.Connection, root: Path) -> dict[str, int]:
    _, entries, components, counts = _expected(conn, root)
    conn.executemany("INSERT INTO japanese_ids_entry VALUES (?, ?, ?, ?, ?, ?)", entries)
    conn.executemany("INSERT INTO japanese_ids_component VALUES (?, ?, ?, ?)", components)
    return counts


def verify_structure(conn: sqlite3.Connection, root: Path, *, required: bool = False) -> dict[str, int]:
    objects = dict(conn.execute(
        "SELECT name,type FROM sqlite_schema WHERE name IN (?, ?, ?, ?)", tuple(OBJECTS)
    ))
    if not objects and not required:
        return {}
    if objects != OBJECTS:
        raise ValueError("learner Japanese structure schema is missing or incomplete")
    columns = conn.execute("PRAGMA index_info(japanese_ids_by_component)").fetchall()
    if [column for _, _, column in columns] != ["component_scalar", "scalar"]:
        raise ValueError("learner Japanese structure component index is incorrect")
    scalars, entries, components, counts = _expected(conn, root)
    if (conn.execute("SELECT * FROM japanese_ids_entry ORDER BY scalar").fetchall() != entries
            or conn.execute("SELECT * FROM japanese_ids_component ORDER BY scalar, position_path").fetchall()
            != components):
        raise ValueError("learner Japanese structure rows differ from the pinned source")
    rows = {entry[0]: (*entry, REFERENCE_ID) for entry in entries}
    expected = [rows.get(scalar, (scalar, "unavailable", None, None, None, None, None))
                for scalar in sorted(scalars)]
    if conn.execute("SELECT * FROM japanese_structure ORDER BY scalar").fetchall() != expected:
        raise ValueError("learner Japanese structure lookup differs from source coverage")
    return counts


def verify_source_binding(conn: sqlite3.Connection) -> None:
    source = conn.execute("""
        SELECT url,license,license_version,license_evidence_url,revision,sha256 FROM source WHERE id=?
    """, (SOURCE_ID,)).fetchone()
    reference = conn.execute("""
        SELECT source_id,url,external_id,revision,snapshot_hash FROM reference WHERE id=?
    """, (REFERENCE_ID,)).fetchone()
    if source != SOURCE_BINDING or reference != REFERENCE_BINDING:
        raise ValueError("learner Japanese structure source or citation differs from the pinned input")
