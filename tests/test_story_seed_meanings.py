from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from import_story_seed import exact_sense, reusable_prior_selector, scoped_story_target, source_selector
from mnemonic_reviews import apply_approved_drafts


class ExactMeaningSelectorTests(unittest.TestCase):
    def test_normalizes_case_and_whitespace_for_full_gloss(self):
        self.assertEqual(exact_sense([[(1, 1, "day of the week")]], " DAY   of THE week "), (1, 1))

    def test_prefers_unique_full_gloss_over_delimited_match(self):
        groups = [[(1, 1, "day; weekday"), (1, 2, "day")]]
        self.assertEqual(exact_sense(groups, "day"), (1, 2))

    def test_accepts_unique_exact_delimited_sense(self):
        groups = [[(1, 1, "account, narrative; personal record")]]
        self.assertEqual(exact_sense(groups, " PERSONAL   RECORD "), (1, 1))

    def test_rejects_ambiguous_delimited_sense(self):
        groups = [[(1, 1, "river; stream"), (2, 1, "brook; river")]]
        with self.assertRaisesRegex(ValueError, r"U\+6C34.*ambiguously matches"):
            exact_sense(groups, "river", literal="水")

    def test_rejects_partial_gloss_and_fraction_fragments_with_actionable_character_error(self):
        groups = [[(1, 1, "road-way")], [(2, 1, "1/60")]]
        for query in ("road", "60"):
            with self.subTest(query=query), self.assertRaisesRegex(
                ValueError, r"U\+9053.*complete English gloss.*comma/semicolon-delimited"
            ):
                exact_sense(groups, query, literal="道")

    def test_scoped_source_must_not_silently_reuse_another_target(self):
        self.assertEqual(scoped_story_target("曜", "day of the week")[1], "ka_data.csv[kanji='曜']/kmeaning")
        with self.assertRaisesRegex(ValueError, "scoped Kanji Alive"):
            scoped_story_target("記", "account")

    def test_rejects_empty_query(self):
        with self.assertRaisesRegex(ValueError, r"U\+9053.*target meaning is empty"):
            exact_sense([[(1, 1, "road-way")]], "  ", literal="道")


class ReceiptReplayTests(unittest.TestCase):
    def test_replay_cannot_mint_approval_or_rewrite_ledger(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sources").mkdir()
            (root / "data").mkdir()
            digest = "a" * 64
            source = {"id": "dictionary", "sha256": digest, "revision": "v1"}
            ref = {"id": "target", "source": "dictionary", "snapshotHash": digest, "revision": "v1"}
            (root / "sources/registry.yaml").write_text(json.dumps({"sources": [source], "references": [ref]}))
            (root / "data/structures.yaml").write_text('{"items": []}')
            ledger = root / "data/reviewed-claim-revisions.yaml"
            original = "version: 1\nrevisions:\n  scene: " + "b" * 64 + "\n"
            ledger.write_text(original)
            text = "A scene with a modified dependency."
            story = {"id": "scene", "kind": "mnemonic", "subject": {"literal": "林"},
                     "claimText": text, "story": {"occurrences": []}, "evidence": [{}]}
            target = {"selector": "grove", "referenceID": "target", "snapshotSHA256": digest}
            receipt = {
                "newSelectedMeaningSource": {"id": "target", "sourceID": "dictionary",
                                             "snapshotSHA256": digest, "revision": "v1"},
                "reviews": [{"decision": "approve", "claimID": "scene", "character": "林",
                             "text": text, "textSHA256": hashlib.sha256(text.encode()).hexdigest(),
                             "cues": [], "target": {**target, "crossCheck": target},
                             "originalAuthor": "A", "authoredAt": "2026-12-01",
                             "reviewer": "B", "reviewedAt": "2026-12-02"}],
            }
            (root / "data/mnemonic-approval-receipt.json").write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, "reviewed fingerprint"):
                apply_approved_drafts(root, [story], {})
            self.assertEqual(ledger.read_text(), original)


class PriorMeaningSelectorTests(unittest.TestCase):
    def test_reuses_unchanged_valid_selector_for_road_way_alias(self):
        selector = source_selector("道", 1, 1)
        prior = [{"literal": "道", "targetCandidate": "road", "selector": selector}]
        self.assertEqual(
            reusable_prior_selector("道", "road", [[(1, 1, "road-way")]], prior), selector,
        )

    def test_reuses_unchanged_valid_selector_for_government_office_alias(self):
        selector = source_selector("府", 1, 3)
        prior = [{"literal": "府", "targetCandidate": "government office", "selector": selector}]
        senses = [[(1, 1, "borough"), (1, 2, "urban prefecture"), (1, 3, "govt office")]]
        self.assertEqual(
            reusable_prior_selector("府", "government office", senses, prior), selector,
        )

    def test_does_not_reuse_when_candidate_changed_or_selector_is_not_in_xml(self):
        prior = [{"literal": "道", "targetCandidate": "road", "selector": source_selector("道", 1, 1)}]
        senses = [[(1, 1, "road-way")]]
        self.assertIsNone(reusable_prior_selector("道", "street", senses, prior))
        invalid = [{"literal": "道", "targetCandidate": "road", "selector": source_selector("道", 1, 2)}]
        self.assertIsNone(reusable_prior_selector("道", "road", senses, invalid))

    def test_does_not_reuse_conflicting_prior_entries(self):
        prior = [
            {"literal": "道", "targetCandidate": "road", "selector": source_selector("道", 1, 1)},
            {"literal": "道", "targetCandidate": "road", "selector": source_selector("道", 1, 2)},
        ]
        self.assertIsNone(reusable_prior_selector("道", "road", [[(1, 1, "road-way")]], prior))

    def test_ignores_prior_entries_for_other_scalars(self):
        prior = [{"literal": "府", "targetCandidate": "road", "selector": source_selector("府", 1, 3)}]
        self.assertIsNone(reusable_prior_selector("道", "road", [[(1, 1, "road-way")]], prior))


if __name__ == "__main__":
    unittest.main()
