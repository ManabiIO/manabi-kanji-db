from __future__ import annotations

from contextlib import closing
import gzip
from pathlib import Path
import sqlite3
import unittest
import xml.etree.ElementTree as ET

from kanjidb import learner_kanjidic, learner_structure

ROOT = Path(__file__).resolve().parents[1]
COUNTS = {
    "japaneseStructureCompleteCharacters": 12476,
    "japaneseStructurePartialCharacters": 494,
    "japaneseStructureSelfOnlyCharacters": 62,
    "japaneseStructureUnrepresentableCharacters": 1,
    "japaneseStructureUnavailableCharacters": 75,
    "japaneseStructureComponentOccurrences": 26549,
}


def dictionary(scalars):
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("CREATE TABLE kanjidic_glyph(scalar INTEGER PRIMARY KEY)")
    conn.executemany("INSERT INTO kanjidic_glyph VALUES (?)", [(scalar,) for scalar in scalars])
    conn.commit()
    return conn


class JapaneseStructureTests(unittest.TestCase):
    def test_entire_pinned_dictionary_without_an_explainer_table(self):
        path = ROOT / "sources" / f"kanjidic2-{learner_kanjidic.VERSION}.xml.gz"
        with gzip.open(path, "rb") as stream:
            entries = ET.parse(stream).getroot().findall("character")
        self.assertEqual(len(entries), 13108)
        with closing(dictionary(ord(entry.findtext("literal")) for entry in entries)) as conn:
            conn.executescript(learner_structure.SCHEMA)
            self.assertEqual(learner_structure.build_structure(conn, ROOT), COUNTS)
            self.assertEqual(learner_structure.verify_structure(conn, ROOT, required=True), COUNTS)
            self.assertEqual(conn.execute("SELECT count(*) FROM japanese_structure").fetchone(), (13108,))
            self.assertEqual(conn.execute(
                "SELECT count(DISTINCT scalar) FROM japanese_ids_component"
            ).fetchone(), (12842,))
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            plan = conn.execute(
                "EXPLAIN QUERY PLAN SELECT scalar FROM japanese_ids_component WHERE component_scalar=?",
                (ord("己"),),
            ).fetchall()
            self.assertTrue(any("japanese_ids_by_component" in row[-1] for row in plan), plan)

    def test_exact_scalars_source_flags_and_occurrences(self):
        literals = "巽巤一丑神神﨑𠮟"
        with closing(dictionary(map(ord, literals))) as conn:
            conn.executescript(learner_structure.SCHEMA)
            learner_structure.build_structure(conn, ROOT)
            rows = {chr(row[0]): row[1:] for row in conn.execute("""
                SELECT scalar, status, ids, source_flags, source_line, source_field, reference_id
                FROM japanese_structure
            """)}
            ref = learner_structure.REFERENCE_ID
            self.assertEqual(rows["巽"], ("complete", "⿱⿰己己共", "J", 4417, 4, ref))
            self.assertEqual(rows["巤"], ("partial", "⿳巛龱{16}", "G[H]TJK[V][B]", 4392, 3, ref))
            self.assertEqual(rows["𠮟"], ("complete", "⿰口七", "GJ[K]", 30912, 3, ref))
            self.assertEqual(rows["﨑"][:3], ("complete", "⿰山竒", "GJU"))
            self.assertEqual(rows["神"], ("unavailable", None, None, None, None, None))
            self.assertIsNotNone(rows["神"][1])
            self.assertEqual(rows["一"][:2], ("self-only", "一"))
            self.assertEqual(rows["丑"][:2], ("unrepresentable", "？"))
            self.assertEqual(conn.execute("""
                SELECT position_path, char(component_scalar)
                FROM japanese_ids_component WHERE scalar=? ORDER BY position_path
            """, (ord("巽"),)).fetchall(), [("1.1", "己"), ("1.2", "己"), ("2", "共")])
            self.assertEqual(conn.execute("""
                SELECT position_path, char(component_scalar)
                FROM japanese_ids_component WHERE scalar=? ORDER BY position_path
            """, (ord("巤"),)).fetchall(), [("1", "巛"), ("2", "龱")])

    def test_only_actual_japanese_source_and_known_untransformed_components(self):
        text = "U+5DFD\t巽\t^⿱巳共$(GHT[J])\t*Notes mentioning J"
        self.assertEqual(learner_structure._records(text, {ord("巽")}), ([], []))
        for ids, status, expected in [
            ("⿰⿾臣臣", "complete", [("2", ord("臣"), "ideograph")]),
            ("⿿了", "complete", []),
            ("⿱一⿻冂从", "partial", [("1", ord("一"), "ideograph")]),
            ("㇯東㇒", "partial", []),
            ("〾⿱鄕向", "partial", []),
            ("⿰𠂇⺝", "complete", [("1", ord("𠂇"), "ideograph"), ("2", ord("⺝"), "radical")]),
        ]:
            with self.subTest(ids=ids):
                self.assertEqual(learner_structure._parse_structure(ids, "全"), (status, expected))
        for ids in ("⿰口", "⿰口七口", "⿰口x"):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                learner_structure._parse_structure(ids, "全")

    def test_verifier_detects_partial_install_and_changed_content(self):
        with closing(dictionary([ord("巽")])) as conn:
            self.assertEqual(learner_structure.verify_structure(conn, ROOT), {})
            with self.assertRaisesRegex(ValueError, "schema"):
                learner_structure.verify_structure(conn, ROOT, required=True)
            conn.executescript(learner_structure.SCHEMA)
            learner_structure.build_structure(conn, ROOT)
            conn.commit()
            conn.execute("UPDATE japanese_ids_entry SET source_line=1")
            with self.assertRaisesRegex(ValueError, "differ from the pinned source"):
                learner_structure.verify_structure(conn, ROOT)
            conn.rollback()
            conn.execute("UPDATE japanese_ids_component SET component_scalar=component_scalar+1")
            with self.assertRaisesRegex(ValueError, "differ from the pinned source"):
                learner_structure.verify_structure(conn, ROOT)
            conn.rollback()
            conn.execute("DROP INDEX japanese_ids_by_component")
            with self.assertRaisesRegex(ValueError, "schema"):
                learner_structure.verify_structure(conn, ROOT)
