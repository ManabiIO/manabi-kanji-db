from __future__ import annotations

from contextlib import closing
import gzip
from pathlib import Path
import sqlite3
import unittest
import xml.etree.ElementTree as ET

from kanjidb import codh_history as codh

ROOT = Path(__file__).resolve().parents[1]
COUNTS = {
    "historicalReferenceCharacters": 6660,
    "historicalReferenceOccurrences": 6695,
    "historicalReferenceScans": 626,
}


def database(scalars):
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("CREATE TABLE kanjidic_glyph(scalar INTEGER PRIMARY KEY)")
    conn.executemany("INSERT INTO kanjidic_glyph VALUES (?)", [(scalar,) for scalar in scalars])
    conn.commit()
    return conn


class CODHHistoryTests(unittest.TestCase):
    def test_release_counts_and_ordinary_lookup_without_explainer(self):
        with gzip.open(ROOT / "sources/kanjidic2-2026-332.xml.gz", "rb") as source:
            entries = ET.parse(source).getroot().findall("character")
        grades = {ord(entry.findtext("literal")): entry.findtext("misc/grade") for entry in entries}
        self.assertEqual(len(grades), 13108)
        with closing(database(grades)) as conn:
            conn.executescript(codh.SCHEMA)
            self.assertEqual(codh.build_historical_references(conn, ROOT), COUNTS)
            self.assertEqual(codh.verify_historical_references(conn, ROOT, required=True), COUNTS)
            scalars = {scalar for scalar, in conn.execute("SELECT DISTINCT scalar FROM historical_form_reference")}
            self.assertEqual(sum(grades[s] in {"1", "2", "3", "4", "5", "6", "8"} for s in scalars), 1523)
            self.assertEqual(sum(s > 0xFFFF for s in scalars), 15)
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            plan = conn.execute(
                "EXPLAIN QUERY PLAN SELECT media_url FROM historical_form_reference WHERE scalar=?",
                (ord("下"),),
            ).fetchall()
            self.assertTrue(any("SEARCH o USING PRIMARY KEY (scalar=?)" in row[-1] for row in plan), plan)

    def test_exact_links_include_multiple_positions_and_raw_scalars(self):
        with closing(database([0x4E00, 0x4E0B, 0x56DB, 0xFA31, 0x26CDD, 0x8AC8, 0x0041])) as conn:
            conn.executescript(codh.SCHEMA)
            self.assertEqual(codh.build_historical_references(conn, ROOT), {
                "historicalReferenceCharacters": 6, "historicalReferenceOccurrences": 7,
                "historicalReferenceScans": 6,
            })
            study = conn.execute("""
                SELECT description_url, original_scan_url, media_url, width, height
                FROM historical_form_reference WHERE scalar=? ORDER BY x, y
            """, (ord("下"),)).fetchall()
            expected = [
                ("https://codh.rois.ac.jp/tensho/unicode/U+4E0B/#TE00039",
                 "http://kanji.zinbun.kyoto-u.ac.jp/db-machine/toho/L/A0280017.jpg",
                 codh.BOOK_URL + f"characters/U+4E0B/U+4E0B_TE00039_0001_1_X{x:04d}_Y{y:04d}.jpg",
                 width, height)
                for x, y, width, height in [(1843, 1667, 104, 181), (1846, 856, 119, 176)]
            ]
            self.assertEqual(study, expected)
            paths = dict(conn.execute("SELECT scalar, media_url FROM historical_form_reference WHERE scalar>=0xFA31"))
            self.assertIn("characters/U+FA31/U+FA31_", paths[0xFA31])
            self.assertIn("characters/U+26CDD/U+26CDD_", paths[0x26CDD])
            self.assertIsNone(conn.execute("SELECT 1 FROM historical_form_reference WHERE scalar=0x41").fetchone())
            self.assertEqual(conn.execute("SELECT x, y, width, height FROM historical_form_reference WHERE scalar=0x8AC8").fetchone(),
                             (402, 828, None, None))

    def test_verifier_detects_wrong_rows_and_links(self):
        with closing(database([0x4E00])) as conn:
            self.assertEqual(codh.verify_historical_references(conn, ROOT), {})
            with self.assertRaisesRegex(ValueError, "schema"):
                codh.verify_historical_references(conn, ROOT, required=True)
            conn.executescript(codh.SCHEMA)
            codh.build_historical_references(conn, ROOT)
            conn.commit()
            with self.subTest("rectangle"):
                conn.execute("UPDATE historical_reference_occurrence SET x=x+1")
                with self.assertRaisesRegex(ValueError, "rows differ"):
                    codh.verify_historical_references(conn, ROOT, required=True)
                conn.rollback()
            with self.subTest("wrong media link"):
                original, = conn.execute(
                    "SELECT sql FROM sqlite_schema WHERE name='historical_form_reference'"
                ).fetchone()
                incorrect = original.replace("characters/U+", "invalid/U+")
                conn.executescript("DROP VIEW historical_form_reference; " + incorrect)
                with self.assertRaisesRegex(ValueError, "links or provenance differ"):
                    codh.verify_historical_references(conn, ROOT, required=True)
                conn.executescript("DROP VIEW historical_form_reference; " + original)
            with self.subTest("partial schema"):
                conn.execute("ALTER TABLE historical_reference_occurrence RENAME TO renamed_catalogue")
                with self.assertRaisesRegex(ValueError, "schema"):
                    codh.verify_historical_references(conn, ROOT, required=True)

    def test_invalid_scalars_overlap_duplicate_positions_and_article_drift(self):
        inputs = codh._pinned_inputs(ROOT)
        coordinates = inputs["TE00039_coordinate.csv"]
        first = "U+79A7,TE00039_0001_1,557,819,B0001,C0001,137,195,0"
        self.assertIn(first, coordinates)
        for name, replacement, error in [
            ("replacement mark", first.replace("U+79A7", "U+3013"), "unsupported assignment"),
            ("surrogate", first.replace("U+79A7", "U+D800"), "unsupported assignment"),
            ("overlap", first[:-1] + "1", "unreviewed"),
            ("missing extent", first.replace("137,195", ","), "expected unsigned integer"),
            ("duplicate position", first + "\n" + first.replace("U+79A7", "U+4E00"), "ambiguous crop"),
        ]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, error):
                codh._parse_catalog(inputs | {"TE00039_coordinate.csv": coordinates.replace(first, replacement, 1)})
        with self.assertRaisesRegex(ValueError, "pinned book index"):
            codh._parse_catalog(inputs | {"book-index.csv": inputs["book-index.csv"].replace("U+4E00,1", "U+4E00,2", 1)})
        with self.assertRaisesRegex(ValueError, "pinned archive directory"):
            codh._parse_catalog(inputs | {"selected-archive-members.txt": inputs["selected-archive-members.txt"].split("\n", 1)[1]})
