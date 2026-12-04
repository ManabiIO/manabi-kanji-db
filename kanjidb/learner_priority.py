"""Select the learner's frozen Jōyō and frequent non-Jōyō priority cohorts."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import zlib

REVISION = "2026-12-03"
SOURCE_FILE = Path(f"sources/jiten-kanji-{REVISION}.csv")
SOURCE_URL = "https://api.jiten.moe/api/frequency-list/download-kanji?downloadType=csv"
LICENSE_URL = "https://jiten.moe/frequency-dictionaries"
SOURCE_ID = f"jiten-kanji-frequency-{REVISION}"
REFERENCE_ID = f"jiten-kanji-frequency-{REVISION}-csv"
SHA256 = "59a67cc30fbc863acf2632dd4fe717e66fa038f533f0506d0c9e8481b463d89d"
MEMBERSHIP_SHA256 = "8551fbf9a3608de2bca550cc8a3499b1d4c368c4c782dd00e6a9ea6ccf49379d"
TOTAL_DICTIONARY = 13108
TOTAL_JOYO = 2136
TOTAL_FREQUENT_NON_JOYO = 1000
JOYO_GRADES = {1, 2, 3, 4, 5, 6, 8}
COUNT_FIELDS = ("priorityCharacters", "priorityJoyoCharacters", "priorityFrequentNonJoyoCharacters")

SCHEMA = """
CREATE TABLE learner_priority_character(
    scalar INTEGER PRIMARY KEY REFERENCES kanjidic_glyph(scalar),
    cohort TEXT NOT NULL CHECK(cohort IN ('joyo', 'frequent-non-joyo')),
    cohort_position INTEGER NOT NULL CHECK(cohort_position > 0),
    kanjidic_grade INTEGER,
    kanjidic_frequency_rank INTEGER,
    jiten_rank INTEGER NOT NULL CHECK(jiten_rank > 0),
    jiten_source_line INTEGER NOT NULL CHECK(jiten_source_line >= 2),
    jiten_reference_id TEXT NOT NULL,
    UNIQUE(cohort, cohort_position)
);
"""


def _rank_rows(root: Path) -> dict[int, tuple[int, int]]:
    path = root / SOURCE_FILE
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{path}: missing pinned Jiten kanji frequency CSV")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"{path}: unexpected Jiten kanji frequency SHA-256")
    reader = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
    if next(reader, None) != ["Kanji", "Rank"]:
        raise ValueError("unexpected Jiten CSV header")
    ranks = {}
    for literal, rank in reader:
        if (len(literal) != 1 or 0xD800 <= ord(literal) <= 0xDFFF or ord(literal) in ranks
                or not rank.isascii() or not rank.isdecimal() or int(rank) < 1):
            raise ValueError(f"invalid or duplicate rank at Jiten CSV line {reader.line_num}")
        ranks[ord(literal)] = (int(rank), reader.line_num)
    if len(ranks) != 14271:
        raise ValueError("unexpected count in pinned Jiten CSV")
    return ranks


def select_members(records, ranks, *, limit=TOTAL_FREQUENT_NON_JOYO):
    """Build the disjoint cohorts by grade, Japanese corpus rank, and exact scalar."""
    joyo = sorted((row for row in records if row[1] in JOYO_GRADES), key=lambda row: row[0])
    other = sorted(
        (row for row in records if row[1] not in JOYO_GRADES and row[0] in ranks),
        key=lambda row: (ranks[row[0]][0], row[0]),
    )[:limit]
    return [(
        scalar, cohort, position, grade, frequency, *ranks[scalar], REFERENCE_ID,
    ) for cohort, selected in (("joyo", joyo), ("frequent-non-joyo", other))
        for position, (scalar, grade, frequency) in enumerate(selected, 1)]


def _expected(conn: sqlite3.Connection, root: Path):
    records = []
    for scalar, payload in conn.execute("SELECT scalar,payload FROM kanjidic_glyph"):
        glyph = json.loads(zlib.decompress(payload, -15))
        misc = glyph["misc"]
        records.append((scalar, misc.get("grade"), misc.get("frequency")))
    if len(records) != TOTAL_DICTIONARY:
        raise ValueError("unexpected KANJIDIC2 inventory size for the learner priority cohort")
    members = select_members(records, _rank_rows(root))
    serialized = "".join(f"{scalar:06X}\t{cohort}\t{position}\t{rank}\n"
                         for scalar, cohort, position, _, _, rank, _, _ in members)
    if hashlib.sha256(serialized.encode("ascii")).hexdigest() != MEMBERSHIP_SHA256:
        raise ValueError("learner priority cohort differs from the frozen character selection")
    joyo = sum(row[1] == "joyo" for row in members)
    if (joyo, len(members) - joyo) != (TOTAL_JOYO, TOTAL_FREQUENT_NON_JOYO):
        raise ValueError("unexpected Jōyō and non-Jōyō priority cohort sizes")
    return sorted(members), dict(zip(COUNT_FIELDS, (len(members), joyo, len(members) - joyo)))


def build_priority(conn: sqlite3.Connection, root: Path) -> dict[str, int]:
    members, counts = _expected(conn, root)
    conn.executemany("INSERT INTO learner_priority_character VALUES (?, ?, ?, ?, ?, ?, ?, ?)", members)
    return counts


def verify_priority(conn: sqlite3.Connection, root: Path, *, required: bool = False) -> dict[str, int]:
    installed = conn.execute(
        "SELECT type FROM sqlite_schema WHERE name='learner_priority_character'"
    ).fetchone()
    if installed is None and not required:
        return {}
    if installed != ("table",):
        raise ValueError("learner priority cohort table is missing")
    members, counts = _expected(conn, root)
    actual = conn.execute("SELECT * FROM learner_priority_character ORDER BY scalar").fetchall()
    if actual != members:
        raise ValueError("learner priority cohort rows differ from the pinned selection")
    verify_source_binding(conn)
    return counts


def verify_source_binding(conn: sqlite3.Connection) -> None:
    source = conn.execute("""
        SELECT url,license,license_version,license_evidence_url,revision,sha256 FROM source WHERE id=?
    """, (SOURCE_ID,)).fetchone()
    reference = conn.execute("""
        SELECT source_id,url,external_id,revision,snapshot_hash FROM reference WHERE id=?
    """, (REFERENCE_ID,)).fetchone()
    if (source != (SOURCE_URL, "CC-BY-SA", "4.0", LICENSE_URL, REVISION, SHA256)
            or reference != (SOURCE_ID, SOURCE_URL, "Kanji,Rank", REVISION, SHA256)):
        raise ValueError("learner priority frequency source or citation differs from the pinned Jiten CSV")
