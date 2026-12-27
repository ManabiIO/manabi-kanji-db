"""Keep recognition evidence out of the aligned reading lesson contract."""
from copy import deepcopy
from pathlib import Path
import sqlite3
import tempfile
import unittest
import xml.etree.ElementTree as ET

from kanjidb import word_context as wc
from scripts.audit_word_contexts import check_entry


ROOT = Path(__file__).resolve().parents[1]


class RecognitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = wc.load(ROOT)

    def test_partial_research_extracts_and_missing_production_batches(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            wc.validate(root, {}, set())
            self.assertEqual(wc.research_rows(root), {})
            with self.assertRaisesRegex(ValueError, "approvals"):
                wc.load(root)
            (root / "data/learner").mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "approvals"):
                wc.validate(root, {}, set())
            (root / wc.DIRECTORY).mkdir()
            with self.assertRaisesRegex(ValueError, "approvals"):
                wc.research_rows(root)

    def test_exact_word_and_non_bmp_identity(self):
        for c in "珈琲":
            row = self.rows[c]
            self.assertEqual((row["word"], row["reading"], row["gloss"]), ("珈琲", "コーヒー", "coffee"))
            self.assertEqual(row["usage"], ["ateji", "usually-kana"])
            self.assertNotIn("targetReading", row)
        self.assertEqual(self.rows["𠮟"]["word"], "𠮟る")
        self.assertNotIn("叱", self.rows)
        self.assertEqual(self.rows["霜"]["reading"], "しも")
        self.assertEqual(self.rows["劉"]["reference"], wc.NAME)
        self.assertIsNone(self.rows["劉"]["entryID"])

    def test_search_only_spellings_are_not_display_examples(self):
        redirects = {c: (d["lookupKey"], d["word"]) for c, d in self.rows.items()
                     if wc.kind(d) == "dictionary-redirect"}
        self.assertEqual(redirects, {"瘦": ("瘦せる", "痩せる"), "啞": ("啞然", "唖然"), "眞": ("寫眞", "写真")})
        self.assertIn("rare-spelling", self.rows["嚙"]["usage"])
        self.assertIn("old-spelling", self.rows["繫"]["usage"])
        self.assertIn("dated", self.rows["朕"]["usage"])

    def test_stale_or_unscoped_approval_fails(self):
        row = self.rows["珈"].copy()
        row.pop("reviewedAt")
        for change in ({"reading": "コー"}, {"usage": []}, {"targetReading": "コー"},
                       {"reference": wc.NAME}, {"gloss": "ornamental hairpin"}, {"reviewer": row["author"]},
                       {"sense": True}, {"entryID": -1}, {"entryID": 1111111}, {"lookupKey": "珈琲"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                wc.validate_choice("珈", row | change)
        with self.assertRaises(ValueError):
            wc.validate_choice("琲", row)

    def test_archive_replay_respects_forms_and_sense_restrictions(self):
        entry = ET.fromstring("""<entry>
        <k_ele><keb>写真</keb></k_ele>
        <k_ele><keb>寫眞</keb><ke_inf>search-only kanji form</ke_inf></k_ele>
        <r_ele><reb>しゃしん</reb></r_ele><sense><gloss>photograph</gloss></sense></entry>""")
        row = self.rows["眞"]
        check_entry(entry, row)
        for parent, tag, text in (("r_ele", "re_restr", "別"), ("r_ele", "re_nokanji", ""),
                                  ("r_ele", "re_inf", "rarely used kana form"),
                                  ("sense", "stagk", "別"), ("sense", "stagr", "べつ"),
                                  ("sense", "misc", "archaism"), ("sense", "misc", "dated term"),
                                  ("k_ele", "ke_inf", "rarely used kanji form")):
            changed = deepcopy(entry)
            ET.SubElement(changed.find(parent), tag).text = text
            with self.subTest(change=tag), self.assertRaises(ValueError):
                check_entry(changed, row)
        for change in ({"word": "寫眞"}, {"lookupKey": "冩眞"}, {"sense": 2}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_entry(entry, row | change)

    def test_projection_rejects_missing_changed_or_overlapping_contexts(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.assertEqual(wc.verify(db, ROOT), {})
        with self.assertRaisesRegex(ValueError, "missing word context"):
            wc.verify(db, ROOT, required=True)
        db.executescript("""
        CREATE TABLE reference(id,source_id,url,revision,snapshot_hash);
        CREATE TABLE learner_priority_character(scalar INTEGER PRIMARY KEY,cohort,cohort_position);
        """ + wc.schema(learner=True))
        db.executemany("INSERT INTO reference VALUES (?,?,?,?,?)", ((k, *v) for k, v in wc.REFERENCES.items()))
        db.executemany(wc.INSERT, wc.projection(self.rows, learner=True))
        self.assertEqual(sum(wc.verify(db, ROOT).values()), 438)
        examples = {chr(0x20000 + i) for i in range(3136 - len(self.rows))}
        literals = sorted(examples | self.rows.keys())
        db.executemany("INSERT INTO learner_priority_character VALUES (?,?,?)", (
            (ord(c), "joyo", i) if i <= 2136 else (ord(c), "frequent-non-joyo", i - 2136)
            for i, c in enumerate(literals, 1)))
        wc.verify_coverage(db, examples)
        for changed in (examples | {"珈"}, examples - {min(examples)}):
            with self.assertRaisesRegex(ValueError, "incomplete or overlapping"):
                wc.verify_coverage(db, changed)
        for sql in ("UPDATE word_context SET gloss='wrong' WHERE scalar=unicode('珈')",
                    "DELETE FROM word_context WHERE scalar=unicode('瘦')",
                    "UPDATE reference SET snapshot_hash='changed'"):
            db.execute("SAVEPOINT edit")
            db.execute(sql)
            with self.assertRaises(ValueError):
                wc.verify(db, ROOT)
            db.execute("ROLLBACK TO edit")
            db.execute("RELEASE edit")
