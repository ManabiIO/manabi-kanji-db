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
        self.assertEqual(water, [
            {"glyph": "氵", "reading": "さんずい"},
            {"glyph": "氺", "reading": "したみず"},
        ])

    def test_radical_47_uses_verified_japanese_name_and_explicit_history_link(self):
        data = json.loads(release_metadata(ROOT, {"川", "州"}))
        radical, = data["radicalForms"]["47"]
        self.assertEqual(radical["glyph"], "川")
        self.assertEqual(radical["reading"], "かわ")
        self.assertEqual(radical["displayName"], "かわ")
        self.assertEqual(radical["searchAliases"], ["巛", "⼮"])
        self.assertEqual(radical["readingEvidence"], ["reading-example-u5ddd-donor-v26"])
        form, = radical["historicalForms"]
        self.assertEqual(form["kind"], "historical-transcription")
        self.assertEqual(form["assetID"], "commons-u5ddd-oracle-sinica-svg")
        self.assertIn("43.E993", form["caption"])
        self.assertEqual(form["sourceSHA256"], "ab53b9ee5d21822499b9f516f7c70f5825b2271304b5b5a6069c9b8976f5cd66")
        self.assertEqual(form["license"], "Public domain")
        self.assertEqual(form["viewBox"], [0, 0, 300, 300])
        self.assertEqual(len(form["paths"]), 1)
        self.assertTrue(form["paths"][0].startswith("M"))
        connection, = radical["relatedCharacters"]
        self.assertEqual(connection["literal"], "州")
        self.assertEqual(connection["relation"], "historical-context")
        self.assertIn("not a claim that 川 is a semantic component", connection["rationale"])
        self.assertEqual(connection["claimEvidence"], [
            "donor-6e876288beac94d62e8eb88f", "donor-6fa2924aa1648c65690a8915",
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
