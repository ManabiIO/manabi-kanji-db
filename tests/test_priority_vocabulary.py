"""Negative checks for proposed examples. Candidate data never enter the published asset set."""
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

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
