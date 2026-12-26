"""Check scene-specific replacements independently of an installed donor cache."""
from copy import deepcopy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from kanjidb import learner_vocabulary as vocabulary, yamlio
from scripts import build_recall_vocabulary as build


ROOT = Path(__file__).resolve().parents[1]
RAW = (ROOT / "data/learner" / vocabulary.RECALL_ASSET).read_bytes()


class RecallTests(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE asset(name PRIMARY KEY, data);
            CREATE TABLE source(id,sha256);
            CREATE TABLE reference(id,source_id,snapshot_hash);
            CREATE TABLE kanjidic_reading(scalar,kind,reading);
            CREATE TABLE official_joyo_main_table_reading(character_literal,reading_kind,character_reading,is_indented);
            CREATE TABLE story(claim_id,target_reference_id,target_selector,fictional,text_revision);
            CREATE TABLE approved_claim(id,subject_literal,kind,subject_type,locale,
                                        target_language,status,review_state,text_revision);
        """)
        data = json.loads(RAW)
        for ref, digest in data["sources"].items():
            db.execute("INSERT INTO source VALUES (?,?)", (ref, digest))
            db.execute("INSERT INTO reference VALUES (?,?,?)", (ref, ref, digest))
        self.old = {}
        self.rows = data["characters"]
        for c, row in self.rows.items():
            story = yamlio.load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")["story"]
            db.execute("INSERT INTO story VALUES (?,?,?,1,?)",
                       (c, story["targetReference"], story["targetSelector"], story["textRevision"]))
            db.execute("INSERT INTO approved_claim VALUES (?,?,'mnemonic','character','en','ja','approved','approved',?)",
                       (c, c, story["textRevision"]))
            for ch, span in zip(row["word"], row["wordReadings"], strict=True):
                kind, reading = ("kun", span) if ch == "沢" else ("on", vocabulary.katakana(span))
                db.execute("INSERT INTO kanjidic_reading VALUES (?,?,?)", (ord(ch), "ja_" + kind, reading))
                db.execute("INSERT INTO official_joyo_main_table_reading VALUES (?,?,?,0)", (ch, kind, reading))
            old, _, _, _, _ = build.CHOICES[c]
            self.old[c] = dict(word=old[0], reading=old[1], targetReading=row["targetReading"])

    def test_exact_replacement_and_source_bindings(self):
        self.assertEqual(vocabulary.recall_examples(self.db, self.old, RAW), self.rows)
        self.assertEqual(len(self.rows), 7)
        for c, row in self.rows.items():
            old, pair, entry, sense, sound = build.CHOICES[c]
            self.assertEqual(tuple(row["previous"]), old)
            self.assertEqual((row["word"], row["reading"]), pair)
            self.assertEqual((row["entryID"], row["sense"]), (entry, sense))
            self.assertEqual((row["soundGroup"], row["soundShape"]) if "soundGroup" in row else None, sound)
        with self.assertRaisesRegex(ValueError, "digest"):
            vocabulary.recall_examples(self.db, self.old, RAW + b" ")
        for prior in ({}, {"word": "幸福", "reading": "こうふく", "inheritedExample": {}},
                      self.old["福"] | {"word": "祝福"}, self.old["福"] | {"targetReading": "こう"}):
            with self.assertRaises(ValueError):
                vocabulary.recall_examples(self.db, self.old | {"福": prior}, RAW)
        for sql in ("UPDATE source SET sha256='wrong'", "UPDATE story SET target_selector='other'",
                    "UPDATE approved_claim SET text_revision='stale'",
                    "UPDATE kanjidic_reading SET kind='nanori' WHERE scalar=unicode('実')",
                    "UPDATE official_joyo_main_table_reading SET is_indented=1 WHERE character_literal='沢'"):
            with self.subTest(sql=sql):
                self.db.execute("SAVEPOINT original")
                self.db.execute(sql)
                with self.assertRaises(ValueError):
                    vocabulary.recall_examples(self.db, self.old, RAW)
                self.db.execute("ROLLBACK TO original")
                self.db.execute("RELEASE original")

    def test_sound_projection_retains_the_original_and_verification_is_read_only(self):
        item = self.rows["薄"]
        old = dict(word="軽薄", reading="けいはく", kanjiReading="はく")
        new = dict(word="希薄", reading="きはく", kanjiReading="はく")
        hit = dict(surface="希薄", reading="きはく", position=1, rank=16829, character="薄", alignedReading="はく")
        rel = dict(component="溥", defaultReading="ハク", usefulReadings=["ハク"], readings=["ハク"],
                   usefulExamples=[old], readingPattern={"examples": [hit]})
        group = "kvg:08584-g2"
        part = dict(id=group, roles=["Sound"], groups=[group], shape="溥", strokes=[3, 4], readingRelationship=rel)
        drawn = dict(id=group, attributes={"element": "溥"}, strokes=[3, 4])
        card = dict(character="薄", components=[part], groups=[drawn], takeaway=dict(kind="reading", componentID=group))
        for obj, changes in ((hit, {"character": "別", "rank": 16830, "position": True, "alignedReading": "うす",
                                    "reading": "けいはく", "surface": "軽薄"}),
                             (rel, {"component": "別", "defaultReading": "ウス", "usefulReadings": [], "usefulExamples": []}),
                             (part, {"roles": ["Part"], "id": "other", "groups": []}),
                             (drawn, {"attributes": {"element": "艹"}, "strokes": [4]})):
            for key, value in changes.items():
                with self.subTest(key=key), patch.dict(obj, {key: value}), self.assertRaises(ValueError):
                    vocabulary.checked_sound_lesson(card, item, projecting=True)
        with self.assertRaisesRegex(ValueError, "useful sound examples"):
            vocabulary.example(card, item)
        self.assertEqual(rel["usefulExamples"], [old])
        with patch.object(vocabulary, "INHERITED_SHA256", hashlib.sha256(b"{}").hexdigest()):
            result = vocabulary.project({"薄": card}, {"薄": item})
        self.assertEqual(result[vocabulary.RECALL_COUNT], 1)
        self.assertEqual(card["example"], {"word": "希薄", "reading": "きはく"})
        self.assertEqual(rel["usefulExamples"], [old, new])
        before = deepcopy(card)
        self.assertEqual(vocabulary.example(card, item), card["example"])
        self.assertEqual(card, before)
        for examples in ([new], [old], [new, old], [old, new, new]):
            with patch.dict(rel, usefulExamples=examples), self.assertRaises(ValueError):
                vocabulary.example(card, item)

    def test_recall_manifest_requires_its_asset_and_an_exact_count(self):
        db = self.db
        fields = dict.fromkeys(vocabulary.COUNT_FIELDS, 0) | {vocabulary.NONJOYO_COUNT: 0}
        manifest = fields | {vocabulary.RECALL_COUNT: 7}
        db.executemany("INSERT INTO asset VALUES (?,?)", [(name, b"test") for name in (
            vocabulary.ASSET, vocabulary.MATCH_ASSET, vocabulary.CONTEXT_ASSET, vocabulary.READING_ASSET,
            vocabulary.NONJOYO_ASSET, vocabulary.READER_ASSET)])
        with (patch.object(vocabulary, "combined", return_value=self.old),
              patch.object(vocabulary, "match_examples", return_value=self.old),
              patch.object(vocabulary, "nonjoyo_examples", return_value=self.old)):
            self.assertEqual(vocabulary.verification_inputs(db, fields), self.old)
            with self.assertRaisesRegex(ValueError, "occur together"):
                vocabulary.verification_inputs(db, manifest)
            db.execute("INSERT INTO asset VALUES (?,?)", (vocabulary.RECALL_ASSET, RAW))
            self.assertEqual(vocabulary.verification_inputs(db, manifest), self.rows)
            for bad in (fields, manifest | {vocabulary.RECALL_COUNT: 6}, manifest | {vocabulary.RECALL_COUNT: True}):
                with self.assertRaisesRegex(ValueError, "count"):
                    vocabulary.verification_inputs(db, bad)

    def test_grouped_ruby_duplicates_and_inapplicable_senses(self):
        fact = dict(surface="果実", reading="かじつ", globalRank=9065, alignmentStatus="unique",
                    segments=[["果", "か"], ["実", "じつ"]])
        xml = """<JMdict><entry><ent_seq>1192940</ent_seq><k_ele><keb>果実</keb></k_ele>
                 <r_ele><reb>かじつ</reb></r_ele><sense/><sense><stagk>別</stagk></sense></entry></JMdict>""".encode()
        choices = {"果": build.CHOICES["果"]}
        self.assertEqual(build.select(self.db, [fact], BytesIO(xml), choices)["果"], self.rows["果"] | {"factRow": 1})
        for facts in ([], [fact, fact], [fact | {"alignmentStatus": "ambiguous"}],
                      [fact | {"segments": [["果実", "かじつ"]]}], [fact | {"globalRank": 50001}]):
            with self.assertRaises(ValueError):
                build.select(self.db, facts, BytesIO(xml), choices)
        with self.assertRaisesRegex(ValueError, "sense"):
            build.select(self.db, [fact], BytesIO(xml), {"果": (*choices["果"][:3], 2, None)})
