"""Check the exact scene, word and reading on Reader's ranked non-Jōyō cards."""
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from kanjidb import learner_vocabulary as v, yamlio
from scripts import build_reader_vocabulary as build


ROOT = Path(__file__).resolve().parents[1]
RAW = (ROOT / "data/learner" / v.READER_ASSET).read_bytes()
DATA = json.loads(RAW)
WORDS = DATA["characters"]


class ReaderWordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db = cls.db = sqlite3.connect(":memory:")
        cls.addClassCleanup(db.close)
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
        for ref, digest in DATA["sources"].items():
            db.execute("INSERT INTO source VALUES (?,?)", (ref, digest))
            db.execute("INSERT INTO reference VALUES (?,?,?)", (ref, ref, digest))
        for c, item in WORDS.items():
            story = yamlio.load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")["story"]
            db.execute("INSERT INTO story VALUES (?,?,?,1,?)",
                       (c, story["targetReference"], story["targetSelector"], story["textRevision"]))
            db.execute("""INSERT INTO approved_claim VALUES
                (?,?,'mnemonic','character','en','ja','approved','approved',?)""", (c, c, story["textRevision"]))
            db.execute("INSERT INTO learner_priority_character VALUES (?,'frequent-non-joyo')", (ord(c),))
            indexed = item["dictionaryReading"]
            kind = "ja_on" if indexed == v.katakana(item["targetReading"]) else "ja_kun"
            db.execute("INSERT INTO kanjidic_reading VALUES (?,?,?)", (ord(c), kind, indexed))

    def setUp(self):
        self.db.execute("SAVEPOINT original")
        self.addCleanup(self.db.execute, "RELEASE original")
        self.addCleanup(self.db.execute, "ROLLBACK TO original")

    def test_reviewed_words_are_bound_to_current_stories(self):
        self.assertLessEqual(len(RAW), 131072)
        self.assertEqual((build.serialize(DATA) + "\n").encode(), RAW)
        self.assertEqual(DATA["normalizedFactsSHA256"], build.FACTS_SHA256)
        selected = v.nonjoyo_examples(self.db, {}, RAW, reader=True)
        self.assertEqual(len(selected), 301)
        self.assertEqual(sum(r["soundLesson"] for r in selected.values()), 52)
        self.assertEqual(list(build.CHOICES), [
            (c, r["word"], r["reading"], r["entryID"], r["sense"], r["dictionaryReading"], r["soundLesson"])
            for c, r in selected.items()])
        self.assertEqual([(selected[c]["word"], selected[c]["sense"]) for c in "痺洩囮"],
                         [("麻痺", 2), ("漏洩", 2), ("囮", 2)])
        self.assertEqual(selected["躊"]["factRow"], selected["躇"]["factRow"])
        self.assertEqual([selected[c]["readingOffset"] for c in "躊躇"], [0, 3])
        self.assertNotIn("楓", selected)  # ふう is sweetgum. This scene teaches maple.
        self.assertNotIn("贄", selected)

    def test_requires_exact_segment_dictionary_reading_and_eligible_rank(self):
        check = v.check_reader_word
        for change in ({"segments": [["口を噤", "くちをつぐ"], ["む", "む"]]},
                       {"segments": [["口", "くちを"], ["を", ""], ["噤", "つぐ"], ["む", "む"]]},
                       {"targetReading": "つ"}, {"dictionaryReading": "つぐ.る"},
                       {"readingOffset": 2}, {"globalRank": None, "novelRank": None},
                       {"globalRank": 50001}, {"novelRank": True}, {"soundLesson": 1},
                       {"entryID": 0}, {"sense": -1}, {"factRow": False}, {"binding": "old"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(self.db, "噤", WORDS["噤"] | change)
        for sql in ("UPDATE story SET target_selector='other'", "UPDATE story SET text_revision='new'",
                    "UPDATE kanjidic_reading SET kind='nanori'", "UPDATE learner_priority_character SET cohort='joyo'"):
            with self.subTest(sql=sql):
                self.db.execute("SAVEPOINT stale")
                self.db.execute(sql)
                with self.assertRaises(ValueError):
                    check(self.db, "噤", WORDS["噤"])
                self.db.execute("ROLLBACK TO stale")
                self.db.execute("RELEASE stale")

    def test_preserves_exact_sound_lessons_and_vacant_slots(self):
        pair = dict(word="麻痺", reading="まひ")
        rel = dict(defaultReading="ヒ", usefulExamples=[pair | {"kanjiReading": "ひ"}])
        record = dict(character="痺", components=[dict(roles=["Sound"], readingRelationship=rel)])
        item = WORDS["痺"]
        self.assertEqual(v.example(record, item), pair)
        for change in ({"word": "麻痹"}, {"targetReading": "び"}, {"reading": "まび"}, {"soundLesson": False}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "sound"):
                v.example(record, item | change)
        with self.assertRaisesRegex(ValueError, "sound"):
            v.example(record | {"components": []}, item)
        conflicting = dict(roles=["Sound"], readingRelationship=dict(defaultReading="ビ"))
        with self.assertRaisesRegex(ValueError, "sound"):
            v.example(record | {"components": record["components"] + [conflicting]}, item)
        with self.assertRaisesRegex(ValueError, "vacant slot"):
            v.nonjoyo_examples(self.db, {"痺": {}}, RAW, reader=True)
        with self.assertRaisesRegex(ValueError, "vacant slot"):
            v.project({"痺": record | {"example": pair}}, {"痺": item})

    def test_manifest_requires_both_evidence_layers_and_checks_source_digests(self):
        db = self.db
        manifest = dict.fromkeys(v.COUNT_FIELDS, 0) | {v.NONJOYO_COUNT: len(WORDS)}
        db.executemany("INSERT INTO asset VALUES (?,?)", [(name, b"test") for name in
                       (v.ASSET, v.MATCH_ASSET, v.CONTEXT_ASSET, v.READING_ASSET)])
        db.execute("INSERT INTO asset VALUES (?,?)", (v.READER_ASSET, RAW))
        with self.assertRaisesRegex(ValueError, "earlier"):
            v.verification_inputs(db, manifest)
        db.execute("INSERT INTO asset VALUES (?,?)", (v.NONJOYO_ASSET, b"test"))
        previous = v.nonjoyo_examples

        def apply(conn, selected, data, *, reader=False):
            return previous(conn, selected, data, reader=True) if reader else {"先": {}}

        with patch.object(v, "combined", return_value={}), patch.object(v, "match_examples", return_value={}), \
                patch.object(v, "nonjoyo_examples", apply):
            with self.assertRaisesRegex(ValueError, "count"):
                v.verification_inputs(db, manifest)
            manifest[v.NONJOYO_COUNT] += 1
            self.assertEqual(len(v.verification_inputs(db, manifest)), len(WORDS) + 1)
            db.execute("UPDATE source SET sha256='wrong' WHERE id='compound-jiten-novel-ranks'")
            with self.assertRaisesRegex(ValueError, "source mismatch"):
                v.verification_inputs(db, manifest)
            db.execute("UPDATE asset SET data=? WHERE name=?", (RAW + b" ", v.READER_ASSET))
            with self.assertRaisesRegex(ValueError, "digest"):
                v.verification_inputs(db, manifest)

    def test_generator_rejects_ambiguous_rows_wrong_sense_or_unranked_words(self):
        choices = [row for row in build.CHOICES if row[0] in "躊躇"]
        xml = """<JMdict><entry><ent_seq>1573370</ent_seq><k_ele><keb>躊躇</keb></k_ele>
        <r_ele><reb>ちゅうちょ</reb></r_ele><sense/><sense><misc>archaic</misc></sense></entry></JMdict>""".encode()
        fact = dict(surface="躊躇", reading="ちゅうちょ", globalRank=50001, novelRank=50000,
                    alignmentStatus="unique", segments=[["躊", "ちゅう"], ["躇", "ちょ"]])
        result = build.select(self.db, [fact], BytesIO(xml), choices)
        for c in "躊躇":
            self.assertEqual(result[c], WORDS[c] | dict(globalRank=None, novelRank=50000, factRow=1))
        for rows in ([], [fact, fact], [fact | {"novelRank": None}], [fact | {"alignmentStatus": "ambiguous"}],
                     [fact | {"segments": [["躊躇", "ちゅうちょ"]]}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                build.select(self.db, rows, BytesIO(xml), choices)
        c, w, r, eid, _, k, sound = choices[0]
        wrong = (c, w, r, eid, 2, k, sound)
        for edits in ([wrong], [wrong, choices[1]], [wrong, wrong]):
            with self.assertRaises(ValueError):
                build.select(self.db, [fact], BytesIO(xml), edits)
