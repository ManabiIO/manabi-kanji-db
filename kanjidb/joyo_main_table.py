from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path

from .validation import ValidationError, is_scalar, need

CANONICAL_PATH = "data/joyo-main-table-examples.tsv"
CANONICAL_SHA256 = "219f9f710d944014273984e4ae84fe10df6b39a1d8bfe46f425f48d80425a14e"
INDEX_SHA256 = "33cb7b99d88d069a5e6e228a71f587285c9fa3cc6937e74022928524569f26f3"
BINDING_SHA256 = "86a1ae8815b6f7d0e35849b93d3b1734d23a0e690b5d3b02fa29a32772a563f0"
PROJECTION_SHA256 = "0a928cc83ab099f4b85f391eaa44acaf466f475e10e1209cfb73c5e3466f94a9"

PDF_SOURCE = "joyo-main-table-2010"
INDEX_SOURCE = "joyo-main-table-2010-reading-index"
PDF_REFERENCE = "joyo-main-table-2010-vocabulary"
INDEX_REFERENCE = "joyo-main-table-2010-vocabulary-index"
SOURCE_IDS = (PDF_SOURCE, INDEX_SOURCE)
REFERENCE_IDS = (INDEX_REFERENCE, PDF_REFERENCE)

INDEX_TABLE_HTML_LINE = 131
FIRST_HTML_LINE = 143
FIRST_PDF_PAGE = 11
# Character-row counts from the pinned PDF, in physical page order 11–161.
PDF_ROW_COUNTS = (
    16, 17, 15, 15, 15, 16, 13, 16, 10, 13, 13, 15, 13, 12, 17, 14, 16, 15, 16, 15,
    15, 14, 15, 17, 12, 15, 14, 13, 11, 13, 15, 15, 15, 14, 16, 13, 15, 14, 12, 15,
    14, 11, 14, 13, 13, 16, 16, 15, 16, 13, 17, 14, 13, 13, 13, 16, 13, 14, 14, 15,
    11, 14, 13, 12, 11, 14, 16, 13, 17, 15, 14, 12, 12, 14, 12, 12, 14, 17, 9, 13,
    12, 15, 14, 13, 16, 17, 13, 15, 16, 13, 14, 15, 15, 15, 16, 13, 14, 15, 16, 14,
    13, 13, 17, 16, 14, 13, 12, 15, 14, 16, 16, 12, 13, 14, 15, 12, 15, 15, 18, 12,
    16, 14, 16, 14, 14, 12, 12, 14, 12, 13, 14, 15, 15, 18, 16, 13, 11, 14, 16, 14,
    14, 12, 15, 15, 14, 18, 16, 12, 15, 14, 9,
)
EXPECTED_CHARACTERS = 2136
EXPECTED_READINGS = 4388
EXPECTED_EXAMPLES = 4378
COUNT_FIELDS = ("joyoMainTableCharacters", "joyoMainTableReadings", "joyoMainTableExampleGroups")

HEADER = "pdf_page\tcharacter\tindex_reading_lines\tindex_example_lines\tindex_note_lines"
ON = re.compile("[ァ-ヺー]+")
KUN = re.compile("[ぁ-ゖ]+")
# The four line alignments established from the PDF. The keys and values are
# one-based lines of the HTML reading and example cells respectively.
EXAMPLE_LINES = {"羽": {4: (3,)}, "極": {3: (3, 4)}, "真": {2: (2, 3)}, "把": {1: (1, 2)}}
INDEX_ROW = re.compile(
    r'<tr><td><font size="7">([^<]+)</font>.*?</td><td>(.*?)</td>'
    r'<td>(.*?)</td><td>(.*?)</td></tr>'
)
INDEX_NOTE_TAG = re.compile(r'<font face="HGｺﾞｼｯｸM">([^<>]+)</font>')
INDEX_ENTITY = re.compile(r"&#x([0-9A-F]+);|&nbsp;")

SOURCE_YAML_FIELDS = (
    "id", "author", "project", "url", "license", "licenseVersion", "licenseEvidenceURL",
    "scope", "attribution", "modifications", "sourceLanguage", "upstream", "revision",
    "sha256", "acquisitionMethod", "retrievedAt",
)
REFERENCE_YAML_FIELDS = (
    "id", "source", "url", "externalId", "locator", "revision", "snapshotHash", "retrievedAt", "supports",
)
SOURCE_COLUMNS = (
    "id,author,project,url,license,license_version,license_evidence_url,scope,attribution,"
    "modifications,source_language,upstream_json,revision,sha256,acquisition_method,retrieved_at"
)
REFERENCE_COLUMNS = "id,source_id,url,external_id,locator,revision,snapshot_hash,retrieved_at,supports_json"
ENTRY_COLUMNS = (
    "character_literal,source_row,pdf_page,pdf_page_row,index_html_line,notes,"
    "reference_id,index_reference_id"
)
READING_COLUMNS = (
    "character_literal,reading_ordinal,character_reading,reading_kind,is_indented,"
    "index_reading_line,index_example_first_line,example_text"
)
ENTRY_TABLE = "official_joyo_main_table_entry"
READING_TABLE = "official_joyo_main_table_reading"

DDL = """
CREATE TABLE official_joyo_main_table_entry(
  character_literal TEXT PRIMARY KEY REFERENCES character(literal),
  source_row INTEGER NOT NULL UNIQUE,
  pdf_page INTEGER NOT NULL,
  pdf_page_row INTEGER NOT NULL,
  index_html_line INTEGER NOT NULL,
  notes TEXT,
  reference_id TEXT NOT NULL REFERENCES reference(id),
  index_reference_id TEXT NOT NULL REFERENCES reference(id)
) STRICT;
CREATE TABLE official_joyo_main_table_reading(
  character_literal TEXT NOT NULL REFERENCES official_joyo_main_table_entry(character_literal),
  reading_ordinal INTEGER NOT NULL,
  character_reading TEXT NOT NULL,
  reading_kind TEXT NOT NULL CHECK(reading_kind IN ('on', 'kun')),
  is_indented INTEGER NOT NULL CHECK(is_indented IN (0, 1)),
  index_reading_line INTEGER NOT NULL,
  index_example_first_line INTEGER,
  example_text TEXT,
  CHECK((index_example_first_line IS NULL) = (example_text IS NULL))
) STRICT;
"""
READING_INDEX = "joyo_main_reading_character"
READING_INDEX_DDL = (
    f"CREATE UNIQUE INDEX {READING_INDEX} ON {READING_TABLE}(character_literal,reading_ordinal);"
)


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _digest(value) -> str:
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _binding_records(records, ids, fields, json_field):
    return [
        tuple(_json(record[key]) if key == json_field else record[key] for key in fields)
        for identifier in ids if (record := records.get(identifier))
    ]


def _check_bindings(sources, references, path: Path) -> None:
    rows = _binding_records(sources, SOURCE_IDS, SOURCE_YAML_FIELDS, "upstream")
    refs = _binding_records(references, REFERENCE_IDS, REFERENCE_YAML_FIELDS, "supports")
    need(_digest((rows, refs)) == BINDING_SHA256, path, "bindings",
         "must match the exact official main-table PDF and index bindings")


def _positions():
    for page, count in enumerate(PDF_ROW_COUNTS, FIRST_PDF_PAGE):
        for row in range(1, count + 1):
            yield page, row


def _canonical_projection(raw: bytes, path: Path) -> tuple[list[tuple], list[tuple]]:
    need(hashlib.sha256(raw).hexdigest() == CANONICAL_SHA256, path, "sha256",
         "bytes differ from the independently checked official main table")
    header, *rows = raw.decode("utf-8").splitlines()
    need(header == HEADER and len(rows) == EXPECTED_CHARACTERS, path, "rows",
         f"expected {EXPECTED_CHARACTERS} source rows")
    entries = []
    readings = []
    seen = set()
    for source_row, (row, (page, pdf_row)) in enumerate(zip(rows, _positions(), strict=True), 1):
        location = f"line {source_row + 1}"
        columns = row.split("\t")
        need(len(columns) == 5, path, location, "expected five tab-separated fields")
        pdf_page, character, source_readings, source_examples, source_notes = columns
        need(pdf_page == str(page) and is_scalar(character) and character not in seen,
             path, location, "invalid PDF page or character")
        seen.add(character)
        example_lines = source_examples.split("|")
        notes = None if source_notes == "-" else source_notes.replace("|", "\n")
        entries.append((character, source_row, page, pdf_row, FIRST_HTML_LINE + source_row - 1, notes,
                        PDF_REFERENCE, INDEX_REFERENCE))

        assigned = set()
        ordinal = 0
        for index_line, label in enumerate(source_readings.split("|"), 1):
            if not label:
                continue
            indent = label.startswith("　")
            reading = label.removeprefix("　")
            on, kun = ON.fullmatch(reading), KUN.fullmatch(reading)
            need(bool(on or kun), path, location, f"unrecognized reading label {label!r}")
            ordinal += 1
            positions = EXAMPLE_LINES.get(character, {}).get(index_line, (index_line,))
            occupied = tuple(n for n in positions if n <= len(example_lines) and example_lines[n - 1])
            need(not assigned.intersection(occupied), path, location, "an example line was assigned twice")
            assigned.update(occupied)
            example = "\n".join(example_lines[n - 1] for n in occupied)
            readings.append((character, ordinal, reading, "on" if on else "kun", int(indent), index_line,
                             occupied[0] if occupied else None, example or None))
        need(ordinal > 0 and assigned == {n for n, line in enumerate(example_lines, 1) if line},
             path, location, "unassigned example line or missing character reading")
    need(_digest((entries, readings)) == PROJECTION_SHA256, path, "projection",
         "reading groups differ from the independently checked official examples")
    return entries, readings


def load(root: Path, sources: dict, references: dict) -> tuple[list[tuple], list[tuple]]:
    path = root / CANONICAL_PATH
    registered = INDEX_SOURCE in sources or any(identifier in references for identifier in REFERENCE_IDS)
    if not registered and not path.exists() and not path.is_symlink():
        return [], []
    _check_bindings(sources, references, root / "sources/registry.yaml")
    need(path.is_file() and not path.is_symlink(), path, "source", "requires the canonical example file")
    return _canonical_projection(path.read_bytes(), path)


def _index_text(value: str, path: Path, line: int) -> str:
    text = INDEX_ENTITY.sub(lambda match: chr(int(match[1], 16)) if match[1] else "\u00a0", value)
    need(not any(char in text for char in "<>&|\t"), path, f"HTML line {line}",
         "unrecognized markup or canonical delimiter in table cell")
    return text


def render_index(path: Path) -> bytes:
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == INDEX_SHA256, path, "sha256",
         "does not match the pinned Agency for Cultural Affairs index")
    source_lines = raw.decode("cp932").splitlines()
    need('<table id="urlist"' in source_lines[INDEX_TABLE_HTML_LINE - 1],
         path, "table", "missing expected official index table")
    output = [HEADER]
    for html_line, (page, _) in enumerate(_positions(), FIRST_HTML_LINE):
        match = INDEX_ROW.fullmatch(source_lines[html_line - 1])
        need(match is not None, path, f"HTML line {html_line}", "unrecognized index table row")
        character, readings, examples, notes = match.groups()
        character = _index_text(character, path, html_line)
        values = []
        for cell, trim in ((readings, str.rstrip), (examples, str.strip),
                           (INDEX_NOTE_TAG.sub(r"\1", notes), str.rstrip)):
            lines = [trim(_index_text(line, path, html_line)) for line in cell.split("<br />")]
            values.append("|".join(lines))
        # A blank 備考 cell uses an explicit marker in the last TSV column.
        if not values[2].replace("|", ""):
            values[2] = "-"
        output.append("\t".join((str(page), character, *values)))
    rendered = ("\n".join(output) + "\n").encode("utf-8")
    _canonical_projection(rendered, path)
    return rendered


def import_index(root: Path, html: Path, sources: dict, references: dict, *, check: bool) -> None:
    destination = root / CANONICAL_PATH
    _check_bindings(sources, references, root / "sources/registry.yaml")
    rendered = render_index(html)
    need(not destination.is_symlink() and destination.parent.resolve(strict=True) == destination.parent.absolute(),
         destination, "target", "canonical output must use the project's data directory without symlinks")
    if destination.is_file() or check:
        need(destination.is_file() and destination.read_bytes() == rendered, destination, "sha256",
             "does not match the canonical transcription reproduced from the official index")
        return
    try:
        with destination.open("xb") as output:
            output.write(rendered)
    except FileExistsError as exc:
        raise ValidationError(f"{destination}: canonical output already exists") from exc


def verify_projection(conn: sqlite3.Connection, *, required: bool = True) -> dict[str, int]:
    objects = {ENTRY_TABLE: "table", READING_TABLE: "table", READING_INDEX: "index"}
    present = dict(conn.execute("SELECT name,type FROM sqlite_schema WHERE name IN (?,?,?)", tuple(objects)))
    if not present and not required:
        return {}
    if present != objects:
        raise ValueError("official Jōyō main-table schema is missing or incomplete")
    sources = [conn.execute(f"SELECT {SOURCE_COLUMNS} FROM source WHERE id=?", (sid,)).fetchall() for sid in SOURCE_IDS]
    refs = [conn.execute(f"SELECT {REFERENCE_COLUMNS} FROM reference WHERE id=?", (rid,)).fetchall() for rid in REFERENCE_IDS]
    if any(len(rows) != 1 for rows in sources + refs) or _digest(
        ([rows[0] for rows in sources], [rows[0] for rows in refs])
    ) != BINDING_SHA256:
        raise ValueError("official Jōyō main-table source and reference bindings do not match")
    entries = conn.execute(f"SELECT {ENTRY_COLUMNS} FROM {ENTRY_TABLE} ORDER BY source_row").fetchall()
    readings = conn.execute(f"""
        SELECT {','.join('r.' + column for column in READING_COLUMNS.split(','))}
        FROM {READING_TABLE} r LEFT JOIN {ENTRY_TABLE} e USING(character_literal)
        ORDER BY e.source_row, r.reading_ordinal
    """).fetchall()
    if len(entries) != EXPECTED_CHARACTERS or len(readings) != EXPECTED_READINGS or (
        _digest((entries, readings)) != PROJECTION_SHA256
    ):
        raise ValueError("official Jōyō main-table projections do not match the pinned examples")
    indexes = conn.execute(f"PRAGMA index_list({READING_TABLE})").fetchall()
    columns = conn.execute(f"PRAGMA index_info({READING_INDEX})").fetchall()
    if (not any(row[1] == READING_INDEX and row[2] == 1 and row[4] == 0 for row in indexes)
            or [name for _, _, name in columns] != ["character_literal", "reading_ordinal"]):
        raise ValueError("official Jōyō main-table character index is missing or incorrect")
    return {"joyoMainTableCharacters": len(entries), "joyoMainTableReadings": len(readings),
            "joyoMainTableExampleGroups": EXPECTED_EXAMPLES}
