import json
import sqlite3
import unittest
import zlib
from contextlib import closing

from scripts.audit_component_coverage import learner_card_evidence, learner_inventory


class LearnerCoverageTests(unittest.TestCase):
    def test_withheld_sound_stays_hidden_alongside_a_fictional_memory_aid(self):
        record = {
            "components": [{"id": "right", "shape": "青", "roles": ["Sound"],
                            "readingRelationship": {"defaultReading": "セイ", "usefulReadings": []}}],
            "memoryAid": "A fictional scene.",
            "formationEvidence": [{"reasons": ["form-mismatch"]}],
        }
        evidence = learner_card_evidence(record)
        self.assertEqual(evidence["usefulSoundParts"], [])
        self.assertTrue(evidence["fictionalMemoryAid"])
        self.assertFalse(evidence["wholeCharacterLesson"])
        self.assertEqual(evidence["formationReviewReasons"], ["form-mismatch"])

    def test_whole_character_lesson_does_not_require_individual_meaning_roles(self):
        record = {"takeaway": {"kind": "formation", "text": "Three strokes represent three."},
                  "components": [{"id": "stroke", "shape": "一", "roles": ["Part"], "label": "one"}]}
        evidence = learner_card_evidence(record)
        self.assertTrue(evidence["wholeCharacterLesson"])
        self.assertEqual(evidence["meaningParts"], [])

    def test_meaning_and_useful_reading_keep_distinct_occurrences(self):
        record = {"components": [
            {"id": "left", "shape": "日", "roles": ["Meaning"], "roleContent": {"Meaning": {"label": "day"}}},
            {"id": "right", "shape": "寺", "roles": ["Sound"], "readingRelationship": {"defaultReading": "ジ"}},
        ]}
        evidence = learner_card_evidence(record)
        self.assertEqual(evidence["meaningParts"], [{"form": "日", "group": "left", "label": "day"}])
        self.assertEqual(evidence["usefulSoundParts"], [{"form": "寺", "group": "right", "readings": ["ジ"]}])

    def test_history_family_previews_and_replacements_are_distinct(self):
        record = {
            "reviewedHistory": {"text": "An early form shows a person resting.",
                               "claimID": "historical-origin-u5bbf", "sourceTitle": "CUHK",
                               "sourceURL": "https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/search.php?word=宿"},
            "wholeCharacterLessons": [{"kind": "history", "text": "A historical note."}],
            "usedAsComponent": [{"role": "Sound", "previewCharacter": "忠", "previewClue": "チュウ"},
                                {"role": "Meaning", "characters": ["他"]}],
            "components": [{"id": "inner", "shape": "玉", "roles": ["Changed form"], "label": "replaces 或"}],
        }
        evidence = learner_card_evidence(record)
        self.assertEqual(evidence["reviewedHistory"], record["reviewedHistory"])
        self.assertEqual(evidence["historyLessons"], ["A historical note."])
        self.assertEqual(evidence["familyPreviews"], [{"role": "Sound", "character": "忠", "clue": "チュウ"}])
        self.assertEqual(evidence["changedFormLabels"], [{"form": "玉", "group": "inner", "label": "replaces 或"}])
        self.assertFalse(evidence["wholeCharacterLesson"])
        self.assertEqual(evidence["meaningParts"], [])

    def test_summary_counts_overlaps_once_and_includes_entries_without_drawings(self):
        def encode(value):
            return json.dumps(value, ensure_ascii=False).encode()

        def compress(raw):
            compressor = zlib.compressobj(wbits=-15)
            return compressor.compress(raw) + compressor.flush()

        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE kanjidic_glyph(scalar, payload);
                CREATE TABLE explainer_glyph(block_id, scalar, byte_offset, byte_length);
                CREATE TABLE explainer_block(id, payload);
            """)
            for literal, grade in (("社", 2), ("年", 1), ("朋", 9)):
                glyph = {"literal": literal, "misc": {"grade": grade}}
                db.execute("INSERT INTO kanjidic_glyph VALUES (?, ?)", (ord(literal), compress(encode(glyph))))
            raw = encode({"character": "社", "reviewedHistory": {"text": "An origin note."},
                          "wholeCharacterLessons": [{"kind": "history", "text": "First"},
                                                   {"kind": "history", "text": "Second"}]})
            db.execute("INSERT INTO explainer_block VALUES (?, ?)", (1, compress(raw)))
            db.execute("INSERT INTO explainer_glyph VALUES (?, ?, ?, ?)", (1, ord("社"), 0, len(raw)))
            report = learner_inventory(db)
        self.assertEqual(report["characterCount"], 2)
        self.assertEqual(report["charactersWithoutReportedFeatures"], 1)
        self.assertEqual(report["charactersWithFeature"]["historyLessons"], 1)
        self.assertEqual(report["charactersWithFeature"]["reviewedHistory"], 1)
        self.assertEqual(report["charactersWithFeature"]["wholeCharacterLesson"], 0)

    def test_origin_coverage_matches_approved_text_on_the_same_english_card(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE kanjidic_glyph(scalar INTEGER PRIMARY KEY, payload);
                CREATE TABLE explainer_glyph(block_id, scalar, byte_offset, byte_length);
                CREATE TABLE explainer_block(id, payload);
                CREATE TABLE approved_reading_example(character_literal);
                CREATE TABLE approved_claim(subject_literal, id, text, kind, subject_type, target_language, locale);
                INSERT INTO approved_claim VALUES
                    ('上','above','A mark above a line.','historical-origin','character','ja','en'),
                    ('下','below','An older sentence.','historical-origin','character','ja','en'),
                    ('一','one','One stroke.','historical-origin','character','ja','en'),
                    ('上','false-locale','A mark above a line.','historical-origin','character','ja','fr'),
                    ('下','fiction','A new sentence.','mnemonic','character','ja','en');
            """)
            for i, (literal, card) in enumerate((
                ("上", {"wholeCharacterLessons": [{"kind": "formation", "text": "A mark above a line."}],
                       "takeaway": {"kind": "formation", "text": "A mark above a line."}}),
                ("下", {"reviewedHistory": {"claimID": "below", "text": "A new sentence."},
                       "takeaway": {"kind": "picture", "text": "A mark above a line."}}),
                ("一", {"reviewedHistory": {"claimID": "one", "text": "One stroke."}}),
            )):
                glyph = {"literal": literal, "misc": {"grade": 1}}
                db.execute("INSERT INTO kanjidic_glyph VALUES (?, ?)",
                           (ord(literal), zlib.compress(json.dumps(glyph).encode(), wbits=-15)))
                payload = json.dumps({"character": literal, **card}).encode()
                db.execute("INSERT INTO explainer_block VALUES (?, ?)", (i, zlib.compress(payload, wbits=-15)))
                db.execute("INSERT INTO explainer_glyph VALUES (?, ?, 0, ?)", (i, ord(literal), len(payload)))
            report = learner_inventory(db, all_entries=True)
            shown = {item["character"]: item["explainer"]["displayedOriginClaims"] for item in report["characters"]}
            self.assertEqual(shown, {"上": ["above"], "下": [], "一": ["one"]})
            self.assertEqual(report["cohorts"]["all"]["displayedOriginClaims"], 2)

    def test_all_dictionary_counts_official_examples_and_codh_by_distinct_scalar(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE kanjidic_glyph(scalar INTEGER PRIMARY KEY, payload);
                CREATE TABLE explainer_glyph(block_id, scalar, byte_offset, byte_length);
                CREATE TABLE approved_reading_example(character_literal);
                CREATE TABLE official_joyo_main_table_reading(character_literal, example_text);
                CREATE TABLE historical_reference_occurrence(scalar, work_id);
                CREATE VIEW historical_form_reference AS SELECT * FROM historical_reference_occurrence;
                INSERT INTO official_joyo_main_table_reading VALUES ('行','行脚'),('行','行為'),('朕',NULL),('川','小川');
                INSERT INTO historical_reference_occurrence VALUES
                    (unicode('行'),'TE00039'),(unicode('朋'),'TE00039'),(unicode('朋'),'TE00039'),
                    (unicode('川'),'TE00039'),(unicode('朕'),'another-book');
            """)
            for literal, grade, rank in (("行", 2, 100), ("朕", 8, None), ("朋", 9, 500), ("鍋", 8, 501)):
                glyph = {"literal": literal, "misc": {"grade": grade, "frequency": rank}}
                payload = zlib.compress(json.dumps(glyph).encode(), wbits=-15)
                db.execute("INSERT INTO kanjidic_glyph VALUES (?, ?)", (ord(literal), payload))
            report = learner_inventory(db, all_entries=True)
            self.assertEqual(report["cohorts"]["all"]["officialJoyoMainTableExample"], 1)
            self.assertEqual(report["cohorts"]["all"]["codhSealScriptReference"], 2)
            self.assertEqual(report["cohorts"]["joyo"]["codhSealScriptReference"], 1)
            self.assertEqual(report["cohorts"]["outside-joyo"]["codhSealScriptReference"], 1)
            self.assertEqual(report["cohorts"]["frequency-top-100"]["characters"], 1)
            self.assertEqual(report["cohorts"]["frequency-top-500"]["characters"], 2)
            self.assertEqual(report["cohorts"]["frequency-top-500"]["codhSealScriptReference"], 2)
            self.assertEqual(report["cohorts"]["all"]["characters"], 4)
            self.assertTrue(all(entry["explainer"] is None for entry in report["characters"]))
            db.executescript("DROP TABLE official_joyo_main_table_reading; DROP VIEW historical_form_reference;")
            legacy = learner_inventory(db, all_entries=True)
            self.assertEqual(legacy["cohorts"]["all"]["officialJoyoMainTableExample"], 0)
            self.assertEqual(legacy["cohorts"]["all"]["codhSealScriptReference"], 0)
