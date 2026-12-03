"""Project CODH's assignments for the 1873 TE00039 print into learner SQLite."""
from __future__ import annotations

from collections import Counter
import csv
import hashlib
import io
from pathlib import Path
import re
import sqlite3

DATA = Path("data/codh-te00039")
BOOK_URL = "https://codh.rois.ac.jp/tensho/book/TE00039/"
LICENSE_URL = "https://codh.rois.ac.jp/tensho/#license"
ATTRIBUTION = (
    "NIJL, CODH and DHII, 篆書字体データセット v2, DOI 10.20676/00000390. "
    "Original held by Kyoto University Institute for Research in Humanities; "
    "scan published by the Digital Library of Classical Chinese Books."
)
WORK_ID = "TE00039"
SOURCE_ID = "codh-tensho-v2-te00039-reference-index"
REFERENCE_ID = "codh-te00039-history-index"
REVISION = "v2/TE00039"
BOOK_SHA256 = "6857ea245aa36d42671ae401ec791657bb07e60ec9b5217aa3681ef71e0bb3c5"
COUNT_FIELDS = ("historicalReferenceCharacters", "historicalReferenceOccurrences", "historicalReferenceScans")
TITLE = "說文解字十五卷 坿 通檢十四卷末一卷"
EDITION = "1873 Chen Changzhi edition (同治十二年番禺陳昌治校刊本)"
SCOPE = "CODH-assigned seal-script examples from this print edition"
ORIGINAL_CATALOGUE = "http://kanji.zinbun.kyoto-u.ac.jp/db-machine/toho/html/A028menu.html"
PINS = {
    "TE00039_coordinate.csv": "07469610ff7e3511847ebcc5d48356b6c83cb1da6a5d80d18635b4224b6beb7b",
    "TE00039_source.csv": "dfe06f7fb734996446f18c52be6a5190b74333c3d3d81107a1b5cd88eb9f3687",
    "TE00039_note.txt": "6a16c9cb289453f1baab4b48a71c521b02c535c33c194dbf32555f5788ed835b",
    "selected-archive-members.txt": "288d873c793d4298043e7a99c2fbbc2e6cd6ea732bdb0c543e541ecf875c78b6",
    "book-index.csv": "f33d9dd5c001b92c9b8bea74151da8d47a4300fa5d899d0b4019c3350ebaf59b",
}
OFFICIAL_TOTALS = (10356, 10403, 627)
CODE = re.compile(r"U\+([0-9A-F]{4,6})")
INTEGER = re.compile(r"[0-9]+")
SCAN = re.compile(r"TE00039_[0-9]{4}_1")
SCAN_URL = re.compile(r"http://kanji\.zinbun\.kyoto-u\.ac\.jp/db-machine/toho/L/A028[0-9]{4}\.jpg")

SCHEMA = """
CREATE TABLE historical_reference_work(
    id TEXT PRIMARY KEY, source_id TEXT NOT NULL, reference_id TEXT NOT NULL,
    title TEXT NOT NULL, edition TEXT NOT NULL, scope TEXT NOT NULL,
    source_url TEXT NOT NULL, license TEXT NOT NULL, license_url TEXT NOT NULL,
    attribution TEXT NOT NULL, original_catalogue_url TEXT NOT NULL
);
CREATE TABLE historical_reference_scan(
    work_id TEXT NOT NULL REFERENCES historical_reference_work(id),
    scan_id TEXT NOT NULL,
    original_scan_url TEXT NOT NULL,
    PRIMARY KEY(work_id, scan_id)
) WITHOUT ROWID;
CREATE TABLE historical_reference_occurrence(
    scalar INTEGER NOT NULL REFERENCES kanjidic_glyph(scalar),
    work_id TEXT NOT NULL,
    scan_id TEXT NOT NULL,
    x INTEGER NOT NULL CHECK(x >= 0), y INTEGER NOT NULL CHECK(y >= 0),
    width INTEGER CHECK(width > 0), height INTEGER CHECK(height > 0),
    block_id TEXT NOT NULL, char_id TEXT NOT NULL,
    CHECK((width IS NULL) = (height IS NULL)),
    PRIMARY KEY(scalar, work_id, scan_id, x, y),
    FOREIGN KEY(work_id, scan_id) REFERENCES historical_reference_scan(work_id, scan_id)
) WITHOUT ROWID;
CREATE VIEW historical_form_reference AS
SELECT o.scalar, o.work_id, o.scan_id, o.x, o.y, o.width, o.height, o.block_id, o.char_id,
       w.source_id, w.reference_id, w.title, w.edition, w.scope, w.source_url,
       w.license, w.license_url, w.attribution, w.original_catalogue_url, s.original_scan_url,
       printf('https://codh.rois.ac.jp/tensho/unicode/U+%04X/#%s', o.scalar, o.work_id) AS description_url,
       w.source_url || printf('characters/U+%04X/U+%04X_%s_X%04d_Y%04d.jpg',
                               o.scalar, o.scalar, o.scan_id, o.x, o.y) AS media_url
FROM historical_reference_occurrence o
JOIN historical_reference_work w ON w.id=o.work_id
JOIN historical_reference_scan s ON s.work_id=o.work_id AND s.scan_id=o.scan_id;
"""

WORK = (
    WORK_ID, SOURCE_ID, REFERENCE_ID, TITLE, EDITION, SCOPE, BOOK_URL, "CC-BY-SA-4.0",
    LICENSE_URL, ATTRIBUTION, ORIGINAL_CATALOGUE,
)
OBJECTS = {
    "historical_reference_work": "table",
    "historical_reference_scan": "table",
    "historical_reference_occurrence": "table",
    "historical_form_reference": "view",
}


def input_paths(root: Path) -> list[Path]:
    return [root / DATA / name for name in sorted(PINS)]


def _pinned_inputs(root: Path) -> dict[str, str]:
    result = {}
    for path in input_paths(root):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{path}: expected a regular CODH metadata file")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != PINS[path.name]:
            raise ValueError(f"{path}: unexpected CODH metadata digest")
        result[path.name] = data.decode("utf-8")
    return result


def _rows(text: str, fields: tuple[str, ...]):
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    if tuple(next(reader, ())) != fields:
        raise ValueError(f"CODH CSV header must be {fields}")
    for number, row in enumerate(reader, 2):
        if len(row) != len(fields):
            raise ValueError(f"CODH CSV line {number}: unexpected field count")
        yield row


def _scalar(value: str) -> int:
    match = CODE.fullmatch(value)
    if match is None:
        raise ValueError(f"CODH: invalid assignment {value!r}")
    scalar = int(match[1], 16)
    if (value != f"U+{scalar:04X}" or scalar in {0x3013, 0xFFFD}
            or 0xD800 <= scalar <= 0xDFFF or scalar > 0x10FFFF):
        raise ValueError(f"CODH: unsupported assignment {value!r}")
    return scalar


def _unsigned(value: str) -> int:
    if INTEGER.fullmatch(value) is None:
        raise ValueError(f"CODH: expected unsigned integer, got {value!r}")
    return int(value)


def _media_path(scalar: int, scan: str, x: int, y: int) -> str:
    code = f"U+{scalar:04X}"
    return f"characters/{code}/{code}_{scan}_X{x:04d}_Y{y:04d}.jpg"


def _parse_catalog(inputs: dict[str, str]):
    scans = {}
    for scan, catalogue, canvas, image in _rows(
        inputs["TE00039_source.csv"], ("Image", "Manifest URI", "Canvas URI", "Image Info")
    ):
        if (scan in scans or SCAN.fullmatch(scan) is None or catalogue != ORIGINAL_CATALOGUE
                or image != canvas or SCAN_URL.fullmatch(canvas) is None):
            raise ValueError(f"CODH: invalid or duplicate original scan {scan!r}")
        scans[scan] = canvas

    book = {}
    for code, count in _rows(inputs["book-index.csv"], ("Unicode", "Occurrences")):
        scalar = _scalar(code)
        if scalar in book or _unsigned(count) == 0:
            raise ValueError(f"CODH: invalid or duplicate book assignment {code!r}")
        book[scalar] = int(count)

    coordinates = []
    names = set()
    locations = set()
    counts = Counter()
    for code, scan, x, y, block, character, width, height, overlap in _rows(
        inputs["TE00039_coordinate.csv"],
        ("Unicode", "Image", "X", "Y", "Block ID", "Char ID", "Width", "Height", "Overlap"),
    ):
        scalar = _scalar(code)
        x, y = map(_unsigned, (x, y))
        # This identified crop exists but the original CSV leaves both dimensions blank.
        if (scalar, scan, x, y, width, height) == (0x8AC8, "TE00039_0095_1", 402, 828, "", ""):
            width = height = None
        else:
            width, height = map(_unsigned, (width, height))
        if scan not in scans or width == 0 or height == 0:
            raise ValueError(f"CODH: invalid crop rectangle for {code} in {scan}")
        if (block, character, overlap) != ("B0001", "C0001", "0"):
            raise ValueError(f"CODH: unreviewed block, character or overlap flag for {code} in {scan}")
        name = f"{WORK_ID}/{_media_path(scalar, scan, x, y)}"
        place = (scan, x, y)
        if name in names or place in locations:
            raise ValueError(f"CODH: duplicate or ambiguous crop position {name}")
        names.add(name)
        locations.add(place)
        counts[scalar] += 1
        coordinates.append((scalar, WORK_ID, scan, x, y, width, height, block, character))

    archive = inputs["selected-archive-members.txt"].splitlines()
    if len(archive) != len(names) or set(archive) != names:
        raise ValueError("CODH: coordinate media paths do not match the pinned archive directory")
    if counts != book:
        raise ValueError("CODH: coordinate assignments and counts do not match the pinned book index")
    if (len(book), len(coordinates), len(scans)) != OFFICIAL_TOTALS:
        raise ValueError("CODH: unexpected TE00039 source totals")
    return scans, sorted(coordinates)


def _check_binding(source_row, reference_row) -> None:
    if source_row != (BOOK_URL, "CC-BY-SA", "4.0", LICENSE_URL, REVISION) or reference_row != (
        SOURCE_ID, BOOK_URL, WORK_ID, REVISION, BOOK_SHA256,
    ):
        raise ValueError("CODH: learner source and reference bindings differ from the pinned catalogue")


def validate_input_registry(root: Path, sources: dict, references: dict) -> None:
    if (SOURCE_ID not in sources and REFERENCE_ID not in references
            and not any(path.exists() or path.is_symlink() for path in input_paths(root))):
        return
    if SOURCE_ID not in sources and REFERENCE_ID not in references:
        return
    source = sources.get(SOURCE_ID, {})
    reference = references.get(REFERENCE_ID, {})
    _check_binding(
        tuple(source.get(key) for key in ("url", "license", "licenseVersion", "licenseEvidenceURL", "revision")),
        tuple(reference.get(key) for key in ("source", "url", "externalId", "revision", "snapshotHash")),
    )
    _parse_catalog(_pinned_inputs(root))


def verify_source_binding(conn: sqlite3.Connection) -> None:
    sources = conn.execute("""
        SELECT url,license,license_version,license_evidence_url,revision FROM source WHERE id=?
    """, (SOURCE_ID,)).fetchall()
    references = conn.execute("""
        SELECT source_id,url,external_id,revision,snapshot_hash FROM reference WHERE id=?
    """, (REFERENCE_ID,)).fetchall()
    if len(sources) != 1 or len(references) != 1:
        raise ValueError("CODH: historical reference source or citation is missing or duplicated")
    _check_binding(sources[0], references[0])


def _published_rows(conn: sqlite3.Connection, root: Path):
    scans, coordinates = _parse_catalog(_pinned_inputs(root))
    literals = {row[0] for row in conn.execute("SELECT scalar FROM kanjidic_glyph")}
    occurrences = [row for row in coordinates if row[0] in literals]
    scan_rows = [(WORK_ID, scan, scans[scan]) for scan in sorted({row[2] for row in occurrences})]
    return scan_rows, occurrences


def build_historical_references(conn: sqlite3.Connection, root: Path) -> dict[str, int]:
    """Populate the installed schema using the complete learner dictionary inventory."""
    scans, occurrences = _published_rows(conn, root)
    conn.execute("INSERT INTO historical_reference_work VALUES (?,?,?,?,?,?,?,?,?,?,?)", WORK)
    conn.executemany("INSERT INTO historical_reference_scan VALUES (?,?,?)", scans)
    conn.executemany("INSERT INTO historical_reference_occurrence VALUES (?,?,?,?,?,?,?,?,?)", occurrences)
    return _counts(scans, occurrences)


def _counts(scans, occurrences) -> dict[str, int]:
    return {
        "historicalReferenceCharacters": len({row[0] for row in occurrences}),
        "historicalReferenceOccurrences": len(occurrences),
        "historicalReferenceScans": len(scans),
    }


def verify_historical_references(conn: sqlite3.Connection, root: Path, *, required: bool = False) -> dict[str, int]:
    """Qualify exact rows and links against the original pinned metadata."""
    present = dict(conn.execute(
        "SELECT name, type FROM sqlite_schema WHERE name IN (?, ?, ?, ?)", tuple(OBJECTS)
    ))
    if not present and not required:
        return {}
    if present != OBJECTS:
        raise ValueError("CODH: missing or incompatible historical reference schema")
    scans, occurrences = _published_rows(conn, root)
    work_rows = list(conn.execute("SELECT * FROM historical_reference_work"))
    scan_rows = list(conn.execute("SELECT * FROM historical_reference_scan ORDER BY work_id, scan_id"))
    occurrence_rows = list(conn.execute("""
        SELECT * FROM historical_reference_occurrence ORDER BY scalar, work_id, scan_id, x, y
    """))
    if work_rows != [WORK] or scan_rows != scans or occurrence_rows != occurrences:
        raise ValueError("CODH: learner historical reference rows differ from the pinned catalogue")
    scan_urls = {row[1]: row[2] for row in scans}
    links = [
        (*row, *WORK[1:], scan_urls[row[2]],
         f"https://codh.rois.ac.jp/tensho/unicode/U+{row[0]:04X}/#{WORK_ID}",
         BOOK_URL + _media_path(row[0], row[2], row[3], row[4]))
        for row in occurrences
    ]
    if list(conn.execute("""
        SELECT * FROM historical_form_reference ORDER BY scalar, work_id, scan_id, x, y
    """)) != links:
        raise ValueError("CODH: learner historical reference links or provenance differ from the pinned catalogue")
    return _counts(scans, occurrences)
