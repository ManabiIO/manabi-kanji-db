import copy
import json
import sqlite3
import unittest
import zlib
from contextlib import closing

from kanjidb.learner_geometry import KANJIVG_REVISION
from kanjidb.learner_kanjidic import classical_radical
from kanjidb.learner_visual_names import approved_names, project_names
from scripts.audit_component_coverage import learner_inventory


class VisualNameTests(unittest.TestCase):
    def setUp(self):
        self.record = {
            "character": "杣",
            "sourceURLs": [f"https://github.com/KanjiVG/kanjivg/blob/{KANJIVG_REVISION}/kanji/06763.svg"],
            "groups": [{"id": "wood", "parent": "root", "strokes": [0, 1, 2, 3],
                        "attributes": {"element": "木", "radical": "general"}}],
            "components": [{"id": "wood", "groups": ["wood"], "shape": "木", "roles": ["Part"],
                            "strokes": [0, 1, 2, 3]}],
        }
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE kanjidic_classical_radical(scalar,radical_number);
            CREATE TABLE approved_claim(subject_id,id,text,kind,subject_type,target_language,locale);
            CREATE TABLE claim_evidence(claim_id, reference_id, claim_field, support_type);
            INSERT INTO claim_evidence VALUES ('wood-name','kanji-alive-radicals-csv','claimText','adapted-wording');
            INSERT INTO approved_claim VALUES ('cmp-u6728','wood-name','tree','visual-name','component','ja','en');
            INSERT INTO kanjidic_classical_radical VALUES (26467,75),(26408,75);
        """)

    def test_drawn_radical_receives_cited_name_and_keeps_its_role(self):
        # Use exact scalars; fixture avoids a source archive or network dependency.
        self.assertEqual(ord("杣"), 26467)
        self.assertEqual(project_names({"杣": self.record}, self.db, []), 1)
        part = self.record["components"][0]
        self.assertEqual((part["label"], part["visualNameClaim"], part["roles"]), ("tree", "wood-name", ["Part"]))
        self.assertEqual(project_names({"杣": self.record}, self.db, []), 0)

    def test_ambiguous_split_or_held_occurrence_keeps_its_existing_display(self):
        cases = [
            ("existing label", lambda r: r["components"][0].update(label="existing")),
            ("other role", lambda r: r["components"][0].update(roles=["Sound"])),
            ("original", lambda r: r["groups"][0]["attributes"].update(original="肉")),
            ("variant", lambda r: r["groups"][0]["attributes"].update(variant="true")),
            ("split", lambda r: r["groups"][0]["attributes"].update(part="1")),
            ("group span", lambda r: r["components"][0]["groups"].append("second")),
            ("stroke mismatch", lambda r: r["components"][0]["strokes"].pop()),
            ("second radical", lambda r: r["groups"].append(dict(r["groups"][0], id="second"))),
            ("other revision", lambda r: r.update(sourceURLs=[])),
        ]
        for name, mutate in cases:
            with self.subTest(name=name):
                record = copy.deepcopy(self.record)
                mutate(record)
                self.assertEqual(project_names({"杣": record}, self.db, []), 0)
        self.assertEqual(project_names({"杣": self.record}, self.db,
                                       [{"character": "杣", "occurrence": "wood"}]), 0)
        self.db.execute("UPDATE kanjidic_classical_radical SET radical_number=74 WHERE scalar=?", (ord("杣"),))
        self.assertEqual(project_names({"杣": self.record}, self.db, []), 0)
        self.db.execute("INSERT INTO approved_claim SELECT subject_id,'second',text,kind,subject_type,target_language,locale FROM approved_claim")
        self.assertNotIn("cmp-u6728", approved_names(self.db))

    def test_occurrence_scoped_name_neither_replaces_nor_hides_a_general_name(self):
        self.db.execute("INSERT INTO approved_claim VALUES ('cmp-u6728','prop','coat rack','visual-name','component','ja','en')")
        self.db.execute("INSERT INTO claim_evidence VALUES ('prop','kanjivg-test','claimText','mnemonic-visual-name')")
        self.assertEqual(approved_names(self.db), {"cmp-u6728": ("wood-name", "tree")})
        self.db.execute("DELETE FROM approved_claim WHERE id='wood-name'")
        self.assertEqual(approved_names(self.db), {})

    def test_story_only_label_is_not_a_general_radical_name(self):
        self.db.execute("UPDATE claim_evidence SET support_type='selected-component-label'")
        self.assertEqual(project_names({"杣": self.record}, self.db, []), 0)

    def test_conflicting_classical_numbers_fail_before_indexing(self):
        for numbers in ([], [0], [215], [75, 74]):
            with self.subTest(numbers=numbers), self.assertRaisesRegex(ValueError, "杣"):
                classical_radical({"literal": "杣", "radicals": [{"type": "classical", "value": n} for n in numbers]})


class DictionaryCoverageTests(unittest.TestCase):
    def test_summary_keeps_dictionary_and_drawing_denominators_separate(self):
        def encode(record):
            data = json.dumps(record).encode()
            compressor = zlib.compressobj(wbits=-15)
            return data, compressor.compress(data) + compressor.flush()

        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE kanjidic_glyph(scalar,payload);
                CREATE TABLE explainer_glyph(block_id,scalar,byte_offset,byte_length);
                CREATE TABLE explainer_block(id,payload);
                CREATE TABLE approved_reading_example(character_literal);
                INSERT INTO approved_reading_example VALUES ('杣'), ('杣');
            """)
            for literal, grade in (("木", 1), ("杣", None)):
                _, packed = encode({"literal": literal, "misc": {"grade": grade},
                                    "radicals": [{"type": "classical", "value": 75}]})
                db.execute("INSERT INTO kanjidic_glyph VALUES (?,?)", (ord(literal), packed))
            for i, literal in enumerate(("木", "外")):
                data, packed = encode({"character": literal, "components": [], "strokes": [{"id": "s1"}]})
                db.execute("INSERT INTO explainer_glyph VALUES (?,?,0,?)", (i, ord(literal), len(data)))
                db.execute("INSERT INTO explainer_block VALUES (?,?)", (i, packed))
            report = learner_inventory(db, all_entries=True)
        self.assertEqual(report["explainerGlyphsOutsideDictionary"], 1)
        cohorts = report["cohorts"]
        self.assertEqual(cohorts["all"]["characters"], 2)
        self.assertEqual(cohorts["all"]["drawing"], 1)
        self.assertEqual(cohorts["outside-joyo"]["drawing"], 0)
        self.assertEqual(cohorts["ungraded"]["approvedReadingExample"], 1)
        self.assertEqual(cohorts["grade-1"]["reviewedHistory"], 0)
