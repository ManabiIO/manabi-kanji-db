import unittest

from scripts.audit_component_coverage import learner_card_evidence


class LearnerCoverageTests(unittest.TestCase):
    def test_withheld_sound_stays_hidden_alongside_a_fictional_memory_aid(self):
        record = {
            "components": [{"id": "right", "shape": "青", "roles": ["Sound"],
                            "readingRelationship": {"defaultReading": "セイ", "usefulReadings": []}}],
            "memoryAid": "A fictional scene.",
            "formationEvidence": [{"reasons": ["form-mismatch"]}],
        }
        evidence = learner_card_evidence(record)
        self.assertEqual(evidence["usefulSoundParts"], [])
        self.assertTrue(evidence["fictionalMemoryAid"])
        self.assertFalse(evidence["wholeCharacterLesson"])
        self.assertEqual(evidence["formationReviewReasons"], ["form-mismatch"])

    def test_whole_character_lesson_does_not_require_individual_meaning_roles(self):
        record = {"takeaway": {"kind": "formation", "text": "Three strokes represent three."},
                  "components": [{"id": "stroke", "shape": "一", "roles": ["Part"], "label": "one"}]}
        evidence = learner_card_evidence(record)
        self.assertTrue(evidence["wholeCharacterLesson"])
        self.assertEqual(evidence["meaningParts"], [])

    def test_meaning_and_useful_reading_keep_distinct_occurrences(self):
        record = {"components": [
            {"id": "left", "shape": "日", "roles": ["Meaning"], "roleContent": {"Meaning": {"label": "day"}}},
            {"id": "right", "shape": "寺", "roles": ["Sound"], "readingRelationship": {"defaultReading": "ジ"}},
        ]}
        evidence = learner_card_evidence(record)
        self.assertEqual(evidence["meaningParts"], [{"form": "日", "group": "left", "label": "day"}])
        self.assertEqual(evidence["usefulSoundParts"], [{"form": "寺", "group": "right", "readings": ["ジ"]}])
