from __future__ import annotations

import unittest
from pathlib import Path

from kanjidb.validation import ValidationError, validate_claim


class EvidenceFieldTests(unittest.TestCase):
    def setUp(self) -> None:
        self.path = Path("claim.yaml")
        self.refs = {"ref": {}}
        self.claim = {
            "id": "example",
            "kind": "historical-origin",
            "subject": {"type": "character", "literal": "清", "codepoint": "U+6E05"},
            "status": "candidate",
            "revision": "claim-v1",
            "localizedRevision": "text-v1",
            "claimText": "Example text",
            "targetLanguage": "ja",
            "locale": "en",
            "author": {"name": "Author", "type": "human", "recordedAt": "2026-11-28"},
            "license": "CC-BY-SA-4.0",
            "evidence": [{
                "reference": "ref",
                "claimField": "claimText",
                "supportType": "example",
                "selector": "selector",
            }],
            "review": {"state": "pending"},
        }

    def use_story(self) -> None:
        self.claim["kind"] = "mnemonic"
        self.claim["story"] = {
            "locale": "en",
            "originality": "original",
            "targetReference": "ref",
            "targetSelector": "selector",
            "occurrences": [
                {
                    "structure": "structure", "occurrence": "g1", "labelClaim": "label-water",
                    "authoredForm": "氵", "crosswalk": None,
                },
                {
                    "structure": "structure", "occurrence": "g2", "labelClaim": "label-blue",
                    "authoredForm": "青", "crosswalk": None,
                },
            ],
            "fiction": True,
            "textRevision": "text-v1",
        }

    def validate_target(self, target: object) -> None:
        self.claim["evidence"][0]["claimField"] = target
        validate_claim(self.claim, self.path, self.refs)

    def assert_invalid_target(self, target: object) -> None:
        with self.assertRaisesRegex(
            ValidationError, r"evidence\[0\]\.claimField: unsupported evidence target"
        ):
            self.validate_target(target)

    def test_evidence_must_point_to_a_supported_field(self) -> None:
        for target in ("claimText", "subject"):
            with self.subTest(target=target):
                self.validate_target(target)
        for target in ("claimTxt", "author.name", "review.rationale", {"claimText": True}):
            with self.subTest(target=target):
                self.assert_invalid_target(target)

    def test_occurrence_target_requires_an_occurrence_subject(self) -> None:
        self.assert_invalid_target("subject.occurrence")
        self.claim["kind"] = "modern-japanese-sound"
        self.claim["subject"] = {"type": "occurrence", "structure": "structure", "occurrence": "g2"}
        self.validate_target("subject.occurrence")

    def test_story_targets_require_a_mnemonic(self) -> None:
        self.use_story()
        self.claim["kind"] = "historical-origin"
        for target in ("story.targetReference", "story.occurrences[0]"):
            with self.subTest(target=target):
                self.assert_invalid_target(target)

    def test_story_target_requires_an_existing_zero_based_index(self) -> None:
        self.use_story()
        for target in ("story.targetReference", "story.occurrences[0]", "story.occurrences[1]"):
            with self.subTest(target=target):
                self.validate_target(target)
        for target in (
            "story.occurrences[2]", "story.occurrences[-1]", "story.occurrences[00]",
            "story.occurrences[0].labelClaim", "story.occurrences[0]\n",
        ):
            with self.subTest(target=target):
                self.assert_invalid_target(target)
