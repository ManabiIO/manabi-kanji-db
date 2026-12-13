import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from kanjidb import learner_vocabulary as vocabulary
from scripts.build_mnemonic_examples import ADDITIONS, MATCHES, serialize


ROOT = Path(__file__).resolve().parents[1]


class MnemonicExamplesTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE story(claim_id, target_reference_id, target_selector, fictional, text_revision);
            CREATE TABLE approved_claim(id, subject_literal, kind, subject_type, locale,
                                        target_language, status, review_state, text_revision);
            INSERT INTO story VALUES ('pond','dictionary','pond',1,'revision'), ('ratio','dictionary','ratio',1,'revision'),
                                     ('copy','dictionary','copy',1,'revision');
            INSERT INTO approved_claim VALUES
              ('pond','池','mnemonic','character','en','ja','approved','approved','revision'),
              ('ratio','率','mnemonic','character','en','ja','approved','approved','revision'),
              ('copy','写','mnemonic','character','en','ja','approved','approved','revision');
            CREATE TABLE official_joyo_main_table_reading(character_literal,character_reading,
                reading_kind,is_indented,example_text);
            INSERT INTO official_joyo_main_table_reading VALUES
              ('池','いけ','kun',0,'池，古池'), ('率','リツ','on',0,'比率，能率'),
              ('比','ヒ','on',0,'比較'), ('写','うつす','kun',0,'写す，写し');
            CREATE TABLE kanjidic_reading(scalar, kind, reading);
            INSERT INTO kanjidic_reading VALUES
              (unicode('池'),'ja_kun','いけ'), (unicode('率'),'ja_on','リツ'),
              (unicode('比'),'ja_on','ヒ'), (unicode('写'),'ja_kun','うつ.す');
        """)
        self.raw = (ROOT / "data/learner" / vocabulary.MATCH_ASSET).read_bytes()
        self.rows = {c: v for c, v in json.loads(self.raw)["characters"].items() if c in "池率写"}
        self.prior = {"池": dict(word="電池", reading="でんち", compoundReadings=["でん", "ち"]),
                      "率": dict(word="軽率", reading="けいそつ", compoundReadings=["けい", "そつ"]),
                      "写": dict(word="写る", reading="うつる", kunReading="うつ.る")}
        for c, target in zip("池率写", ["pond", "ratio", "copy"]):
            self.rows[c].update(reference="dictionary", selector=target, textRevision="revision")

    def checked(self):
        raw = json.dumps(dict(sources={}, characters=self.rows)).encode()
        with patch.object(vocabulary, "MATCH_SHA256", hashlib.sha256(raw).hexdigest()):
            return vocabulary.match_examples(self.db, self.prior, raw)

    def test_replace_only_the_expected_pair_and_retain_correct_ruby(self):
        result = self.checked()
        self.assertEqual(set(result), set(self.prior))
        self.assertEqual(self.prior["池"]["word"], "電池")
        self.assertEqual(result["池"]["reading"], "いけ")
        self.assertEqual(result["率"]["readingOffset"], 1)
        self.assertEqual(result["写"]["kunReading"], "うつ.す")
        with self.assertRaisesRegex(ValueError, "sound evidence"):
            vocabulary.example({"character": "池", "takeaway": {"kind": "reading"}}, result["池"])

    def test_refuse_drift_in_target_or_approval(self):
        for change in ("UPDATE story SET target_selector='battery' WHERE claim_id='pond'",
                       "UPDATE story SET target_reference_id='other'",
                       "UPDATE story SET text_revision='new'",
                       "UPDATE approved_claim SET text_revision='new'",
                       "UPDATE approved_claim SET review_state='pending'",
                       "UPDATE approved_claim SET locale='ja'",
                       "INSERT INTO story SELECT * FROM story"):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "mnemonic"):
                with self.db:
                    self.db.execute(change)
                    self.checked()

    def test_same_dictionary_sense_still_needs_the_selected_scene(self):
        self.db.execute("UPDATE story SET text_revision='rewritten'")
        self.db.execute("UPDATE approved_claim SET text_revision='rewritten'")
        with self.assertRaisesRegex(ValueError, "wording changed"):
            self.checked()

    def test_addition_requires_empty_slot_and_eligible_compound(self):
        with patch.dict(self.rows["率"], {"previous": None}):
            with self.assertRaisesRegex(ValueError, "vacant slot"):
                self.checked()
            self.prior.pop("率")
            result = self.checked()
            self.assertNotIn("率", self.prior)
            self.assertEqual(result["率"]["word"], "比率")
            self.assertEqual(result["率"]["readingOffset"], 1)
            with self.assertRaisesRegex(ValueError, "sound evidence"):
                vocabulary.example({"character": "率", "takeaway": {"kind": "reading"}}, result["率"])
        with patch.dict(self.rows["池"], {"previous": None}):
            self.prior.pop("池")
            with self.assertRaisesRegex(ValueError, "vacant slot"):
                self.checked()

    def test_recheck_every_kind_of_reading(self):
        for c, field, value in (("写", "kunReading", "う.つす"), ("池", "targetReading", "ち"),
                                ("率", "readingOffset", 0)):
            with self.subTest(c=c), patch.dict(self.rows[c]["example"], {field: value}):
                with self.assertRaises(ValueError):
                    self.checked()
        self.db.execute("DELETE FROM kanjidic_reading WHERE scalar=unicode('比')")
        with self.assertRaisesRegex(ValueError, "unattested compound"):
            self.checked()

    def test_reject_missing_changed_or_sound_based_prior(self):
        for prior in (None, {"word": "電池", "reading": "でんち"},
                      self.prior["池"] | {"reading": "いけ"}):
            with self.subTest(prior=prior), patch.dict(self.prior, {"池": prior}):
                with self.assertRaisesRegex(ValueError, "wrong prior"):
                    self.checked()
        with self.assertRaisesRegex(ValueError, "digest"):
            vocabulary.match_examples(self.db, self.prior, self.raw + b" ")

    def test_match_asset_needs_baseline_and_must_be_pinned(self):
        self.db.execute("CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB)")
        self.db.execute("INSERT INTO asset VALUES (?,?)", (vocabulary.MATCH_ASSET, self.raw))
        with self.assertRaisesRegex(ValueError, "missing card vocabulary evidence"):
            vocabulary.verification_inputs(self.db, {})
        self.db.execute("INSERT INTO asset VALUES (?,?)", (vocabulary.ASSET, b"base"))
        counts = dict.fromkeys(vocabulary.COUNT_FIELDS, 1)
        with patch.object(vocabulary, "combined", return_value=self.prior):
            for damaged in (b"", b"{}", b"x" * 131073):
                with self.subTest(size=len(damaged)), self.assertRaisesRegex(ValueError, "digest mismatch"):
                    self.db.execute("UPDATE asset SET data=? WHERE name=?", (damaged, vocabulary.MATCH_ASSET))
                    vocabulary.verification_inputs(self.db, counts)
            self.db.execute("DELETE FROM asset WHERE name=?", (vocabulary.MATCH_ASSET,))
            self.assertEqual(vocabulary.verification_inputs(self.db, counts), self.prior)

    def test_checked_in_matches_bind_exact_stories_and_old_examples(self):
        from kanjidb.yamlio import load
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), vocabulary.MATCH_SHA256)
        rows = json.loads(self.raw)["characters"]
        self.assertFalse(MATCHES.keys() & ADDITIONS.keys())
        selections = MATCHES | ADDITIONS
        self.assertEqual(set(rows), set(selections))
        self.assertLessEqual(len(self.raw), 131072)
        prior = {c: item for name in vocabulary.ALL_ASSETS
                 for c, item in json.loads((ROOT / "data/learner" / name).read_bytes())["characters"].items()}
        for c, row in rows.items():
            story = load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")["story"]
            self.assertEqual((row["reference"], row["selector"]),
                             (story["targetReference"], story["targetSelector"]))
            self.assertEqual(row["textRevision"], story["textRevision"])
            item = row["example"]
            if c in ADDITIONS:
                self.assertNotIn(c, prior)
                self.assertIsNone(row["previous"])
                self.assertIn("compoundReadings", item)
            else:
                self.assertEqual(row["previous"], [prior[c]["word"], prior[c]["reading"]])
            self.assertEqual((item["word"], item["reading"], str(item["entryID"]), item["sense"]), selections[c])
            self.assertTrue(0 < item["globalRank"] <= 50000)
        self.assertEqual(rows["交"]["example"]["sense"], 2)
        # The rope is made of hemp fiber, not the growing plant.
        self.assertEqual((rows["麻"]["example"]["entryID"], rows["麻"]["example"]["sense"]),
                         (1524290, 2))
        self.assertEqual(rows["匹"]["example"]["compoundReadings"], ["すう", "ひき"])
        self.assertEqual(rows["退"]["example"]["kunReading"], "しりぞ.く")
        self.assertEqual(rows["写"]["example"]["word"], "写す")
        self.assertEqual(rows["楽"]["example"]["word"], "音楽")

    def test_match_position_instead_of_movement_and_object_instead_of_idiom(self):
        rows = json.loads(self.raw)["characters"]
        for c, word, reading in (("上", "上", "うえ"), ("下", "下", "した"),
                                 ("亀", "亀", "かめ"), ("的", "的", "まと"),
                                 ("呪", "呪文", "じゅもん"), ("漠", "砂漠", "さばく"),
                                 ("干", "干す", "ほす"), ("料", "料金", "りょうきん"),
                                 ("酸", "酸味", "さんみ"), ("画", "画家", "がか"),
                                 ("患", "患う", "わずらう"), ("葬", "葬る", "ほうむる")):
            with self.subTest(character=c):
                item = rows[c]["example"]
                self.assertEqual((item["word"], item["reading"]), (word, reading))
                start = item["readingOffset"]
                self.assertTrue(reading.startswith(item["targetReading"], start))

    def test_context_selects_a_specific_sense_and_reading(self):
        evidence = json.loads(self.raw)
        self.assertEqual(self.raw, (serialize(evidence) + "\n").encode())
        # A soldier, a sports champion and a stage mask each need a later sense.
        for c, word, reading, entry, sense in (
            ("兵", "兵隊", "へいたい", 1506590, 2),
            ("覇", "覇者", "はしゃ", 1470960, 2),
            ("面", "面", "おもて", 1584680, 3),
            ("鳴", "鳴く", "なく", 1532870, 1),
            ("範", "模範", "もはん", 1533690, 1),
        ):
            with self.subTest(character=c):
                item = evidence["characters"][c]["example"]
                self.assertEqual((item["word"], item["reading"], item["entryID"], item["sense"]),
                                 (word, reading, entry, sense))

    def test_shared_compounds_keep_each_characters_reading(self):
        rows = json.loads(self.raw)["characters"]
        for word, first, second in (("凹凸", "おう", "とつ"), ("胃腸", "い", "ちょう")):
            with self.subTest(word=word):
                left, right = (rows[c]["example"] for c in word)
                for field in ("word", "reading", "entryID", "sense", "furiganaRow"):
                    self.assertEqual(left[field], right[field])
                self.assertEqual(left["word"], word)
                self.assertEqual(left["reading"], first + second)
                self.assertEqual((left["targetReading"], left["readingOffset"]), (first, 0))
                self.assertEqual((right["targetReading"], right["readingOffset"]), (second, len(first)))
