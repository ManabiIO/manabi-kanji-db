import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch
import zlib
from zipfile import ZipFile

from kanjidb import learner, learner_explainer, learner_kanjidic, learner_vocabulary as vocabulary
from scripts.build_card_vocabulary import kun_candidates, reading_offset, select_example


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


class KunVocabularyTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executescript("""
            CREATE TABLE official_joyo_main_table_reading(character_literal, character_reading,
                reading_kind, is_indented, example_text);
            INSERT INTO official_joyo_main_table_reading VALUES ('帰','かえる','kun',0,'帰る，日帰り');
            CREATE TABLE kanjidic_reading(scalar, kind, reading);
            INSERT INTO kanjidic_reading VALUES (unicode('帰'),'ja_kun','かえ.る');
        """)
        self.item = {"word": "帰る", "reading": "かえる", "targetReading": "かえ",
                     "kunReading": "かえ.る", "readingOffset": 0, "globalRank": 100}
        self.record = {"character": "帰", "components": []}

    def checked(self, **overrides):
        raw = json.dumps({"sources": {}, "characters": {"帰": self.item | overrides}}).encode()
        with patch.object(vocabulary, "KUN_SHA256", hashlib.sha256(raw).hexdigest()):
            return vocabulary.selections(self.conn, raw, kun=True)

    def test_full_reading_and_ruby_remain_separate(self):
        self.assertEqual(vocabulary.example(self.record, self.checked()["帰"]),
                         {"word": "帰る", "reading": "かえる"})
        for wrong in ({"word": "返る"}, {"targetReading": "かえる"}, {"readingOffset": 1},
                      {"reading": "かえ"}, {"kunReading": "か.える"}, {"word": "帰"}):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, "okurigana"):
                self.checked(**wrong)

    def test_official_word_and_exact_dictionary_boundary_are_required(self):
        for mutation in ("UPDATE official_joyo_main_table_reading SET example_text='帰る時，帰宅'",
                         "UPDATE official_joyo_main_table_reading SET is_indented=1",
                         "UPDATE official_joyo_main_table_reading SET reading_kind='on'",
                         "UPDATE kanjidic_reading SET reading='かえる'",
                         "UPDATE kanjidic_reading SET kind='ja_on'"):
            with self.subTest(mutation=mutation):
                self.conn.execute("SAVEPOINT change")
                self.conn.execute(mutation)
                with self.assertRaisesRegex(ValueError, "dictionary kun-reading"):
                    self.checked()
                self.conn.execute("ROLLBACK TO change")
                self.conn.execute("RELEASE change")

    def test_leave_sound_lessons_and_existing_slots_alone(self):
        for changes in ({"takeaway": {"kind": "reading"}},
                        {"components": [{"roles": ["Sound"], "readingRelationship": {"defaultReading": "キ"}}]}):
            with self.assertRaisesRegex(ValueError, "sound evidence"):
                vocabulary.example(self.record | changes, self.item)
        with patch.object(vocabulary, "counts", return_value={}):
            with self.assertRaisesRegex(ValueError, "vacant"):
                vocabulary.project({"帰": self.record | {"example": {"word": "帰宅", "reading": "きたく"}}},
                                   {"帰": self.item})

    def test_additional_kun_keeps_whole_and_dotted_readings_distinct(self):
        self.conn.executescript("""
            INSERT INTO official_joyo_main_table_reading VALUES ('縁','ふち','kun',0,'縁，縁取り');
            INSERT INTO kanjidic_reading VALUES (unicode('縁'),'ja_kun','ふち');
        """)
        edge = dict(word="縁", reading="ふち", targetReading="ふち", kunReading="ふち", readingOffset=0)

        def checked(single, verb):
            raw = json.dumps({"sources": {}, "characters": {"縁": single, "帰": verb}}).encode()
            with patch.object(vocabulary, "ADDITIONAL_KUN_SHA256", hashlib.sha256(raw).hexdigest()):
                return vocabulary.selections(self.conn, raw, additional_kun=True)

        self.assertEqual(checked(edge, self.item), {"縁": edge, "帰": self.item})
        for bad in ({"kunReading": "ふ.ち"}, {"targetReading": "ふ"}, {"readingOffset": 1}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "standalone"):
                checked(edge | bad, self.item)
        for bad in ({"kunReading": "かえる"}, {"targetReading": "かえる"}, {"word": "帰り"}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "okurigana"):
                checked(edge, self.item | bad)
        self.conn.execute("UPDATE official_joyo_main_table_reading SET is_indented=1 WHERE character_literal='縁'")
        with self.assertRaisesRegex(ValueError, "dictionary kun-reading"):
            checked(edge, self.item)

    def test_additional_kun_follows_prior_assets_and_rejects_overlap(self):
        with patch.object(vocabulary, "selections", return_value={}):
            with self.assertRaisesRegex(ValueError, "requires expanded evidence"):
                vocabulary.combined(self.conn, b"on", b"kun", b"single", b"two", None, b"extra")
        with patch.object(vocabulary, "selections", side_effect=[{}, {}, {}, {}, {"帰": {}}, {"帰": {}}]):
            with self.assertRaisesRegex(ValueError, "duplicate card vocabulary"):
                vocabulary.combined(self.conn, b"on", b"kun", b"single", b"two", b"more", b"extra")
        self.conn.execute("CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB)")
        self.conn.executemany("INSERT INTO asset VALUES (?,?)", [(vocabulary.ASSET, b"on"),
                                                                (vocabulary.ADDITIONAL_KUN_ASSET, b"")])
        with self.assertRaisesRegex(ValueError, "invalid additional_kun vocabulary evidence size"):
            vocabulary.verification_inputs(self.conn, {})

    def test_reviewed_additional_kun_words(self):
        base = Path(__file__).resolve().parents[1] / "data/learner"
        raw = (base / vocabulary.ADDITIONAL_KUN_ASSET).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), vocabulary.ADDITIONAL_KUN_SHA256)
        words = json.loads(raw)["characters"]
        self.assertEqual(len(words), 152)
        self.assertEqual(sum(i["word"] == c for c, i in words.items()), 85)
        for name in vocabulary.ASSETS:
            self.assertTrue(words.keys().isdisjoint(json.loads((base / name).read_bytes())["characters"]))
        self.assertTrue(words.keys().isdisjoint("童亡善且又"))
        for c, item in words.items():
            self.assertTrue(5000 < item["globalRank"] <= 50000)
            self.assertEqual(item["word"][0], c)
            suffix = item["word"][1:]
            self.assertEqual(item["kunReading"], item["targetReading"] + ("." + suffix if suffix else ""))
            self.assertEqual(item["reading"], item["targetReading"] + suffix)
            self.assertEqual(item["readingOffset"], 0)
        for c, word, reading, entry, sense in (
                ("謹", "謹む", "つつしむ", 1598000, 3), ("憂", "憂い", "うれい", 1540740, 2),
                ("搾", "搾る", "しぼる", 1594520, 2), ("辛", "辛い", "からい", 1365850, 1),
                ("兼", "兼ねる", "かねる", 1256520, 2), ("綿", "綿", "わた", 1533340, 2),
                ("疎", "疎む", "うとむ", 1396650, 1)):
            item = words[c]
            self.assertEqual((item["word"], item["reading"], item["entryID"], item["sense"]),
                             (word, reading, entry, sense))

    def test_rank_resolves_multiple_kun_choices_only(self):
        for ranks in ((40, 100), (100, 40)):
            result = {}
            for rank in ranks:
                select_example(result, "帰", self.item | {"globalRank": rank}, kun=True)
            self.assertEqual(result["帰"]["globalRank"], 40)
        for kun, rank in ((True, 100), (False, 20)):
            with self.assertRaisesRegex(ValueError, "multiple eligible"):
                select_example({"帰": self.item}, "帰", self.item | {"globalRank": rank}, kun=kun)

    def test_kun_generation_requires_a_whole_word_and_preserves_prior_choices(self):
        self.conn.executescript(learner_explainer.SCHEMA)
        learner_explainer.write_block(self.conn, 0, [(ord("帰"), self.record)])
        self.assertEqual(list(kun_candidates(self.conn, set())), [("帰", "帰る", "かえる", "かえ")])
        self.assertEqual(list(kun_candidates(self.conn, {"帰"})), [])
        self.conn.execute("UPDATE official_joyo_main_table_reading SET example_text='帰る時，日帰り'")
        self.assertEqual(list(kun_candidates(self.conn, set())), [])

    def test_reviewed_word_still_requires_an_eligible_form(self):
        result = {}
        select_example(result, "好", {"word": "好く", "reading": "すく", "globalRank": 1959}, kun=True)
        self.assertEqual(result, {})
        approved = {"word": "好む", "reading": "このむ", "globalRank": 4273}
        select_example(result, "好", approved, kun=True)
        self.assertEqual(result, {"好": approved})

    def test_orphaned_or_unpinned_kun_evidence_cannot_be_ignored(self):
        self.conn.execute("CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB)")
        self.conn.execute("INSERT INTO asset VALUES (?,?)", (vocabulary.KUN_ASSET, b"{}"))
        with self.assertRaisesRegex(ValueError, "missing card vocabulary evidence"):
            vocabulary.verification_inputs(self.conn, {})
        empty = json.dumps({"sources": {}, "characters": {}}).encode()
        self.conn.execute("INSERT INTO asset VALUES (?,?)", (vocabulary.ASSET, empty))
        with patch.object(vocabulary, "SHA256", hashlib.sha256(empty).hexdigest()):
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                vocabulary.verification_inputs(self.conn, {})
            self.conn.execute("UPDATE asset SET data=zeroblob(131073) WHERE name=?", (vocabulary.KUN_ASSET,))
            with self.assertRaisesRegex(ValueError, "invalid kun vocabulary evidence size"):
                vocabulary.verification_inputs(self.conn, {})

    def test_standalone_requires_exact_whole_word_and_undotted_reading(self):
        self.conn.executescript(learner_explainer.SCHEMA)
        self.conn.executescript("""
            INSERT INTO official_joyo_main_table_reading VALUES ('床','ゆか','kun',0,'床，床下');
            INSERT INTO kanjidic_reading VALUES (unicode('床'),'ja_kun','ゆか');
        """)
        learner_explainer.write_block(self.conn, 0, [(ord("床"), self.record | {"character": "床"})])
        self.assertEqual(list(kun_candidates(self.conn, set(), standalone=True)), [("床", "床", "ゆか", "ゆか")])
        self.assertEqual(list(kun_candidates(self.conn, {"床"}, standalone=True)), [])
        self.assertEqual(list(kun_candidates(self.conn, set())), [])

        def checked(**changes):
            item = dict(word="床", reading="ゆか", kunReading="ゆか", targetReading="ゆか", readingOffset=0)
            raw = json.dumps({"sources": {}, "characters": {"床": item | changes}}).encode()
            with patch.object(vocabulary, "STANDALONE_SHA256", hashlib.sha256(raw).hexdigest()):
                return vocabulary.selections(self.conn, raw, standalone=True)

        self.assertEqual(checked()["床"]["reading"], "ゆか")
        for wrong in ({"word": "床下"}, {"reading": "とこ"}, {"targetReading": "ゆ"},
                      {"kunReading": "ゆ.か"}, {"readingOffset": 1}):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, "standalone kun"):
                checked(**wrong)
        for change in ("example_text='床下'", "is_indented=1", "character_reading='とこ'"):
            with self.subTest(change=change):
                self.conn.execute("SAVEPOINT edit")
                self.conn.execute("UPDATE official_joyo_main_table_reading SET " + change)
                self.assertEqual(list(kun_candidates(self.conn, set(), standalone=True)), [])
                with self.assertRaisesRegex(ValueError, "dictionary kun-reading"):
                    checked()
                self.conn.execute("ROLLBACK TO edit")
                self.conn.execute("RELEASE edit")

    def test_standalone_evidence_requires_prior_assets_and_distinct_slots(self):
        self.conn.execute("CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB)")
        self.conn.executemany("INSERT INTO asset VALUES (?,?)", [
            (vocabulary.ASSET, b"on"), (vocabulary.STANDALONE_ASSET, b"single")])
        with patch.object(vocabulary, "selections", return_value={"床": {}}):
            with self.assertRaisesRegex(ValueError, "requires kun evidence"):
                vocabulary.verification_inputs(self.conn, {})
        with patch.object(vocabulary, "selections", side_effect=[{}, {"床": {}}, {"床": {}}]):
            with self.assertRaisesRegex(ValueError, "duplicate card vocabulary"):
                vocabulary.combined(self.conn, b"on", b"kun", b"single")
        self.conn.execute("UPDATE asset SET data=zeroblob(131073) WHERE name=?", (vocabulary.STANDALONE_ASSET,))
        with self.assertRaisesRegex(ValueError, "invalid standalone"):
            vocabulary.verification_inputs(self.conn, {})

    def test_reviewed_standalone_words_and_senses(self):
        base = Path(__file__).resolve().parents[1] / "data/learner"
        raw = (base / vocabulary.STANDALONE_ASSET).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), vocabulary.STANDALONE_SHA256)
        words = json.loads(raw)["characters"]
        self.assertEqual(len(words), 152)
        self.assertNotIn("者", words)
        for asset in (vocabulary.ASSET, vocabulary.KUN_ASSET):
            self.assertTrue(words.keys().isdisjoint(json.loads((base / asset).read_bytes())["characters"]))
        for c, item in words.items():
            self.assertEqual((item["word"], item["reading"], item["targetReading"], item["readingOffset"]),
                             (c, item["kunReading"], item["kunReading"], 0))
            self.assertTrue(0 < item["globalRank"] <= 5000)
        for c, entry, sense in (("脚", 1404630, 2), ("街", 1603990, 2), ("様", 1545790, 3)):
            self.assertEqual((words[c]["entryID"], words[c]["sense"]), (entry, sense))

    def test_reviewed_kun_words_and_senses(self):
        base = Path(__file__).resolve().parents[1] / "data/learner"
        raw = (base / vocabulary.KUN_ASSET).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), vocabulary.KUN_SHA256)
        on = json.loads((base / vocabulary.ASSET).read_bytes())["characters"]
        kun = json.loads(raw)["characters"]
        self.assertFalse(on.keys() & kun.keys())
        self.assertEqual(len(kun), 387)
        for c, item in kun.items():
            stem, suffix = item["kunReading"].split(".")
            self.assertEqual((item["word"], item["reading"], item["targetReading"], item["readingOffset"]),
                             (c + suffix, stem + suffix, stem, 0))
            self.assertTrue(0 < item["globalRank"] <= 5000)
        self.assertEqual((kun["好"]["word"], kun["好"]["targetReading"]), ("好む", "この"))
        self.assertEqual((kun["早"]["entryID"], kun["早"]["sense"]), (1404975, 2))
        self.assertEqual((kun["速"]["entryID"], kun["速"]["sense"]), (1404975, 1))


class CompoundVocabularyTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executescript("""
            CREATE TABLE official_joyo_main_table_reading(character_literal, character_reading,
                reading_kind, is_indented, example_text);
            INSERT INTO official_joyo_main_table_reading VALUES
                ('法','ホウ','on',0,'方法，法律'), ('方','ホウ','on',0,'方角，方法'),
                ('四','よ','kun',0,'四人'), ('人','ニン','on',0,'人気');
            CREATE TABLE kanjidic_reading(scalar, kind, reading);
            INSERT INTO kanjidic_reading VALUES (unicode('法'),'ja_on','ホウ'), (unicode('方'),'ja_on','ホウ'),
                (unicode('四'),'ja_kun','よ'), (unicode('人'),'ja_on','ニン');
        """)
        self.item = dict(word="方法", reading="ほうほう", targetReading="ほう", readingOffset=2,
                         compoundReadings=["ほう", "ほう"])

    def checked(self, **changes):
        raw = json.dumps({"sources": {}, "characters": {"法": self.item | changes}}).encode()
        with patch.object(vocabulary, "COMPOUND_SHA256", hashlib.sha256(raw).hexdigest()):
            return vocabulary.selections(self.conn, raw, compound=True)

    def test_both_readings_required_but_only_target_needs_official_example(self):
        self.assertEqual(set(vocabulary.compound_readings(self.conn)), {
            ("法", "方法", "ほうほう", "ほう"), ("方", "方法", "ほうほう", "ほう"),
            ("四", "四人", "よにん", "よ")})
        self.assertEqual(self.checked(), {"法": self.item})
        for mutation in ("UPDATE official_joyo_main_table_reading SET is_indented=1 WHERE character_literal='方'",
                         "UPDATE official_joyo_main_table_reading SET example_text='方法論' WHERE character_literal='法'",
                         "DELETE FROM kanjidic_reading WHERE scalar=unicode('方')",
                         "UPDATE kanjidic_reading SET kind='ja_kun' WHERE scalar=unicode('法')"):
            with self.subTest(mutation=mutation):
                self.conn.execute("SAVEPOINT edit")
                self.conn.execute(mutation)
                with self.assertRaisesRegex(ValueError, "unattested compound"):
                    self.checked()
                self.conn.execute("ROLLBACK TO edit")
                self.conn.execute("RELEASE edit")

    def test_identical_readings_have_distinct_offsets(self):
        for bad in ({"readingOffset": 0}, {"compoundReadings": ["ほうほう"]},
                    {"compoundReadings": ["ほ", "うほう"]}, {"reading": "ほうぼう"}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "compound"):
                self.checked(**bad)

    def test_preserve_sound_lessons_and_previous_evidence(self):
        with self.assertRaisesRegex(ValueError, "sound evidence"):
            vocabulary.example({"character": "法", "takeaway": {"kind": "reading"}}, self.item)
        with patch.object(vocabulary, "selections", return_value={}):
            with self.assertRaisesRegex(ValueError, "requires standalone evidence"):
                vocabulary.combined(self.conn, b"on", b"kun", None, b"compound")
        with patch.object(vocabulary, "selections", side_effect=[{}, {}, {"法": {}}, {"法": {}}]):
            with self.assertRaisesRegex(ValueError, "duplicate card vocabulary"):
                vocabulary.combined(self.conn, b"on", b"kun", b"single", b"compound")

    def test_changed_reading_is_word_specific_and_requires_both_dictionary_forms(self):
        self.conn.executescript("""
            INSERT INTO official_joyo_main_table_reading VALUES
                ('先','セン','on',0,'先生'), ('輩','ハイ','on',0,'先輩，後輩'), ('後','コウ','on',0,'後輩');
            INSERT INTO kanjidic_reading VALUES (unicode('先'),'ja_on','セン'), (unicode('輩'),'ja_on','ハイ'),
                (unicode('後'),'ja_on','コウ');
        """)
        spoken = ("輩", "先輩", "せんぱい", "ぱい")
        self.assertNotIn(spoken, set(vocabulary.compound_readings(self.conn)))
        choices = set(vocabulary.compound_readings(self.conn, expanded=True))
        self.assertIn(spoken, choices)
        self.assertNotIn(("輩", "後輩", "こうぱい", "ぱい"), choices)
        item = dict(word="先輩", reading="せんぱい", targetReading="ぱい", readingOffset=2,
                    dictionaryReadings=["せん", "はい"], compoundReadings=["せん", "ぱい"])

        def checked(changes):
            raw = json.dumps({"sources": {}, "characters": {"輩": item | changes}}).encode()
            with patch.object(vocabulary, "EXPANDED_SHA256", hashlib.sha256(raw).hexdigest()):
                return vocabulary.selections(self.conn, raw, expanded=True)

        self.assertEqual(checked({}), {"輩": item})
        for change in ({"dictionaryReadings": None}, {"dictionaryReadings": ["せん", "ぱい"]},
                       {"targetReading": "はい"}, {"readingOffset": 1},
                       {"reading": "せんはい", "compoundReadings": ["せん", "はい"], "targetReading": "はい"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                checked(change)
        self.conn.execute("DELETE FROM kanjidic_reading WHERE scalar=unicode('先')")
        with self.assertRaisesRegex(ValueError, "unattested compound"):
            checked({})

    def test_expanded_requires_prior_compounds(self):
        with patch.object(vocabulary, "selections", return_value={}):
            with self.assertRaisesRegex(ValueError, "requires compound evidence"):
                vocabulary.combined(self.conn, b"on", b"kun", b"single", None, b"extra")
        self.conn.execute("CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB)")
        self.conn.executemany("INSERT INTO asset VALUES (?,?)", [(vocabulary.ASSET, b"on"),
                                                                (vocabulary.EXPANDED_ASSET, b"")])
        with self.assertRaisesRegex(ValueError, "invalid expanded vocabulary evidence size"):
            vocabulary.verification_inputs(self.conn, {})

    def test_expanded_compound_evidence(self):
        base = Path(__file__).resolve().parents[1] / "data/learner"
        raw = (base / vocabulary.EXPANDED_ASSET).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), vocabulary.EXPANDED_SHA256)
        words = json.loads(raw)["characters"]
        self.assertEqual(len(words), 350)
        self.assertEqual(len({(i["word"], i["reading"]) for i in words.values()}), 341)
        for name in vocabulary.ASSETS[:-1]:
            self.assertTrue(words.keys().isdisjoint(json.loads((base / name).read_bytes())["characters"]))
        forms = {}
        for c, item in words.items():
            spans = item["compoundReadings"]
            word = item["word"]
            self.assertEqual(len(spans), 2)
            self.assertEqual("".join(spans), item["reading"])
            self.assertEqual(spans[word.index(c)], item["targetReading"])
            self.assertEqual(item["readingOffset"], 0 if word[0] == c else len(spans[0]))
            self.assertTrue(0 < item["globalRank"] <= 15000)
            if "dictionaryReadings" in item:
                forms[word] = (tuple(item["dictionaryReadings"]), tuple(spans))
        self.assertEqual(forms, vocabulary.COMPOUND_FORMS)
        self.assertEqual(forms["列車"], (("れつ", "しゃ"), ("れっ", "しゃ")))
        self.assertEqual(words["局"]["targetReading"], "きょく")
        self.assertEqual(words["輩"]["targetReading"], "ぱい")

    def test_reviewed_compounds(self):
        base = Path(__file__).resolve().parents[1] / "data/learner"
        raw = (base / vocabulary.COMPOUND_ASSET).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), vocabulary.COMPOUND_SHA256)
        words = json.loads(raw)["characters"]
        self.assertEqual(len(words), 255)
        self.assertEqual(len({(i["word"], i["reading"]) for i in words.values()}), 232)
        for c, item in words.items():
            spans = item["compoundReadings"]
            self.assertEqual(len(spans), 2)
            self.assertEqual("".join(spans), item["reading"])
            self.assertEqual(spans[item["word"].index(c)], item["targetReading"])
            self.assertTrue(0 < item["globalRank"] <= 5000)
        for c in "旦那":
            self.assertEqual((words[c]["entryID"], words[c]["sense"]), (1418410, 2))
        self.assertEqual(words["者"]["word"], "医者")
        self.assertEqual(words["四"]["compoundReadings"], ["よ", "にん"])
        self.assertEqual([words[c]["readingOffset"] for c in "方法"], [0, 2])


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
