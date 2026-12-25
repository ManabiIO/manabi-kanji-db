import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from kanjidb import learner_vocabulary as vocabulary
from scripts.build_mnemonic_examples import (ADDITIONS, CONTEXT_ADDITIONS, CONTEXT_MATCHES, DONOR_MATCHES,
                                             MATCHES, READING_ADDITIONS, READING_MATCHES, RETAINED,
                                             original_examples, serialize)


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

    def test_donor_replacement_requires_the_exact_original_and_counts_it_once(self):
        row = self.rows["池"] | {"inherited": True}
        raw = json.dumps(dict(sources={}, characters={"池": row})).encode()
        original = {"池": {"word": "電池", "reading": "でんち"}}
        digest = hashlib.sha256(json.dumps(original, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        with patch.object(vocabulary, "CONTEXT_SHA256", hashlib.sha256(raw).hexdigest()):
            selected = vocabulary.match_examples(self.db, {}, raw, context=True)
            with self.assertRaisesRegex(ValueError, "inherited example slot"):
                vocabulary.match_examples(self.db, self.prior, raw, context=True)
            self.db.execute("UPDATE story SET text_revision='changed' WHERE claim_id='pond'")
            with self.assertRaisesRegex(ValueError, "mnemonic"):
                vocabulary.match_examples(self.db, {}, raw, context=True)
        record = {"character": "池", "components": [], "example": original["池"]}
        with patch.object(vocabulary, "INHERITED_SHA256", digest):
            for invalid in (None, {"word": "電池", "reading": "いけ"}):
                with self.assertRaisesRegex(ValueError, "wrong inherited"):
                    vocabulary.project({"池": record | {"example": invalid}}, selected)
            with self.assertRaisesRegex(ValueError, "pinned donor"):
                vocabulary.counts({}, {})
            with self.assertRaisesRegex(ValueError, "pinned donor"):
                vocabulary.counts({}, {"池": selected["池"] | {"inheritedExample": {}}})
            with self.assertRaisesRegex(ValueError, "sound evidence"):
                vocabulary.project({"池": record | {"takeaway": {"kind": "reading"}}}, selected)
            counts = vocabulary.project({"池": record}, selected)
            self.assertEqual(counts, {"cardVocabularyExamples": 1, "joyoCardVocabularyAdditions": 0})
            self.assertEqual(record["example"], {"word": "池", "reading": "いけ"})

    def test_context_requires_prior_matches_and_exact_bytes(self):
        self.db.execute("CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB)")
        self.db.executemany("INSERT INTO asset VALUES (?,?)", [
            (vocabulary.ASSET, b"base"), (vocabulary.CONTEXT_ASSET, b"{}")])
        counts = dict.fromkeys(vocabulary.COUNT_FIELDS, 1)
        with patch.object(vocabulary, "combined", return_value=self.prior):
            with self.assertRaisesRegex(ValueError, "requires earlier matches"):
                vocabulary.verification_inputs(self.db, counts)
            raw = json.dumps(dict(sources={}, characters=self.rows)).encode()
            self.db.execute("INSERT INTO asset VALUES (?,?)", (vocabulary.MATCH_ASSET, raw))
            with patch.object(vocabulary, "MATCH_SHA256", hashlib.sha256(raw).hexdigest()):
                with self.assertRaisesRegex(ValueError, "digest mismatch"):
                    vocabulary.verification_inputs(self.db, counts)

    def test_checked_in_context_has_the_exact_approved_scene_and_original_slot(self):
        from kanjidb.yamlio import load
        base = ROOT / "data/learner"
        raw = (base / vocabulary.CONTEXT_ASSET).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), vocabulary.CONTEXT_SHA256)
        self.assertLessEqual(len(raw), 131072)
        self.assertEqual(raw, (serialize(json.loads(raw)) + "\n").encode())
        rows = json.loads(raw)["characters"]
        selections = DONOR_MATCHES | CONTEXT_MATCHES | CONTEXT_ADDITIONS
        self.assertEqual(rows.keys(), selections.keys())
        self.assertEqual(len(rows), len(DONOR_MATCHES) + len(CONTEXT_MATCHES) + len(CONTEXT_ADDITIONS))
        self.assertFalse(rows.keys() & (MATCHES.keys() | ADDITIONS.keys()))
        donor = original_examples(ROOT)
        ranked = {c: item for name in vocabulary.ALL_ASSETS
                  for c, item in json.loads((base / name).read_bytes())["characters"].items()}
        for c, row in rows.items():
            with self.subTest(character=c):
                story = load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")["story"]
                self.assertEqual((row["reference"], row["selector"], row["textRevision"]),
                                 (story["targetReference"], story["targetSelector"], story["textRevision"]))
                self.assertEqual(bool(row.get("inherited")), c in DONOR_MATCHES)
                self.assertEqual(c in donor, c in DONOR_MATCHES)
                self.assertEqual(c in ranked, c in CONTEXT_MATCHES)
                item = row["example"]
                if c in CONTEXT_ADDITIONS:
                    self.assertIsNone(row["previous"])
                    self.assertIn("compoundReadings", item)
                else:
                    prior = donor.get(c) or ranked[c]
                    self.assertEqual(row["previous"], [prior["word"], prior["reading"]])
                    self.assertNotEqual(row["previous"], [item["word"], item["reading"]])
                self.assertEqual((item["word"], item["reading"], str(item["entryID"]), item["sense"]),
                                 selections[c])
                self.assertTrue(0 < item["globalRank"] <= 50000)
                self.assertTrue(item["reading"].startswith(item["targetReading"], item["readingOffset"]))

    def test_donor_sound_lesson_requires_default_reading_in_the_correct_span(self):
        from scripts.audit_mnemonic_corpus import check_sound_example
        rows = json.loads((ROOT / "data/learner" / vocabulary.CONTEXT_ASSET).read_bytes())["characters"]
        item = rows["聞"]["example"]
        self.assertEqual(rows["聞"]["previous"], ["新聞", "しんぶん"])
        self.assertEqual((item["word"], item["reading"], item["targetReading"], item["readingOffset"]),
                         ("前代未聞", "ぜんだいみもん", "もん", 5))
        pair = {"word": item["word"], "reading": item["reading"]}
        rel = {"defaultReading": "モン", "usefulExamples": [pair | {"kanjiReading": "もん"}]}
        card = {"character": "聞", "components": [{"roles": ["Sound"], "readingRelationship": rel}]}
        self.assertEqual(vocabulary.example(card, item), pair)
        for change in ({"defaultReading": "ブン"}, {"usefulExamples": []}):
            with patch.dict(rel, change), self.assertRaisesRegex(ValueError, "sound evidence"):
                vocabulary.example(card, item)
        check_sound_example("聞", {"モン"}, {"furigana": [{"ruby": "未", "rt": "み"},
                                                    {"ruby": "聞", "rt": "もん"}]})
        for spans in ([{"ruby": "新", "rt": "しん"}, {"ruby": "聞", "rt": "ぶん"}],
                      [{"ruby": "門", "rt": "もん"}, {"ruby": "聞", "rt": "ぶん"}],
                      [{"ruby": "未聞", "rt": "みもん"}]):
            with self.assertRaisesRegex(ValueError, "example for 聞"):
                check_sound_example("聞", {"モン"}, {"furigana": spans})

    def test_context_preserves_reading_and_specific_word_sense(self):
        rows = json.loads((ROOT / "data/learner" / vocabulary.CONTEXT_ASSET).read_bytes())["characters"]
        for c, word, reading, sense in (
            ("空", "空", "から", 1), ("月", "月", "つき", 2), ("目", "目", "め", 1),
            ("休", "休む", "やすむ", 2), ("先", "先", "さき", 3), ("毛", "毛", "け", 2),
            ("載", "載せる", "のせる", 9), ("験", "試験", "しけん", 2), ("分", "分ける", "わける", 1),
            ("篤", "危篤", "きとく", 1), ("那", "刹那", "せつな", 1),
            ("社", "会社", "かいしゃ", 1), ("旦", "元旦", "がんたん", 2),
            ("寧", "安寧", "あんねい", 1), ("拠", "拠点", "きょてん", 1),
        ):
            item = rows[c]["example"]
            self.assertEqual((item["word"], item["reading"], item["sense"]), (word, reading, sense))
        self.assertEqual(rows["那"]["example"]["targetReading"], "な")
        self.assertEqual(rows["那"]["example"]["readingOffset"], 2)

    def test_reading_evidence_completes_the_donor_and_preserves_the_approved_scenes(self):
        from kanjidb.yamlio import load
        base = ROOT / "data/learner"
        raw = (base / vocabulary.READING_ASSET).read_bytes()
        self.assertLessEqual(len(raw), 131072)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), vocabulary.READING_SHA256)
        data = json.loads(raw)
        self.assertEqual((serialize(data) + "\n").encode(), raw)
        rows = data["characters"]
        selections = READING_ADDITIONS | READING_MATCHES | RETAINED
        self.assertEqual(rows.keys(), selections.keys())
        self.assertEqual(len(rows), len(READING_ADDITIONS) + len(READING_MATCHES) + len(RETAINED))
        donor = original_examples(ROOT)
        earlier = {c for name in (vocabulary.MATCH_ASSET, vocabulary.CONTEXT_ASSET)
                   for c in json.loads((base / name).read_bytes())["characters"]}
        self.assertFalse(earlier & rows.keys())
        self.assertEqual(donor.keys() - earlier, {c for c, row in rows.items() if row.get("inherited")})
        ranked = {c: item for name in vocabulary.ALL_ASSETS
                  for c, item in json.loads((base / name).read_bytes())["characters"].items()}
        for c, row in rows.items():
            with self.subTest(character=c):
                story = load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")["story"]
                self.assertEqual((row["reference"], row["selector"], row["textRevision"]),
                                 (story["targetReference"], story["targetSelector"], story["textRevision"]))
                old = donor.get(c) or ranked.get(c)
                self.assertEqual(c in READING_ADDITIONS, old is None)
                self.assertEqual(row["previous"], [old["word"], old["reading"]] if old else None)
                item = row["example"]
                pair = item["word"], item["reading"]
                self.assertEqual((*pair, str(item["entryID"]), item["sense"]), selections[c])
                self.assertEqual(c in RETAINED, bool(item.get("retained")))
                self.assertEqual(c in RETAINED, row["previous"] == list(pair))
                self.assertTrue(0 < item["globalRank"] <= 50000)
                self.assertTrue(item["reading"].startswith(item["targetReading"], item["readingOffset"]))
                if c in READING_ADDITIONS:
                    self.assertEqual(item["word"], c)
                if c not in RETAINED:
                    self.assertEqual("".join(item["wordReadings"]), item["reading"])
                    self.assertEqual(item["wordReadings"][item["word"].index(c)], item["targetReading"])

    def test_readings_require_the_prior_context_and_the_exact_asset(self):
        self.db.execute("CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB)")
        self.db.executemany("INSERT INTO asset VALUES (?,?)", [
            (vocabulary.ASSET, b"base"), (vocabulary.READING_ASSET, b"{}")])
        counts = dict.fromkeys(vocabulary.COUNT_FIELDS, 1)
        with patch.object(vocabulary, "combined", return_value=self.prior):
            with self.assertRaisesRegex(ValueError, "require context"):
                vocabulary.verification_inputs(self.db, counts)
        raw = (ROOT / "data/learner" / vocabulary.READING_ASSET).read_bytes()
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            vocabulary.match_examples(self.db, self.prior, raw + b" ", readings=True)

    def test_reading_spans_need_both_official_readings_and_the_correct_offset(self):
        item = dict(word="比率", reading="ひりつ", wordReadings=["ひ", "りつ"],
                    targetReading="りつ", readingOffset=1)
        vocabulary.check_reading_spans(self.db, "率", item)
        for change in (dict(readingOffset=0), dict(targetReading="り"), dict(wordReadings=["ひり", "つ"])):
            with self.assertRaises(ValueError):
                vocabulary.check_reading_spans(self.db, "率", item | change)
        self.db.execute("UPDATE official_joyo_main_table_reading SET is_indented=1 WHERE character_literal='比'")
        with self.assertRaisesRegex(ValueError, "reading for 比"):
            vocabulary.check_reading_spans(self.db, "率", item)
        self.db.execute("UPDATE official_joyo_main_table_reading SET is_indented=0")
        self.db.execute("DELETE FROM kanjidic_reading WHERE scalar=unicode('率')")
        for change in ({}, {"retained": True}):
            with self.assertRaisesRegex(ValueError, "dictionary reading"):
                vocabulary.check_reading_spans(self.db, "率", item | change)

    def test_word_sense_follows_the_object_in_the_story(self):
        rows = json.loads((ROOT / "data/learner" / vocabulary.READING_ASSET).read_bytes())["characters"]
        for c, word, reading, entry, sense in (
            ("天", "天", "てん", 1438210, 1), ("鉄", "鉄", "てつ", 1437780, 1),
            ("象", "象", "ぞう", 1351830, 1), ("度", "度", "ど", 1445160, 1),
            ("表", "表", "ひょう", 1489350, 1), ("礼", "礼", "れい", 1557450, 3),
            ("肉", "肉", "にく", 1463520, 2), ("蜜", "蜜", "みつ", 1647880, 2),
            ("炉", "炉", "ろ", 2410890, 2), ("羽", "羽", "はね", 1171680, 1),
            ("会", "会議", "かいぎ", 1198360, 1), ("巾", "布巾", "ふきん", 1496850, 1),
            ("杯", "杯", "はい", 2019640, 2),
        ):
            item = rows[c]["example"]
            self.assertEqual((item["word"], item["reading"], item["entryID"], item["sense"]),
                             (word, reading, entry, sense))

    def test_retained_words_and_sound_lessons_stay_protected(self):
        rows = json.loads((ROOT / "data/learner" / vocabulary.READING_ASSET).read_bytes())["characters"]

        def selection(c):
            row = rows[c]
            word, reading = row["previous"]
            return row["example"] | {"inheritedExample": {"word": word, "reading": reading}}

        rel = {"defaultReading": "コウ"}
        card = dict(character="校", components=[{"roles": ["Sound"], "readingRelationship": rel}])
        school = selection("校")
        self.assertEqual((school["targetReading"], school["readingOffset"]), ("こう", 2))
        self.assertEqual(vocabulary.example(card, school), {"word": "学校", "reading": "がっこう"})
        with self.assertRaisesRegex(ValueError, "retained"):
            vocabulary.example(card, school | {"word": "将校"})
        rel["defaultReading"] = "キョウ"
        with self.assertRaisesRegex(ValueError, "sound evidence"):
            vocabulary.example(card, school)
        card.update(character="情", takeaway={"kind": "meaning"})
        rel.update(defaultReading=None, readings=["セイ"], usefulReadings=[])
        self.assertEqual(vocabulary.example(card, selection("情"))["word"], "同情")
        rel["usefulReadings"] = ["セイ"]
        with self.assertRaisesRegex(ValueError, "sound evidence"):
            vocabulary.example(card, selection("情"))
        card.update(character="銅")
        rel.update(defaultReading="ドウ", usefulReadings=["ドウ"])
        with self.assertRaisesRegex(ValueError, "sound evidence"):
            vocabulary.example(card, selection("銅"))
        rel["usefulExamples"] = [dict(word="銅貨", reading="どうか", kanjiReading="どう")]
        self.assertEqual(vocabulary.example(card, selection("銅"))["word"], "銅貨")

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
