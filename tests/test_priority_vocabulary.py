"""Check proposal history and the reviewed examples promoted into learner cards."""
import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from kanjidb import learner_vocabulary as v, yamlio
from kanjidb.learner_explainer import load_compact_component_selections
from kanjidb.validation import parse_reading_example_evidence
from scripts import build_priority_vocabulary as build


ROOT = Path(__file__).resolve().parents[1]


class PriorityExamples(unittest.TestCase):
    def test_review_packet_only_has_pinned_candidates(self):
        selection = json.loads(build.SELECTION.read_bytes())
        self.assertEqual(selection["status"], "pending")
        self.assertEqual(selection["screened"], 715)
        words = selection["candidates"]
        self.assertEqual(len(words), 122)
        self.assertNotIn("楓", words)  # Sweetgum is a different sense.
        self.assertNotIn("仔", words)  # 仔細 does not illustrate animal offspring.
        self.assertEqual((words["伯"]["word"], words["伯"]["targetReading"]), ("伯爵", "はく"))
        self.assertEqual(words["茨"]["sense"], 3)
        self.assertTrue(all(row["cohort"] in {"joyo", "frequent-non-joyo"} for row in words.values()))
        self.assertTrue(all(row["word"].count(c) == 1 for c, row in words.items()))

    def test_check_rejects_missing_occupied_out_of_scope_and_conflicting_cards(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE learner_priority_character(scalar,cohort,cohort_position)")
        db.execute("INSERT INTO learner_priority_character VALUES (unicode('哭'),'frequent-non-joyo',1000)")
        item = dict(word="慟哭", reading="どうこく", targetReading="こく", cohort="frequent-non-joyo",
                    soundLesson=False)
        card = dict(character="哭", components=[])
        with patch.object(build, "card_records", return_value=[("哭", card)]) as records:
            build.check_cards(db, {"哭": item})
            for change in ({"example": {"word": "先"}}, {"takeaway": {"kind": "reading"}}):
                with patch.dict(card, change), self.assertRaises(ValueError):
                    build.check_cards(db, {"哭": item})
            db.execute("UPDATE learner_priority_character SET cohort_position=1001")
            with self.assertRaisesRegex(ValueError, "outside"):
                build.check_cards(db, {"哭": item})
            records.return_value = []
            with self.assertRaisesRegex(ValueError, "missing"):
                build.check_cards(db, {"哭": item})

    def test_draw_and_proposed_text_are_distinct_from_live_claims(self):
        directory = ROOT / "data/coverage"
        report = json.loads((directory / "mnemonic-recall-2026-12-26b.json").read_bytes())
        drafts = json.loads((directory / "mnemonic-proposals-2026-12-26.json").read_bytes())
        self.assertEqual(drafts["status"], "pending")
        cards = report["cards"]
        self.assertEqual(set(cards), set("".join(part["characters"] for part in report["draw"].values())))
        self.assertEqual(len(cards), 96)
        self.assertEqual(sum(row["draft"] for row in cards.values()), 73)
        self.assertEqual(len(drafts["drafts"]), 114)
        self.assertLessEqual(report["splitReview"]["warnings"].keys(), drafts["drafts"].keys())
        for c, proposal in drafts["drafts"].items():
            self.assertEqual(proposal["claimId"], f"story-en-u{ord(c):x}")
            self.assertNotEqual(proposal["priorRevision"], proposal["proposedRevision"])
            if c in cards:
                source = report["restored"].get(c, {}).get("toRevision", cards[c]["revision"])
                self.assertEqual(proposal["priorRevision"], source)


RAW = (ROOT / "data/learner" / v.PRIORITY_ASSET).read_bytes()
DATA = json.loads(RAW)
WORDS = DATA["characters"]
TABLE_RAW = (ROOT / "data/learner" / v.TABLE_ASSET).read_bytes()
TABLE = json.loads(TABLE_RAW)["characters"]


class ReviewedExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db = cls.db = sqlite3.connect(":memory:")
        cls.addClassCleanup(db.close)
        db.executescript("""
            CREATE TABLE asset(name PRIMARY KEY, data);
            CREATE TABLE official_joyo_main_table_reading(
                character_literal, reading_ordinal, is_indented, reading_kind, character_reading, example_text);
            CREATE TABLE source(id,sha256);
            CREATE TABLE reference(id,source_id,snapshot_hash);
            CREATE TABLE learner_priority_character(scalar,cohort,cohort_position);
            CREATE TABLE kanjidic_reading(scalar,kind,reading);
            CREATE TABLE story(claim_id,target_reference_id,target_selector,fictional,text_revision);
            CREATE TABLE approved_claim(id,subject_literal,kind,subject_type,locale,
                                        target_language,status,review_state,text_revision,revision);
        """)
        for ref, digest in (DATA["sources"] | json.loads(TABLE_RAW)["sources"]).items():
            db.execute("INSERT INTO source VALUES (?,?)", (ref, digest))
            db.execute("INSERT INTO reference VALUES (?,?,?)", (ref, ref, digest))
        for c, row in (WORDS | TABLE).items():
            claim = yamlio.load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")
            story = claim["story"]
            db.execute("INSERT INTO story VALUES (?,?,?,1,?)",
                       (c, story["targetReference"], story["targetSelector"], story["textRevision"]))
            db.execute("INSERT INTO approved_claim VALUES (?,?,'mnemonic','character','en','ja','approved','approved',?,?)",
                       (c, c, story["textRevision"], claim["revision"]))
            db.execute("INSERT INTO learner_priority_character VALUES (?,?,1)", (ord(c), row["cohort"]))
            kind = "ja_on" if v.katakana(row["targetReading"]) == row["dictionaryReading"] else "ja_kun"
            db.execute("INSERT INTO kanjidic_reading VALUES (?,?,?)", (ord(c), kind, row["dictionaryReading"]))

            if c in TABLE:
                db.execute("INSERT INTO official_joyo_main_table_reading VALUES (?,?,0,?,?,?)",
                           (c, row["readingOrdinal"], kind[3:], row["dictionaryReading"].replace(".", ""),
                            "別，" + row["word"] + "，次"))

    def test_official_examples_still_require_review_and_exact_evidence(self):
        db = self.db
        selected = v.table_examples(db, {}, TABLE_RAW)
        decisions = v.table_decisions(ROOT)
        v.check_priority_review(db, decisions, selected)
        self.assertFalse(WORDS.keys() & selected.keys())
        self.assertEqual(selected["臼"]["word"], "石臼")
        self.assertEqual(selected["詣"]["word"], "参詣")
        self.assertEqual(selected["叙"]["word"], "叙述")
        with patch.object(v, "INHERITED_SHA256", hashlib.sha256(b"{}").hexdigest()):
            self.assertEqual(v.counts({}, selected)[v.TABLE_COUNT], len(TABLE))
        with self.assertRaisesRegex(ValueError, "vacant"):
            v.table_examples(db, {"臼": {}}, TABLE_RAW)
        with self.assertRaisesRegex(ValueError, "digest"):
            v.table_examples(db, {}, TABLE_RAW + b" ")
        with patch.object(v, "TABLE_REVIEW_SHA256", "0" * 64), self.assertRaisesRegex(ValueError, "digest"):
            v.table_decisions(ROOT)
        for change in ({"storyRevision": "old"}, {"sense": 0}, {"binding": "old"}, {"readingOrdinal": 99}):
            with patch.dict(decisions["臼"], change), self.assertRaisesRegex(ValueError, "stale"):
                v.check_priority_review(db, decisions, selected)
        with self.assertRaisesRegex(ValueError, "occur together"):
            v.verification_inputs(db, {v.TABLE_COUNT: len(TABLE)})

    def test_official_exception_only_for_listed_reading_and_complete_spelling(self):
        db = self.db
        item = TABLE["煎"] | {"globalRank": None, "novelRank": None}
        self.assertEqual(item["word"], "煎る")
        with self.assertRaisesRegex(ValueError, "evidence"):
            v.check_reader_word(db, "煎", item, cohort="joyo")
        v.check_reader_word(db, "煎", item, cohort="joyo", table=True)
        for field in ("reading_ordinal=99", "character_literal='他'", "is_indented=1",
                      "reading_kind='on'", "character_reading='にる'", "example_text='煎る前'"):
            with self.subTest(field=field):
                db.execute("SAVEPOINT bad_table")
                try:
                    db.execute("UPDATE official_joyo_main_table_reading SET " + field)
                    with self.assertRaisesRegex(ValueError, "exact"):
                        v.check_reader_word(db, "煎", item, cohort="joyo", table=True)
                finally:
                    db.execute("ROLLBACK TO bad_table")
                    db.execute("RELEASE bad_table")

    def test_exact_words_senses_approvals_and_counts(self):
        selected = v.priority_examples(self.db, {}, RAW)
        decisions = json.loads(build.DECISIONS.read_bytes())
        candidates = json.loads(build.SELECTION.read_bytes())["candidates"]
        reviewed = v.reviewed_rows(candidates, decisions)
        v.check_priority_review(self.db, reviewed, WORDS)
        row = next(iter(reviewed.values()))
        for change in ({"storyRevision": "wrong"}, {"binding": "wrong"}, {"sense": 0}):
            with patch.dict(row, change), self.assertRaisesRegex(ValueError, "stale"):
                v.check_priority_review(self.db, reviewed, WORDS)
        with self.assertRaisesRegex(ValueError, "approved set"):
            v.check_priority_review(self.db, reviewed, {})
        self.assertEqual(selected.keys(), reviewed.keys())
        self.assertEqual(decisions["proposed"], len(selected) + len(decisions["withheld"]))
        self.assertFalse(selected.keys() & set(decisions["withheld"]))
        for c, row in selected.items():
            review = decisions["approved"][c]
            for key in ("binding", "entryID", "sense", "word", "reading", "cohort", "dictionaryReading",
                        "soundLesson", "factRow"):
                self.assertEqual(review[key], row[key], c)
            scene = yamlio.load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")
            self.assertEqual(scene["revision"], review["storyRevision"], c)
            self.assertNotEqual(scene["author"]["name"], review["reviewer"], c)
            self.assertTrue(review["rationale"].strip())
        self.assertNotIn("楓", selected)  # Sweetgum is a different sense.
        self.assertNotIn("仔", selected)  # 仔細 does not illustrate animal offspring.
        with patch.object(v, "INHERITED_SHA256", hashlib.sha256(b"{}").hexdigest()):
            counts = v.counts({}, selected)
        self.assertEqual(counts[v.PRIORITY_COUNT], len(selected))
        for cohort, key in (("joyo", "joyoCardVocabularyAdditions"), ("frequent-non-joyo", v.NONJOYO_COUNT)):
            self.assertEqual(counts[key], sum(item["cohort"] == cohort for item in selected.values()))

    def test_current_sound_selections_and_vocabulary_agree_before_release(self):
        # The screening SQLite predates some lessons. Read the proposed selections
        # as well, so a new lesson cannot slip past the PR gate on a stale card.
        refs = {r["id"]: r for r in yamlio.load(ROOT / "sources/registry.yaml")["references"]}
        lessons = {}
        for selection in load_compact_component_selections(ROOT):
            path = ROOT / "content/teaching" / (selection["claim"] + ".yaml")
            claim = yamlio.load(path)
            if (claim["kind"] != "modern-japanese-sound" or claim["status"] != "approved"
                    or claim["revision"] != selection["revision"]
                    or claim["localizedRevision"] != selection["textRevision"]):
                continue
            c = chr(int(claim["subject"]["structure"].removeprefix("kv-"), 16))
            example = parse_reading_example_evidence(claim, refs, path, occurrence_literal=c)
            pair = dict(word=example["word"], reading=example["word_reading"], kanjiReading=example["target_reading"])
            relation = dict(defaultReading=v.katakana(pair["kanjiReading"]), usefulExamples=[pair])
            card = lessons.setdefault(c, dict(character=c, components=[]))
            card["components"].append(dict(roles=["Sound"], readingRelationship=relation))
        for asset in (v.PRIORITY_ASSET, v.TABLE_ASSET, v.READER_ASSET, v.NONJOYO_ASSET):
            words = json.loads((ROOT / "data/learner" / asset).read_bytes())["characters"]
            for c in sorted(lessons.keys() & words.keys()):
                with self.subTest(asset=asset, character=c):
                    v.example(lessons[c], words[c])
        with self.assertRaisesRegex(ValueError, "new sound lesson requires review for 狗"):
            v.example(lessons["狗"], dict(word="狗", reading="いぬ", targetReading="いぬ", soundLesson=False))
        self.assertEqual(v.example(lessons["狗"], dict(word="走狗", reading="そうく", targetReading="く",
                                                      soundLesson=True)), dict(word="走狗", reading="そうく"))

    def test_ranked_choices_require_exact_screening_and_review(self):
        candidates = json.loads(build.SELECTION.read_bytes())["candidates"]
        review = json.loads(build.DECISIONS.read_bytes())
        ranked = review["rankedCharacters"]
        c = ranked[0]
        coverage = build.SELECTION.parent
        report = json.loads((coverage / v.GAP_REPORT).read_bytes())
        outside = next(key for key, r in report["characters"].items() if r["reason"] == "outsideRankLimit")
        missing = next(key for key, r in report["characters"].items() if r["reason"] == "noPair")
        for invalid in (c, None, [1], [c + c], [c, c], [outside], [missing], ["x"]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                v.ranked_candidates(invalid, coverage)
        with patch.object(v, "GAP_DIGEST", "0" * 64), self.assertRaisesRegex(ValueError, "digest"):
            v.reviewed_rows(candidates, review)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            v.reviewed_rows(candidates | {c: {}}, review)
        with patch.dict(review["approved"], {}, clear=True), self.assertRaisesRegex(ValueError, "unreviewed"):
            v.reviewed_rows(candidates, review)
        row = review["approved"][c]
        for change in ({"binding": "stale"}, {"sense": float(row["sense"])},
                       {"soundLesson": int(row["soundLesson"])}, {"entryID": row["entryID"] + 1}):
            with patch.dict(row, change), self.assertRaisesRegex(ValueError, "unreviewed"):
                v.reviewed_rows(candidates, review)

    def test_sense_review_keeps_alternatives_and_excludes_unselected_entries(self):
        candidates = json.loads(build.SELECTION.read_bytes())["candidates"]
        review = json.loads(build.DECISIONS.read_bytes())
        path = build.SELECTION.parent / v.SENSE_REVIEW
        report = json.loads(path.read_bytes())
        rows = report["characters"]
        self.assertEqual(len(rows), 327)
        self.assertEqual(sum(len(row["locators"]) for row in rows.values()), 663)
        self.assertEqual(set(report["superseded"]), {"徐"})
        self.assertEqual(candidates["徐"]["word"], "徐行")
        self.assertEqual(WORDS["徐"]["word"], "徐々に")
        self.assertEqual(WORDS["又"]["sense"], 4)
        self.assertNotIn("油", WORDS)
        self.assertNotIn("仔", WORDS)
        for c, item in rows.items():
            self.assertTrue(item["reviewer"].strip() and item["rationale"].strip())
            self.assertTrue(item["locators"])
            if item["choice"] is None:
                self.assertNotIn(c, WORDS)
                self.assertNotIn("selected", item)
                continue
            word = WORDS[c]
            self.assertEqual(item["locators"][item["choice"]],
                             [word["factRow"], word["entryID"], word["sense"]])
        with patch.object(v, "SENSE_DIGEST", "0" * 64), self.assertRaisesRegex(ValueError, "digest"):
            v.reviewed_rows(candidates, review)
        with patch.dict(review, {"senseReview": "../other.json"}), self.assertRaisesRegex(ValueError, "unknown"):
            v.reviewed_rows(candidates, review)
        for change in ({"reviewer": "other"}, {"binding": "old"}, {"storyRevision": "old"},
                       {"sense": 1}, {"word": "別"}):
            with patch.dict(review["approved"]["又"], change), self.assertRaisesRegex(ValueError, "unreviewed"):
                v.reviewed_rows(candidates, review)
        with patch.dict(review["approved"], {"油": {}}), self.assertRaisesRegex(ValueError, "unexpected"):
            v.reviewed_rows(candidates, review)

    def test_replay_rejects_unreviewed_sense_and_incomplete_coverage(self):
        candidates = json.loads(build.SELECTION.read_bytes())["candidates"]
        review = json.loads(build.DECISIONS.read_bytes())
        row = next(iter(review["approved"].values()))
        for change in ({"sense": row["sense"] + 1}, {"rationale": ""}, {"reviewer": " "}):
            with patch.dict(row, change), self.assertRaisesRegex(ValueError, "unreviewed"):
                v.reviewed_rows(candidates, review)
        with patch.dict(review, {"withheld": {}}), self.assertRaisesRegex(ValueError, "incomplete"):
            v.reviewed_rows(candidates, review)

    def test_sound_lesson_requires_the_exact_useful_example(self):
        c, row = next((c, r) for c, r in WORDS.items() if r["soundLesson"])
        pair = dict(word=row["word"], reading=row["reading"])
        useful = pair | {"kanjiReading": row["targetReading"]}
        rel = dict(defaultReading=v.katakana(row["targetReading"]), usefulExamples=[useful])
        record = dict(character=c, components=[dict(roles=["Sound"], readingRelationship=rel)])
        self.assertEqual(v.example(record, row), pair)
        for change in ({"defaultReading": None}, {"usefulExamples": [useful | {"kanjiReading": "ず"}]},
                       {"usefulExamples": []}):
            with patch.dict(rel, change), self.assertRaises(ValueError):
                v.example(record, row)
        with patch.object(build, "card_records", return_value=[(c, record)]):
            with self.assertRaisesRegex(ValueError, "installed"):
                build.check_cards(self.db, {c: row}, installed=True)
            record["example"] = pair
            build.check_cards(self.db, {c: row}, installed=True)

    def test_counts_include_earlier_and_new_nonjoyo_words(self):
        db = self.db
        db.execute("SAVEPOINT counts")
        self.addCleanup(db.execute, "ROLLBACK TO counts")
        db.executemany("INSERT INTO asset VALUES (?,?)", [(name, b"test") for name in (
            v.ASSET, v.MATCH_ASSET, v.CONTEXT_ASSET, v.READING_ASSET, v.NONJOYO_ASSET, v.READER_ASSET, v.RECALL_ASSET)])
        db.execute("INSERT INTO asset VALUES (?,?)", (v.PRIORITY_ASSET, RAW))
        earlier = {"嬉": {"cohort": "frequent-non-joyo"}}
        combined = v.priority_examples(db, earlier, RAW)
        total = 1 + sum(it["cohort"] == "frequent-non-joyo" for it in WORDS.values())
        meta = dict.fromkeys(v.COUNT_FIELDS, 0) | {
            v.RECALL_COUNT: 0, v.NONJOYO_COUNT: total, v.PRIORITY_COUNT: len(WORDS)}
        with (patch.object(v, "combined", return_value={}), patch.object(v, "match_examples", return_value={}),
              patch.object(v, "nonjoyo_examples", return_value=earlier),
              patch.object(v, "recall_examples", return_value=earlier)):
            self.assertEqual(v.verification_inputs(db, meta), combined)
            db.execute("INSERT INTO asset VALUES (?,?)", (v.TABLE_ASSET, TABLE_RAW))
            with self.assertRaisesRegex(ValueError, "occur together"):
                v.verification_inputs(db, meta)
            meta[v.TABLE_COUNT] = len(TABLE)
            self.assertEqual(v.verification_inputs(db, meta), v.table_examples(db, combined, TABLE_RAW))
            with self.assertRaisesRegex(ValueError, "count"):
                v.verification_inputs(db, meta | {v.TABLE_COUNT: True})
            for change in ({v.PRIORITY_COUNT: True}, {v.PRIORITY_COUNT: len(WORDS) - 1}, {v.NONJOYO_COUNT: 1}):
                with self.assertRaisesRegex(ValueError, "count"):
                    v.verification_inputs(db, meta | change)

    def test_missing_evidence_stale_scene_and_cohort_drift(self):
        with self.assertRaisesRegex(ValueError, "vacant"):
            v.priority_examples(self.db, {next(iter(WORDS)): {}}, RAW)
        with self.assertRaisesRegex(ValueError, "digest"):
            v.priority_examples(self.db, {}, RAW + b" ")
        for sql in ("UPDATE source SET sha256='wrong'", "UPDATE story SET text_revision='wrong'",
                    "UPDATE kanjidic_reading SET kind='nanori'",
                    "UPDATE learner_priority_character SET cohort_position=1001 WHERE cohort='frequent-non-joyo'",
                    "UPDATE learner_priority_character SET cohort_position=2137 WHERE cohort='joyo'",
                    "UPDATE learner_priority_character SET cohort='joyo'"):
            with self.subTest(sql=sql):
                self.db.execute("SAVEPOINT before_edit")
                self.db.execute(sql)
                with self.assertRaises(ValueError):
                    v.priority_examples(self.db, {}, RAW)
                self.db.execute("ROLLBACK TO before_edit")
                self.db.execute("RELEASE before_edit")

    def test_verifier_requires_counts_evidence_and_preceding_overlays(self):
        with self.assertRaisesRegex(ValueError, "occur together"):
            v.verification_inputs(self.db, {v.PRIORITY_COUNT: len(WORDS)})
        self.db.execute("SAVEPOINT overlay")
        self.addCleanup(self.db.execute, "ROLLBACK TO overlay")
        self.db.execute("INSERT INTO asset VALUES (?,?)", (v.PRIORITY_ASSET, RAW))
        self.db.execute("INSERT INTO asset VALUES (?,?)", (v.ASSET, b"test"))
        with self.assertRaisesRegex(ValueError, "occur together"):
            v.verification_inputs(self.db, {})
        with patch.object(v, "combined", return_value={}):
            with self.assertRaisesRegex(ValueError, "previous vocabulary"):
                v.verification_inputs(self.db, dict.fromkeys(v.COUNT_FIELDS, 0) | {v.PRIORITY_COUNT: len(WORDS)})
