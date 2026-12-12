import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from kanjidb import learner_vocabulary as vocabulary
from scripts.build_mnemonic_examples import MATCHES


ROOT = Path(__file__).resolve().parents[1]


class MnemonicExamplesTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE story(claim_id, target_reference_id, target_selector, fictional);
            CREATE TABLE approved_claim(id, subject_literal, kind, subject_type, locale,
                                        target_language, status, review_state);
            INSERT INTO story VALUES ('pond','dictionary','pond',1), ('ratio','dictionary','ratio',1),
                                     ('copy','dictionary','copy',1);
            INSERT INTO approved_claim VALUES
              ('pond','池','mnemonic','character','en','ja','approved','approved'),
              ('ratio','率','mnemonic','character','en','ja','approved','approved'),
              ('copy','写','mnemonic','character','en','ja','approved','approved');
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
            self.rows[c].update(reference="dictionary", selector=target)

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
                       "UPDATE approved_claim SET review_state='pending'",
                       "UPDATE approved_claim SET locale='ja'",
                       "INSERT INTO story SELECT * FROM story"):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "mnemonic"):
                with self.db:
                    self.db.execute(change)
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
        self.assertEqual(set(rows), set(MATCHES))
        prior = {c: item for name in vocabulary.ALL_ASSETS
                 for c, item in json.loads((ROOT / "data/learner" / name).read_bytes())["characters"].items()}
        for c, row in rows.items():
            story = load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")["story"]
            self.assertEqual((row["reference"], row["selector"]),
                             (story["targetReference"], story["targetSelector"]))
            self.assertEqual(row["previous"], [prior[c]["word"], prior[c]["reading"]])
            item = row["example"]
            self.assertEqual((item["word"], item["reading"], str(item["entryID"]), item["sense"]), MATCHES[c])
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
                                 ("干", "干す", "ほす"), ("料", "料金", "りょうきん")):
            with self.subTest(character=c):
                item = rows[c]["example"]
                self.assertEqual((item["word"], item["reading"]), (word, reading))
                start = item["readingOffset"]
                self.assertTrue(reading.startswith(item["targetReading"], start))
