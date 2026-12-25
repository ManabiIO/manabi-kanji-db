"""Evidence and card projection checks for frequent non-Jōyō words."""
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from kanjidb import learner_vocabulary as vocabulary, yamlio
from scripts.audit_mnemonic_corpus import INPUTS, lexical_checks
from scripts import build_nonjoyo_vocabulary as build


ROOT = Path(__file__).resolve().parents[1]
RAW = (ROOT / "data/learner" / vocabulary.NONJOYO_ASSET).read_bytes()


class NonJoyoVocabularyTests(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE asset(name PRIMARY KEY, data);
            CREATE TABLE source(id,sha256);
            CREATE TABLE reference(id,source_id,snapshot_hash);
            CREATE TABLE learner_priority_character(scalar,cohort);
            CREATE TABLE kanjidic_reading(scalar,kind,reading);
            CREATE TABLE story(claim_id,target_reference_id,target_selector,fictional,text_revision);
            CREATE TABLE approved_claim(id,subject_literal,kind,subject_type,locale,
                                        target_language,status,review_state,text_revision);
        """)
        evidence = json.loads(RAW)
        for ref, digest in evidence["sources"].items():
            db.execute("INSERT INTO source VALUES (?,?)", (ref, digest))
            db.execute("INSERT INTO reference VALUES (?,?,?)", (ref, ref, digest))
        self.words = evidence["characters"]
        for c, row in self.words.items():
            db.execute("INSERT INTO learner_priority_character VALUES (?,'frequent-non-joyo')", (ord(c),))
            db.execute("INSERT INTO kanjidic_reading VALUES (?,'ja_kun',?)", (ord(c), row["kunReading"]))
            db.execute("INSERT INTO story VALUES (?,?,?,1,?)",
                       (c, row["reference"], row["selector"], row["textRevision"]))
            db.execute("""INSERT INTO approved_claim VALUES
                (?,?,'mnemonic','character','en','ja','approved','approved',?)""", (c, c, row["textRevision"]))

    def test_reviewed_inventory_matches_current_claims_and_editorial_choices(self):
        self.assertLessEqual(len(RAW), 131072)
        self.assertEqual((build.serialize(json.loads(RAW)) + "\n").encode(), RAW)
        self.assertEqual(json.loads(RAW)["normalizedFactsSHA256"], build.FACTS_SHA256)
        selected = vocabulary.nonjoyo_examples(self.db, {}, RAW)
        self.assertEqual(len(selected), 286)
        self.assertEqual(sum(c == row["word"] for c, row in selected.items()), 155)
        self.assertEqual(len({row["factRow"] for row in selected.values()}), len(selected))
        self.assertEqual([(x["word"], x["reading"], x["entryID"], x["sense"]) for x in selected.values()],
                         list(build.CHOICES))
        for c, row in selected.items():
            claim = yamlio.load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")
            story = claim["story"]
            self.assertEqual((row["reference"], row["selector"], row["textRevision"]),
                             (story["targetReference"], story["targetSelector"], story["textRevision"]), c)
        self.assertNotIn("贄", selected)  # The story's offering sense is marked archaic.
        self.assertEqual(selected["馳"]["sense"], 2)
        self.assertEqual(selected["噛"]["sense"], 2)
        self.assertEqual(selected["掠"]["sense"], 3)

    def test_requires_bound_source_target_cohort_and_dictionary_reading(self):
        for sql, error in (
            ("UPDATE source SET sha256='wrong'", "source mismatch"),
            ("UPDATE reference SET snapshot_hash='wrong'", "source mismatch"),
            ("UPDATE story SET target_selector='other'", "wording changed"),
            ("UPDATE approved_claim SET review_state='pending'", "approved mnemonic"),
            ("UPDATE learner_priority_character SET cohort='joyo'", "frequent non-Jōyō"),
            ("UPDATE kanjidic_reading SET kind='nanori'", "dictionary kun"),
            ("UPDATE kanjidic_reading SET reading='うれしい' WHERE scalar=unicode('嬉')", "dictionary kun"),
        ):
            with self.subTest(sql=sql):
                self.db.execute("SAVEPOINT original")
                self.db.execute(sql)
                with self.assertRaisesRegex(ValueError, error):
                    vocabulary.nonjoyo_examples(self.db, {}, RAW)
                self.db.execute("ROLLBACK TO original")
                self.db.execute("RELEASE original")
        for field, value in (("sense", 0), ("factRow", -1), ("globalRank", 50001), ("entryID", True),
                             ("readingOffset", 1), ("targetReading", "うれし"), ("word", "嬉し")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                vocabulary.check_nonjoyo(self.db, "嬉", self.words["嬉"] | {field: value})

    def test_projection_preserves_existing_examples_and_sound_lessons(self):
        with self.assertRaisesRegex(ValueError, "vacant slot"):
            vocabulary.nonjoyo_examples(self.db, {"嬉": {}}, RAW)
        selected = vocabulary.nonjoyo_examples(self.db, {}, RAW)
        records = {c: {"character": c, "components": []} for c in selected}
        with patch.dict(records["嬉"], example={"word": "嬉々", "reading": "きき"}):
            with self.assertRaisesRegex(ValueError, "vacant slot"):
                vocabulary.project(records, selected)
        with patch.dict(records["嬉"], takeaway={"kind": "reading"}):
            with self.assertRaisesRegex(ValueError, "sound evidence"):
                vocabulary.example(records["嬉"], selected["嬉"])
        with patch.object(vocabulary, "INHERITED_SHA256", hashlib.sha256(b"{}").hexdigest()):
            self.assertEqual(vocabulary.project(records, selected), {
                "cardVocabularyExamples": 286, "joyoCardVocabularyAdditions": 0, vocabulary.NONJOYO_COUNT: 286})
        self.assertEqual(records["嬉"]["example"], {"word": "嬉しい", "reading": "うれしい"})
        self.assertEqual(records["蟹"]["example"], {"word": "蟹", "reading": "かに"})

    def test_only_explicitly_withheld_sound_hints_allow_an_extra_meaning_example(self):
        item = vocabulary.nonjoyo_examples(self.db, {}, RAW)["噂"]
        rel = dict(readings=["ソン"], defaultReading=None, usefulReadings=[], usefulExamples=[])
        card = {"character": "噂", "takeaway": {"kind": "meaning"},
                "components": [{"roles": ["Sound"], "readingRelationship": rel}]}
        self.assertEqual(vocabulary.example(card, item), {"word": "噂", "reading": "うわさ"})
        with self.assertRaisesRegex(ValueError, "sound evidence"):
            vocabulary.example(card, self.words["噂"])
        for change in (dict(defaultReading="ソン"), dict(usefulReadings=["ソン"]),
                       dict(usefulExamples=[{"word": "噂"}]), dict(usefulExamples=None)):
            with patch.dict(rel, change), self.assertRaisesRegex(ValueError, "sound evidence"):
                vocabulary.example(card, item)
        with patch.dict(card, takeaway={"kind": "reading"}), self.assertRaisesRegex(ValueError, "sound evidence"):
            vocabulary.example(card, item)

    def test_verifier_accepts_old_snapshots_and_pairs_the_new_count_with_its_asset(self):
        db = self.db
        fields = dict.fromkeys(vocabulary.COUNT_FIELDS, 0)
        manifest = fields | {vocabulary.NONJOYO_COUNT: 286}
        db.executemany("INSERT INTO asset VALUES (?,?)", [(name, b"test") for name in
                       (vocabulary.ASSET, vocabulary.MATCH_ASSET, vocabulary.CONTEXT_ASSET, vocabulary.READING_ASSET)])
        with patch.object(vocabulary, "combined", return_value={}), patch.object(vocabulary, "match_examples", return_value={}):
            self.assertEqual(vocabulary.verification_inputs(db, fields), {})
            with self.assertRaisesRegex(ValueError, "occur together"):
                vocabulary.verification_inputs(db, manifest)
            db.execute("INSERT INTO asset VALUES (?,?)", (vocabulary.NONJOYO_ASSET, RAW))
            self.assertEqual(len(vocabulary.verification_inputs(db, manifest)), 286)
            for bad in (fields, fields | {vocabulary.NONJOYO_COUNT: 285}, fields | {vocabulary.NONJOYO_COUNT: True}):
                with self.assertRaisesRegex(ValueError, "count"):
                    vocabulary.verification_inputs(db, bad)
            for data in (RAW + b" ", b"", b"x" * 131073):
                db.execute("UPDATE asset SET data=? WHERE name=?", (data, vocabulary.NONJOYO_ASSET))
                with self.assertRaisesRegex(ValueError, "digest"):
                    vocabulary.verification_inputs(db, manifest)

    def test_corpus_audit_uses_december_sense_with_october_alignment(self):
        row = self.words["馳"] | {"cohort": "frequent-non-joyo"}
        example = {"word": "馳せる", "reading": "はせる"}
        xml = (f'<JMdict><entry><ent_seq>{row["entryID"]}</ent_seq><k_ele><keb>馳せる</keb></k_ele>'
               '<r_ele><reb>はせる</reb></r_ele><sense/>{}</entry></JMdict>')
        self.db.execute("INSERT INTO asset VALUES ('manifest.json','{}')")
        with TemporaryDirectory() as temp, patch.object(vocabulary, "verification_inputs", return_value={"馳": row}):
            directory = Path(temp).resolve(strict=True)
            furigana = [{"text": "馳せる", "reading": "はせる",
                         "furigana": [{"ruby": "馳", "rt": "は"}, {"ruby": "せる"}]}]
            with ZipFile(directory / INPUTS["compound-furigana-alignments"], "x") as archive:
                archive.writestr("JmdictFurigana.json", json.dumps(furigana))
            (directory / "JMdict_e.gz").write_bytes(gzip.compress(xml.format("").encode()))
            (directory / "jiten-global.csv").write_bytes(b"")
            files = INPUTS | {vocabulary.NONJOYO_JMDICT: "JMdict_e-2026-12-25.gz"}
            for sense in ("<sense/>", "<sense><misc>archaic</misc></sense>"):
                (directory / files[vocabulary.NONJOYO_JMDICT]).write_bytes(gzip.compress(xml.format(sense).encode()))
                for ref, filename in files.items():
                    digest = hashlib.sha256((directory / filename).read_bytes()).hexdigest()
                    self.db.execute("UPDATE reference SET snapshot_hash=? WHERE id=?", (digest, ref))
                    self.db.execute("UPDATE source SET sha256=? WHERE id=?", (digest, ref))
                if "archaic" in sense:
                    with self.assertRaisesRegex(ValueError, "non-Jōyō sense"):
                        lexical_checks(self.db, directory, {"馳": example}, {})
                else:
                    self.assertEqual(lexical_checks(self.db, directory, {"馳": example}, {}), {"馳": row})

    def test_generation_checks_alignment_rank_and_selected_sense(self):
        choices = [("嬉しい", "うれしい", 1219510, 1)]
        fact = dict(surface="嬉しい", reading="うれしい", globalRank=1316,
                    alignmentStatus="unique", segments=[["嬉", "うれ"], ["しい", "しい"]])
        xml = """<JMdict><entry><ent_seq>1219510</ent_seq><k_ele><keb>嬉しい</keb></k_ele>
                 <r_ele><reb>うれしい</reb></r_ele><sense/><sense><misc>archaic</misc></sense>
                 <sense><stagk>欣しい</stagk></sense></entry></JMdict>""".encode()
        result = build.select(self.db, [fact], BytesIO(xml), choices)
        self.assertEqual(result["嬉"], self.words["嬉"] | {"factRow": 1})
        for change in ({"segments": [["嬉しい", "うれしい"]]}, {"segments": [["嬉", "うれ"], ["い", "しい"]]},
                       {"alignmentStatus": "ambiguous"}, {"globalRank": 50001}, {"globalRank": None}):
            with self.assertRaises(ValueError):
                build.select(self.db, [fact | change], BytesIO(xml), choices)
        for sense in (2, 3):
            with self.assertRaisesRegex(ValueError, "sense"):
                build.select(self.db, [fact], BytesIO(xml), [("嬉しい", "うれしい", 1219510, sense)])
