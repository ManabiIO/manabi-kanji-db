import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch
import zlib
from zipfile import ZipFile

from kanjidb import learner, learner_explainer, learner_kanjidic, learner_vocabulary as vocabulary
from scripts.build_card_vocabulary import reading_offset


class CardVocabularyTests(unittest.TestCase):
    def test_checked_in_selection_preserves_all_original_examples(self):
        root = Path(__file__).resolve().parents[1]
        data = (root / "data/learner" / vocabulary.ASSET).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), vocabulary.SHA256)
        selected = json.loads(data)["characters"]
        with ZipFile(learner.source_path(root, "kanji-explanations.zip")) as archive:
            donor = learner_explainer.donor_records(archive)
        inherited = {c: r["example"] for c, r in donor.items() if r.get("example")}
        self.assertFalse(inherited.keys() & selected.keys())
        self.assertEqual(vocabulary.counts(inherited, selected),
                         {"cardVocabularyExamples": 347, "joyoCardVocabularyAdditions": 229})
        for c, item in selected.items():
            self.assertEqual(item["word"].count(c), 1)
            self.assertTrue(0 < item["globalRank"] <= 50_000)
            start = item["readingOffset"]
            self.assertGreaterEqual(start, 0)
            self.assertEqual(item["reading"][start:start + len(item["targetReading"])], item["targetReading"])
        self.assertEqual(selected["緯"]["readingOffset"], 2)
        self.assertEqual(selected["忌"]["readingOffset"], 2)
        self.assertEqual(selected["想"]["word"], selected["像"]["word"])
        self.assertEqual((selected["想"]["targetReading"], selected["像"]["targetReading"]), ("そう", "ぞう"))
        self.assertEqual(selected["働"]["reading"], "ろうどう")
        self.assertEqual(selected["曖"]["word"], "曖昧")

    def test_alignment_needs_both_full_reconstructions_and_a_single_target_span(self):
        row = {"text": "想像", "reading": "そうぞう",
               "furigana": [{"ruby": "想", "rt": "そう"}, {"ruby": "像", "rt": "ぞう"}]}
        self.assertEqual(reading_offset(row, "像", "ぞう"), 2)
        self.assertEqual(reading_offset(row, "想", "そう"), 0)
        for wrong in ({"text": "肖像"}, {"reading": "しょうぞう"},
                      {"furigana": [{"ruby": "想像", "rt": "そうぞう"}]}):
            self.assertIsNone(reading_offset(row | wrong, "像", "ぞう"))
        self.assertIsNone(reading_offset(row, "想", "ぞう"))
        repeated = {"text": "経緯", "reading": "けいい",
                    "furigana": [{"ruby": "経", "rt": "けい"}, {"ruby": "緯", "rt": "い"}]}
        self.assertEqual(reading_offset(repeated, "緯", "い"), 2)


class VocabularyProjectionTests(unittest.TestCase):
    def setUp(self):
        conn = self.conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executescript(learner_kanjidic.SCHEMA + learner_explainer.SCHEMA + """
            CREATE TABLE official_joyo_main_table_reading(character_literal, character_reading,
                reading_kind, example_text);
            INSERT INTO official_joyo_main_table_reading VALUES ('想','ソウ','on','想像，感想');
            CREATE TABLE source(id,sha256);
            CREATE TABLE reference(id,source_id,snapshot_hash);
            INSERT INTO source VALUES ('archive','abc');
            INSERT INTO reference VALUES ('ref','archive','abc');
        """)
        self.item = {"word": "想像", "reading": "そうぞう", "targetReading": "そう"}
        self.evidence = json.dumps({"sources": {"ref": "abc"}, "characters": {"想": self.item}}).encode()
        for key, data in [("SHA256", self.evidence), ("INHERITED_SHA256", b"{}")]:
            p = patch.object(vocabulary, key, hashlib.sha256(data).hexdigest())
            p.start()
            self.addCleanup(p.stop)
        conn.execute("INSERT INTO asset VALUES (?,?)", (vocabulary.ASSET, self.evidence))
        manifest = {"formatVersion": learner.SCHEMA_VERSION, "dictionaryCharacters": 1, "glyphs": 1,
                    "cardVocabularyExamples": 1, "joyoCardVocabularyAdditions": 1}
        conn.execute("INSERT INTO asset VALUES ('manifest.json',?)", (json.dumps(manifest),))
        raw = json.dumps({"literal": "想", "readingMeaning": {"groups": [
            {"readings": [{"type": "ja_on", "value": "ソウ"}]}]}}).encode()
        conn.execute("INSERT INTO kanjidic_glyph VALUES (?,?,?)", (ord("想"), len(raw), zlib.compress(raw, wbits=-15)))
        conn.execute("INSERT INTO kanjidic_reading VALUES ('ソウ','ja_on',?)", (ord("想"),))
        conn.execute("INSERT INTO component_membership VALUES (?,?,?,?,?)", (ord("想"), "g1", "相", "相", "Sound"))
        self.rel = {"defaultReading": "ソウ", "usefulExamples": [
            {"word": "想像", "reading": "そうぞう", "kanjiReading": "そう"}]}
        self.record = {"character": "想", "components": [
            {"id": "g1", "shape": "相", "roles": ["Sound"], "readingRelationship": self.rel}]}

    def test_round_trip_and_reject_wrong_display(self):
        items = vocabulary.selections(self.conn, self.evidence)
        vocabulary.project({"想": self.record}, items)
        self.assertEqual(self.record["example"], {"word": "想像", "reading": "そうぞう"})
        learner_explainer.write_block(self.conn, 0, [(ord("想"), self.record)])
        self.assertEqual(learner.verify_lookup_payloads(self.conn)["cardVocabularyExamples"], 1)
        self.conn.execute("UPDATE asset SET data=json_set(data,'$.cardVocabularyExamples',2) WHERE name='manifest.json'")
        with self.assertRaisesRegex(ValueError, "vocabulary counts"):
            learner.verify_lookup_payloads(self.conn)
        self.conn.execute("DELETE FROM explainer_glyph")
        self.conn.execute("DELETE FROM explainer_block")
        self.record["example"]["reading"] = "しょうぞう"
        learner_explainer.write_block(self.conn, 0, [(ord("想"), self.record)])
        with self.assertRaisesRegex(ValueError, "incorrect card vocabulary"):
            learner.verify_lookup_payloads(self.conn)

    def test_wrong_source_group_substring_and_reading_kind_are_rejected(self):
        for mutation in ("UPDATE reference SET snapshot_hash='wrong'",
                         "UPDATE official_joyo_main_table_reading SET example_text='想像力，感想'",
                         "UPDATE official_joyo_main_table_reading SET reading_kind='kun'",
                         "UPDATE kanjidic_reading SET kind='ja_kun'"):
            with self.subTest(mutation=mutation):
                self.conn.execute("SAVEPOINT change")
                self.conn.execute(mutation)
                with self.assertRaisesRegex(ValueError, "card vocabulary"):
                    vocabulary.selections(self.conn, self.evidence)
                self.conn.execute("ROLLBACK TO change")
                self.conn.execute("RELEASE change")

    def test_reject_partial_pairs_and_other_target_readings(self):
        for key in ("word", "reading", "kanjiReading"):
            with self.subTest(key=key), patch.dict(self.rel["usefulExamples"][0], {key: "別"}):
                with self.assertRaisesRegex(ValueError, "sound evidence"):
                    vocabulary.example(self.record, self.item)
        self.rel["defaultReading"] = "ゾウ"
        with self.assertRaisesRegex(ValueError, "sound evidence"):
            vocabulary.example(self.record, self.item)

    def test_reject_orphaned_counts_and_unpinned_data(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            vocabulary.selections(self.conn, self.evidence + b" ")
        with self.assertRaisesRegex(ValueError, "missing card vocabulary counts"):
            vocabulary.verification_inputs(self.conn, {})
        learner_explainer.write_block(self.conn, 0, [(ord("想"), self.record)])
        self.conn.execute("DELETE FROM asset WHERE name=?", (vocabulary.ASSET,))
        with self.assertRaisesRegex(ValueError, "missing card vocabulary evidence"):
            learner.verify_lookup_payloads(self.conn)
