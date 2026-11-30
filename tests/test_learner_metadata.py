import json
import unittest
from pathlib import Path

from kanjidb.learner_metadata import reading_frequency, release_metadata, sample_frequency
from scripts.build_compound_reading_usage import can_geminate


ROOT = Path(__file__).resolve().parents[1]


class LearnerMetadataTests(unittest.TestCase):
    def test_modern_levels_keep_unassigned_characters_empty(self):
        data = json.loads(release_metadata(ROOT, {"上", "洛", "決"}))
        self.assertEqual(data["jlptLevels"], {"上": 5, "決": 3})
        water = data["radicalForms"]["85"]
        forms_by_glyph = {entry["glyph"]: entry for entry in water}
        self.assertEqual(forms_by_glyph["氵"], {"glyph": "氵", "reading": "さんずい"})
        self.assertEqual(forms_by_glyph["氺"], {"glyph": "氺", "reading": "したみず"})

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
        self.assertEqual(usage["exampleSurfaceForms"], ["ケツ", "ケッ"])
        self.assertNotIn("洛", data["compoundReadingUsage"])

    def test_cross_corpus_data_keeps_only_supported_options(self):
        data = json.loads(release_metadata(ROOT, {"快", "洛"}))
        fast, = data["compoundReadingUsage"]["快"]
        self.assertEqual(fast["reading"], "カイ")
        self.assertEqual(fast["frequency"], "almostAlways")
        self.assertEqual(fast["examples"][0]["word"], "不快")
        self.assertNotIn("洛", data["compoundReadingUsage"])

    def test_gemination_requires_the_observed_consonant_environment(self):
        self.assertTrue(can_geminate("けつ", "けっ", "てい"))
        self.assertTrue(can_geminate("がく", "がっ", "こう"))
        self.assertFalse(can_geminate("けつ", "けっ", "い"))
        self.assertFalse(can_geminate("がく", "がっ", "さい"))

    def test_sample_rejects_impossible_counts(self):
        with self.assertRaises(ValueError):
            sample_frequency({"candidateCount": 30, "alignedCount": 28, "forms": {"ケツ": 30}}, "ケツ")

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
