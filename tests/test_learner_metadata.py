import json
import unittest
from pathlib import Path

from kanjidb.learner_metadata import reading_frequency, release_metadata


ROOT = Path(__file__).resolve().parents[1]


class LearnerMetadataTests(unittest.TestCase):
    def test_modern_levels_keep_unassigned_characters_empty(self):
        data = json.loads(release_metadata(ROOT, {"上", "洛", "決"}))
        self.assertEqual(data["jlptLevels"], {"上": 5, "決": 3})
        water = data["radicalForms"]["85"]
        self.assertEqual(water, [
            {"glyph": "氵", "reading": "さんずい"},
            {"glyph": "氺", "reading": "したみず"},
        ])

    def test_compound_evidence_contains_both_pronunciations(self):
        data = json.loads(release_metadata(ROOT, {"決", "洛"}))
        usage, = data["compoundReadingUsage"]["決"]
        self.assertEqual(usage["reading"], "ケツ")
        self.assertEqual(usage["forms"], ["ケツ", "ケッ"])
        self.assertEqual(usage["frequency"], "almostAlways")
        self.assertEqual(usage["examples"], [
            {"word": "解決", "reading": "かいけつ"},
            {"word": "決定", "reading": "けってい"},
        ])
        self.assertNotIn("洛", data["compoundReadingUsage"])

    def test_frequency_bands_require_a_well_aligned_sample(self):
        self.assertIsNone(reading_frequency(19, 19, 19))
        self.assertIsNone(reading_frequency(84, 100, 84))
        self.assertIsNone(reading_frequency(0, 100, 100))
        for share, expected in [
            (1, "rarely"),
            (24, "rarely"),
            (25, "sometimes"),
            (65, "often"),
            (85, "usually"),
            (98, "almostAlways"),
        ]:
            with self.subTest(share=share):
                self.assertEqual(reading_frequency(share, 100, 100), expected)
