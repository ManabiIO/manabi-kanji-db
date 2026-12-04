from __future__ import annotations

from contextlib import closing
import gzip
import json
from pathlib import Path
import sqlite3
import unittest
import xml.etree.ElementTree as ET
import zlib

from kanjidb import learner_kanjidic, learner_priority
from scripts.audit_component_coverage import learner_inventory

ROOT = Path(__file__).resolve().parents[1]
COUNTS = {
    "priorityCharacters": 3136,
    "priorityJoyoCharacters": 2136,
    "priorityFrequentNonJoyoCharacters": 1000,
}


def _compressed(data):
    return zlib.compress(json.dumps(data, ensure_ascii=False).encode(), wbits=-15)


def _baseline_row(literal, grade=None, frequency=None):
    return ord(literal), _compressed({"literal": literal, "misc": {"grade": grade, "frequency": frequency}})


def _create_citations(conn):
    conn.executescript("""
        CREATE TABLE source(id, url, license, license_version, license_evidence_url, revision, sha256);
        CREATE TABLE reference(id, source_id, url, external_id, revision, snapshot_hash);
    """)
    p = learner_priority
    conn.execute("INSERT INTO source VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (p.SOURCE_ID, p.SOURCE_URL, "CC-BY-SA", "4.0", p.LICENSE_URL, p.REVISION, p.SHA256))
    conn.execute("INSERT INTO reference VALUES (?, ?, ?, ?, ?, ?)",
                 (p.REFERENCE_ID, p.SOURCE_ID, p.SOURCE_URL, "Kanji,Rank", p.REVISION, p.SHA256))


class LearnerPriorityTests(unittest.TestCase):
    def test_exact_frozen_priority_cohort_from_pinned_inputs(self):
        path = ROOT / "sources" / f"kanjidic2-{learner_kanjidic.VERSION}.xml.gz"
        with gzip.open(path, "rb") as stream:
            chars = ET.parse(stream).getroot().findall("character")
        records = []
        for char in chars:
            grade = char.findtext("misc/grade")
            frequency = char.findtext("misc/freq")
            records.append(_baseline_row(char.findtext("literal"), grade and int(grade), frequency and int(frequency)))
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("PRAGMA foreign_keys=ON; CREATE TABLE kanjidic_glyph(scalar INTEGER PRIMARY KEY, payload);")
            db.executemany("INSERT INTO kanjidic_glyph VALUES (?, ?)", records)
            self.assertEqual(learner_priority.verify_priority(db, ROOT), {})
            with self.assertRaisesRegex(ValueError, "cohort table"):
                learner_priority.verify_priority(db, ROOT, required=True)
            db.executescript(learner_priority.SCHEMA)
            _create_citations(db)
            self.assertEqual(learner_priority.build_priority(db, ROOT), COUNTS)
            self.assertEqual(learner_priority.verify_priority(db, ROOT, required=True), COUNTS)
            self.assertEqual(db.execute("""
                SELECT char(scalar), jiten_rank, jiten_source_line
                FROM learner_priority_character
                WHERE cohort='frequent-non-joyo' AND cohort_position IN (1, 1000)
                ORDER BY cohort_position
            """).fetchall(), [("嬉", 761, 762), ("膀", 3109, 3110)])
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            db.execute("UPDATE learner_priority_character SET jiten_rank=1 WHERE scalar=unicode('膀')")
            with self.assertRaisesRegex(ValueError, "rows differ from the pinned selection"):
                learner_priority.verify_priority(db, ROOT)

    def test_grade_precedes_ranking_and_ties_use_exact_scalar(self):
        rows = [(ord("神"), None, None), (ord("神"), 3, 100), (ord("虱"), 9, 1),
                (ord("朋"), 9, 30), (ord("丐"), None, None)]
        ranks = {ord("神"): (3, 8), ord("神"): (90, 10), ord("虱"): (3, 11), ord("朋"): (3, 12)}
        chosen = learner_priority.select_members(rows, ranks, limit=2)
        self.assertEqual([(chr(row[0]), row[1], row[2], row[4], row[5]) for row in chosen], [
            ("神", "joyo", 1, 100, 90), ("朋", "frequent-non-joyo", 1, 30, 3),
            ("虱", "frequent-non-joyo", 2, 1, 3),
        ])

    def test_audit_reconciles_members_and_keeps_sources_separate_from_approved_text(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE kanjidic_glyph(scalar INTEGER PRIMARY KEY, payload);
                CREATE TABLE explainer_glyph(block_id, scalar, byte_offset, byte_length);
                CREATE TABLE explainer_block(id, payload);
                CREATE TABLE approved_reading_example(character_literal);
                CREATE TABLE approved_claim(subject_literal, id, text, kind, subject_type, target_language, locale);
                CREATE TABLE story(claim_id, fictional);
                CREATE TABLE japanese_structure(scalar, status);
                CREATE TABLE japanese_ids_component(scalar);
                CREATE TABLE historical_catalogue_assignment(scalar, work_id);
                INSERT INTO approved_claim VALUES
                    ('神','origin-approved','A cited origin.','historical-origin','character','ja','en'),
                    ('神','story-approved','A fictional memory.','mnemonic','character','ja','en'),
                    ('朋','story-mismatch','Another fictional memory.','mnemonic','character','ja','en');
                INSERT INTO story VALUES ('story-approved',1),('story-mismatch',1);
                INSERT INTO japanese_structure VALUES (unicode('神'),'complete'),(unicode('朋'),'partial');
                INSERT INTO japanese_ids_component VALUES (unicode('神')),(unicode('朋')),(unicode('朋'));
                INSERT INTO historical_catalogue_assignment VALUES
                    (unicode('朋'),'work-a'),(unicode('朋'),'work-b'),(unicode('一'),'work-a');
            """ + learner_priority.SCHEMA)
            db.executemany("INSERT INTO kanjidic_glyph VALUES (?, ?)", [
                _baseline_row("神", 3, 200), _baseline_row("朋", 9, None), _baseline_row("一", 1, 3),
            ])
            db.executemany("INSERT INTO learner_priority_character VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
                (ord("神"), "joyo", 1, 3, 200, 304, 305, "jiten"),
                (ord("朋"), "frequent-non-joyo", 1, 9, None, 1611, 1612, "jiten"),
            ])
            for i, (literal, record) in enumerate([
                ("神", {"takeaway": {"kind": "formation", "text": "A cited origin."},
                       "memoryAid": "A fictional memory.", "strokes": ["M1,1"]}),
                ("朋", {"memoryAid": "Unrelated fictional text."}),
                ("一", {"strokes": ["M2,1"]}),
            ]):
                card = {"character": literal, **record}
                db.execute("INSERT INTO explainer_block VALUES (?, ?)", (i, _compressed(card)))
                byte_length = len(json.dumps(card, ensure_ascii=False).encode())
                db.execute("INSERT INTO explainer_glyph VALUES (?, ?, 0, ?)", (i, ord(literal), byte_length))
            report = learner_inventory(db, priority=True)
            counts = report["cohorts"]
            self.assertEqual([row["character"] for row in report["characters"]], ["神", "朋"])
            self.assertEqual(counts["priority"], counts["joyo"] + counts["frequent-non-joyo"])
            self.assertEqual(counts["priority"]["historicalPrintReference"], 1)
            self.assertEqual(counts["priority"]["japaneseStructureIndexedComponent"], 2)
            self.assertEqual(counts["priority"]["japaneseStructureDescription"], 2)
            self.assertEqual(counts["priority"]["displayedOriginClaims"], 1)
            self.assertEqual(counts["priority"]["approvedFictionalMnemonicClaims"], 1)
            self.assertEqual(counts["priority"]["fictionalMemoryAid"], 2)
            god, companion = report["characters"]
            self.assertEqual(god["frequencyRank"], 200)
            self.assertEqual(god["priority"]["jitenRank"], 304)
            self.assertIn("displayedOriginClaims", companion["gaps"])
            self.assertIn("approvedFictionalMnemonicClaims", companion["gaps"])
            self.assertNotIn("historicalPrintReference", companion["gaps"])
            self.assertEqual(learner_inventory(db, all_entries=True)["cohorts"]["all"]["characters"], 3)
            db.execute("DROP TABLE learner_priority_character")
            with self.assertRaisesRegex(ValueError, "no frozen priority cohort"):
                learner_inventory(db, priority=True)
