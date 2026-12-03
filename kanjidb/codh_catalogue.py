"""Expose licensed CODH seal-script work indexes in the learner database."""
from __future__ import annotations

from collections import Counter
import csv
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3

DATA = Path("data/codh-tensho-catalogue")
PINS = {
    "works.json": "f623d501e677eb3780814ab0802b2617fc3b05e751c570bdb456da0b0ec9dda6",
    "assignments.tsv": "406bc1a9146a2e383c02c6a2145229f4a8f89b53cad8fe61b8caaca49408c65c",
}
WORK_IDS = {f"TE{number:05d}" for number in (*range(1, 22), *range(24, 39))}
SOURCE_ID = "codh-tensho-v2-commercial-catalogue"
SOURCE_URL = "https://codh.rois.ac.jp/tensho/book/"
REVISION = "v2/TE00001–TE00021,TE00024–TE00038"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
LICENSE_EVIDENCE_URL = "https://codh.rois.ac.jp/tensho/#license"
POLICY_URL = "https://codh.rois.ac.jp/tensho/note/"
ATTRIBUTION = "NIJL, CODH and DHII, 篆書字体データセット v2, DOI 10.20676/00000390"
ASSIGNMENT_TYPES = {
    **{f"TE{number:05d}": "source-listed-variants-or-phonetic-loans" for number in range(8, 15)},
    **{f"TE{number:05d}": "source-interpreted-head-character" for number in range(15, 22)},
}
COUNT_FIELDS = (
    "historicalCatalogueWorks", "historicalCatalogueAssignments", "historicalCatalogueCharacters",
    "historicalPrintReferenceCharacters",
)
OBJECTS = {
    "historical_catalogue_work": "table",
    "historical_catalogue_assignment": "table",
    "historical_print_reference": "view",
}
SCHEMA = """
CREATE TABLE historical_catalogue_work(
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_id TEXT NOT NULL,
    reference_id TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_snapshot_sha256 TEXT NOT NULL,
    assignment_method TEXT NOT NULL,
    holding_institution TEXT NOT NULL,
    scan_publisher TEXT NOT NULL,
    catalogue_urls_json TEXT NOT NULL,
    license TEXT NOT NULL,
    license_url TEXT NOT NULL,
    attribution TEXT NOT NULL
) WITHOUT ROWID;
CREATE TABLE historical_catalogue_assignment(
    scalar INTEGER NOT NULL REFERENCES kanjidic_glyph(scalar),
    work_id TEXT NOT NULL REFERENCES historical_catalogue_work(id),
    assigned_crop_count INTEGER NOT NULL CHECK (assigned_crop_count > 0),
    PRIMARY KEY(scalar, work_id)
) WITHOUT ROWID;
CREATE VIEW historical_print_reference AS
SELECT a.scalar, a.work_id, w.title, w.source_id, w.reference_id, w.source_url,
       'seal-script-work-index' AS reference_kind, w.assignment_method, a.assigned_crop_count,
       w.source_url || printf('#U+%04X', a.scalar) AS catalogue_entry_url,
       printf('https://codh.rois.ac.jp/tensho/unicode/U+%04X/#%s', a.scalar, a.work_id) AS gallery_url,
       w.license, w.license_url, w.attribution
FROM historical_catalogue_assignment a
JOIN historical_catalogue_work w ON w.id = a.work_id
UNION ALL
SELECT scalar, work_id, title, source_id, reference_id, source_url,
       'seal-script-scan-coordinates', 'source-assigned-head-character', count(*),
       source_url || printf('#U+%04X', scalar), description_url, license, license_url, attribution
FROM historical_form_reference
GROUP BY scalar, work_id;
"""


@dataclass(frozen=True)
class Catalogue:
    book_index_sha256: str
    retrieved_at: str
    works: tuple[tuple, ...]
    assignments: tuple[tuple[int, str, int], ...]

    def reference_rows(self):
        return tuple(
            (reference_id, SOURCE_ID, url, work_id, f"v2/{work_id}", digest, self.retrieved_at)
            for work_id, _, _, reference_id, url, digest, *_ in self.works
        )


def input_paths(root: Path) -> list[Path]:
    return [root / DATA / name for name in sorted(PINS)]


def _read_pinned(root: Path) -> dict[str, str]:
    result = {}
    for path in input_paths(root):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{path}: expected a regular CODH catalogue file")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != PINS[path.name]:
            raise ValueError(f"{path}: unexpected CODH catalogue digest")
        result[path.name] = raw.decode("utf-8")
    return result


def _work_row(work):
    work_id = work["id"]
    if work_id not in WORK_IDS or work["license"] != LICENSE_URL:
        raise ValueError(f"CODH catalogue: work outside the licensed scope: {work_id}")
    if (not re.fullmatch(r"[0-9a-f]{64}", work["sha256"]) or not work["title"]
            or not work["holding"] or not work["publisher"] or not work["catalogue"]
            or any(not url.startswith(("https://", "http://")) for url in work["catalogue"])):
        raise ValueError(f"CODH catalogue: incomplete work metadata: {work_id}")
    return (
        work_id, work["title"], SOURCE_ID, f"codh-tensho-{work_id.lower()}-book-index",
        f"{SOURCE_URL}{work_id}/", work["sha256"],
        ASSIGNMENT_TYPES.get(work_id, "source-assigned-head-character"),
        work["holding"], work["publisher"],
        json.dumps(work["catalogue"], ensure_ascii=False, separators=(",", ":")),
        "CC-BY-SA-4.0", LICENSE_URL, ATTRIBUTION,
    )


def _parse(inputs: dict[str, str]) -> Catalogue:
    manifest = json.loads(inputs["works.json"])
    if (manifest["version"] != 1 or manifest["sourceURL"] != SOURCE_URL
            or manifest["sourcePolicyURL"] != POLICY_URL):
        raise ValueError("CODH catalogue: unexpected source metadata")
    works = tuple(_work_row(work) for work in manifest["works"])
    if tuple(row[0] for row in works) != tuple(sorted(WORK_IDS)):
        raise ValueError("CODH catalogue: missing, duplicated or unordered work")
    rows = csv.reader(io.StringIO(inputs["assignments.tsv"], newline=""), delimiter="\t", strict=True)
    if next(rows, None) != ["work_id", "unicode", "crops"]:
        raise ValueError("CODH catalogue: unexpected assignment header")
    assignments = []
    counts = Counter()
    crop_counts = Counter()
    last = ("", 0)
    for work_id, code, count in rows:
        if (work_id not in WORK_IDS or not re.fullmatch(r"U\+[0-9A-F]{4,6}", code)
                or not re.fullmatch(r"[1-9][0-9]*", count)):
            raise ValueError(f"CODH catalogue: invalid assignment {work_id}/{code}/{count}")
        scalar = int(code[2:], 16)
        crops = int(count)
        key = (work_id, scalar)
        if (code != f"U+{scalar:04X}" or 0xD800 <= scalar <= 0xDFFF or scalar > 0x10FFFF
                or key <= last):
            raise ValueError(f"CODH catalogue: invalid, duplicated or unordered scalar {work_id}/{code}")
        counts[work_id] += 1
        crop_counts[work_id] += crops
        last = key
        if scalar not in {0x3013, 0xFFFD}:
            assignments.append((scalar, work_id, crops))

    for work in manifest["works"]:
        work_id = work["id"]
        if (counts[work_id], crop_counts[work_id]) != (work["characters"], work["occurrences"]):
            raise ValueError(f"CODH catalogue: assignment totals differ for {work_id}")
    return Catalogue(manifest["sourceSHA256"], manifest["retrievedAt"], works, tuple(sorted(assignments)))


SOURCE_FIELDS = ("url", "license", "licenseVersion", "licenseEvidenceURL", "revision", "sha256", "retrievedAt")
REF_FIELDS = ("id", "source", "url", "externalId", "revision", "snapshotHash", "retrievedAt")


def _verify_bindings(catalogue, sources, refs):
    expected = (
        SOURCE_URL, "CC-BY-SA", "4.0", LICENSE_EVIDENCE_URL, REVISION,
        catalogue.book_index_sha256, catalogue.retrieved_at,
    )
    if sources != [expected] or refs != list(catalogue.reference_rows()):
        raise ValueError("CODH catalogue: source or reference bindings differ from the pinned work indexes")


def validate_input_registry(root: Path, sources: dict, references: dict) -> None:
    related_references = [ref for ref in references.values() if ref["source"] == SOURCE_ID]
    if (SOURCE_ID not in sources and not related_references
            and not any(path.exists() or path.is_symlink() for path in input_paths(root))):
        return
    catalogue = _parse(_read_pinned(root))
    actual_source = sources.get(SOURCE_ID, {})
    _verify_bindings(
        catalogue, [tuple(actual_source.get(key) for key in SOURCE_FIELDS)],
        sorted(tuple(ref.get(key) for key in REF_FIELDS) for ref in related_references),
    )


def _verify_database_bindings(conn, catalogue):
    sources = conn.execute("""
        SELECT url, license, license_version, license_evidence_url, revision, sha256, retrieved_at
        FROM source WHERE id=?
    """, (SOURCE_ID,)).fetchall()
    refs = conn.execute("""
        SELECT id, source_id, url, external_id, revision, snapshot_hash, retrieved_at
        FROM reference WHERE source_id=? ORDER BY id
    """, (SOURCE_ID,)).fetchall()
    _verify_bindings(catalogue, sources, refs)


def reference_ids():
    return {f"codh-tensho-{work_id.lower()}-book-index" for work_id in WORK_IDS}


def _published_assignments(conn, catalogue):
    scalars = {scalar for scalar, in conn.execute("SELECT scalar FROM kanjidic_glyph")}
    return [row for row in catalogue.assignments if row[0] in scalars]


def _counts(conn, catalogue, assignments):
    extra = {row[0] for row in assignments}
    print_references = extra | {scalar for scalar, in conn.execute(
        "SELECT DISTINCT scalar FROM historical_form_reference"
    )}
    return {
        "historicalCatalogueWorks": len(catalogue.works),
        "historicalCatalogueAssignments": len(assignments),
        "historicalCatalogueCharacters": len(extra),
        "historicalPrintReferenceCharacters": len(print_references),
    }


def build_catalogue(conn: sqlite3.Connection, root: Path) -> dict[str, int]:
    catalogue = _parse(_read_pinned(root))
    _verify_database_bindings(conn, catalogue)
    assignments = _published_assignments(conn, catalogue)
    conn.executemany("INSERT INTO historical_catalogue_work VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", catalogue.works)
    conn.executemany("INSERT INTO historical_catalogue_assignment VALUES (?,?,?)", assignments)
    return _counts(conn, catalogue, assignments)


def verify_catalogue(conn: sqlite3.Connection, root: Path, *, required: bool = False) -> dict[str, int]:
    installed = dict(conn.execute(
        "SELECT name,type FROM sqlite_schema WHERE name IN (?,?,?)", tuple(OBJECTS),
    ))
    if not installed and not required:
        return {}
    if installed != OBJECTS:
        raise ValueError("CODH catalogue: missing or incompatible historical print reference schema")
    catalogue = _parse(_read_pinned(root))
    _verify_database_bindings(conn, catalogue)
    assignments = _published_assignments(conn, catalogue)
    if (conn.execute("SELECT * FROM historical_catalogue_work ORDER BY id").fetchall() != list(catalogue.works)
            or conn.execute("SELECT * FROM historical_catalogue_assignment ORDER BY scalar,work_id").fetchall()
            != assignments):
        raise ValueError("CODH catalogue: learner assignments or work metadata differ from the pinned catalogues")
    works = {row[0]: row for row in catalogue.works}
    gallery_prefix = "https://codh.rois.ac.jp/tensho/unicode/"
    expected = []
    for scalar, work_id, crops in assignments:
        _, title, source_id, ref_id, url, _, method, _, _, _, license_id, license_url, attribution = works[work_id]
        code = f"U+{scalar:04X}"
        expected.append((
            scalar, work_id, title, source_id, ref_id, url, "seal-script-work-index", method, crops,
            f"{url}#{code}", f"{gallery_prefix}{code}/#{work_id}", license_id, license_url, attribution,
        ))
    for scalar, work_id, title, source_id, ref_id, url, crops, gallery, license_id, license_url, attribution in (
        conn.execute("""
            SELECT scalar, work_id, title, source_id, reference_id, source_url,
                   count(*), description_url, license, license_url, attribution
            FROM historical_form_reference GROUP BY scalar, work_id
        """)
    ):
        expected.append((
            scalar, work_id, title, source_id, ref_id, url, "seal-script-scan-coordinates",
            "source-assigned-head-character", crops, f"{url}#U+{scalar:04X}", gallery,
            license_id, license_url, attribution,
        ))
    actual = conn.execute("SELECT * FROM historical_print_reference ORDER BY scalar,work_id").fetchall()
    if actual != sorted(expected):
        raise ValueError("CODH catalogue: historical print lookup links or provenance differ from the pinned catalogues")
    return _counts(conn, catalogue, assignments)
