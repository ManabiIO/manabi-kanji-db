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

    def test_independent_reviewer_and_complete_cohort_ranks(self):
        row = self.rows["珈"].copy()
        row.pop("reviewedAt")
        for name, alias in (("JMdict contributors", "JMDICT   Contributors"),
                            ("OpenAI Codex (/root)", "Editorial reviewer (/ROOT)"),
                            ("/root/author", "Agent (/root/author)")):
            self.assertEqual(wc.reviewer_id(name), wc.reviewer_id(alias))
        self.assertNotEqual(wc.reviewer_id("/root"), wc.reviewer_id("/root/other"))
        row.update(author="OpenAI Codex (/root)", authorType="agent", reviewer="Reviewer (/root)")
        row["revision"] = wc.revision("珈", row)
        with self.assertRaisesRegex(ValueError, "independent review"):
            wc.validate_choice("珈", row)
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE learner_priority_character(scalar PRIMARY KEY,cohort,cohort_position)")
        db.execute("CREATE TABLE word_context(scalar PRIMARY KEY)")
        db.executemany("INSERT INTO learner_priority_character VALUES (?,?,?)",
                       ((i, "joyo", i) if i <= 2136 else (i, "frequent-non-joyo", i - 2136)
                        for i in range(1, 3137)))
        examples = set(map(chr, range(1, 3137)))
        wc.verify_coverage(db, examples)
        db.execute("UPDATE learner_priority_character SET cohort_position=1 WHERE scalar=2136")
        with self.assertRaisesRegex(ValueError, "ranks"):
            wc.verify_coverage(db, examples)

    def test_spellings_bound_to_reviewed_entry_and_usage(self):
        rows = wc.load_spellings(ROOT, self.rows)
        self.assertEqual(len(rows), 32)
        self.assertEqual({c for c, r in rows.items() if r["kind"] == "kana"}, set("侭於此蕩齎"))
        for c, form in zip("廣嚙斃於", ("広告", "噛む", "倒れる", "において")):
            self.assertEqual(rows[c]["form"], form)
            self.assertEqual(rows[c]["contextRevision"], self.rows[c]["revision"])
        for c, changes in (("廣", {"form": "廣告"}), ("廣", {"kind": "kana", "form": "こうこく"}),
                           ("此", {"form": "それ"}), ("廣", {"contextRevision": "stale"}),
                           ("廣", {"form": "??"}), ("廣", {"form": "こうこく"}),
                           ("廣", {"reviewedAt": "20260231"}), ("廣", {"reviewer": "JMdict contributors"}),
                           ("廣", {"rationale": " "}), ("廣", {"unknown": True})):
            with self.subTest(c=c, changes=changes), self.assertRaises(ValueError):
                wc.validate_spelling(c, rows[c] | changes, self.rows[c])

    def test_alternatives_and_redirects_must_share_reading_and_sense(self):
        entry = ET.fromstring("""<entry>
        <k_ele><keb>廣告</keb><ke_inf>word containing out-dated kanji or kanji usage</ke_inf></k_ele>
        <k_ele><keb>広告</keb></k_ele>
        <r_ele><reb>こうこく</reb></r_ele><sense><gloss>advertisement</gloss></sense></entry>""")
        row = self.rows["廣"]
        item = wc.load_spellings(ROOT, self.rows)["廣"]
        check_entry(entry, row, item)
        for tag in ("rarely used kanji form", "search-only kanji form", "irregular kanji usage",
                    "word containing out-dated kanji or kanji usage"):
            changed = deepcopy(entry)
            ET.SubElement(changed.findall("k_ele")[1], "ke_inf").text = tag
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "unflagged"):
                check_entry(changed, row, item)
        for parent, tag in (("r_ele", "re_restr"), ("sense", "stagk")):
            changed = deepcopy(entry)
            ET.SubElement(changed.find(parent), tag).text = "廣告"
            with self.assertRaisesRegex(ValueError, "restricted"):
                check_entry(changed, row, item)
            ET.SubElement(changed.findall("k_ele")[1], "ke_inf").text = "search-only kanji form"
            with self.assertRaisesRegex(ValueError, "restricted"):
                check_entry(changed, row | {"lookupKey": "広告"})

    def test_projected_alternatives_preserve_literal_and_approval(self):
        research = sqlite3.connect(":memory:")
        db = sqlite3.connect(":memory:")
        self.addCleanup(research.close)
        self.addCleanup(db.close)
        self.assertEqual(wc.verify_spellings(db, ROOT), {})
        with self.assertRaisesRegex(ValueError, "missing"):
            wc.verify_spellings(db, ROOT, required=True)
        research.executescript(wc.schema() + wc.spelling_schema())
        research.executemany(wc.INSERT, wc.projection(self.rows, learner=False))
        rows = wc.load_spellings(ROOT, self.rows)
        research.executemany(wc.SPELLING_INSERT, wc.spelling_projection(rows, learner=False))
        db.executescript(wc.schema(learner=True) + wc.spelling_schema(learner=True))
        self.assertEqual(wc.install(db, research)[wc.SPELLING_COUNT], 32)
        self.assertEqual(wc.verify_spellings(db, ROOT), {wc.SPELLING_COUNT: 32})
        for sql in ("UPDATE word_context_spelling SET form='別'", "DELETE FROM word_context_spelling",
                    "UPDATE word_context_spelling SET context_revision='wrong'"):
            db.execute("SAVEPOINT edit")
            db.execute(sql)
            with self.assertRaisesRegex(ValueError, "differ"):
                wc.verify_spellings(db, ROOT)
            db.execute("ROLLBACK TO edit")
            db.execute("RELEASE edit")

    def test_spelling_inventory_and_changed_approval_fail_closed(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            dest = root / wc.DIRECTORY / "word-spellings.yaml"
            dest.parent.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "missing spelling reviews"):
                wc.load_spellings(root, self.rows)
            raw = (ROOT / wc.DIRECTORY / dest.name).read_text()
            for current, replacement, reason in (
                    ("  廣:", "  劉:", "mismatch"),
                    ("form: 広告", "form: 別名", "approvals"),
                    ("form: 広告", "form: 広告\n    form: 宣伝", "duplicate"),
                    ("reference: " + wc.JMDICT, "reference: " + wc.NAME, "header")):
                self.assertEqual(raw.count(current), 1)
                dest.write_text(raw.replace(current, replacement))
                with self.subTest(change=replacement), self.assertRaisesRegex(ValueError, reason):
                    wc.load_spellings(root, self.rows)

    def test_spelling_foreign_key_requires_the_same_reviewed_parent(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE learner_priority_character(scalar INTEGER PRIMARY KEY);
            """ + wc.schema(learner=True) + wc.spelling_schema(learner=True))
        db.executemany("INSERT INTO learner_priority_character VALUES (?)", [(ord(c),) for c in self.rows])
        db.executemany(wc.INSERT, wc.projection(self.rows, learner=True))
        rows = wc.load_spellings(ROOT, self.rows)
        crossed = {"廣": rows["廣"] | {"contextRevision": self.rows["醬"]["revision"]}}
        with self.assertRaises(sqlite3.IntegrityError):
            db.executemany(wc.SPELLING_INSERT, wc.spelling_projection(crossed, learner=True))
        db.executemany(wc.SPELLING_INSERT, wc.spelling_projection(rows, learner=True))
        self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
