import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from kanjidb.learner_metadata import (
    _normalize_svg_path, _reviewed_radical_art, radical_display_overrides, radical_forms,
    reading_frequency, release_metadata, sample_frequency,
)
from kanjidb.yamlio import load
from scripts.build_compound_reading_usage import can_geminate


ROOT = Path(__file__).resolve().parents[1]


class LearnerMetadataTests(unittest.TestCase):
    def test_relative_historical_paths_normalize_to_exact_absolute_geometry(self):
        self.assertEqual(
            _normalize_svg_path("m 1 2 c 3 4 5 6 7 8 l -2 1 z"),
            "M 1 2 C 4 6 6 8 8 10 L 6 11 Z",
        )
        with self.assertRaises(ValueError):
            _normalize_svg_path("M 0 0 A 10 10 0 0 1 20 20")

    def test_modern_levels_keep_unassigned_characters_empty(self):
        data = json.loads(release_metadata(ROOT, {"上", "洛", "決"}))
        self.assertEqual(data["jlptLevels"], {"上": 5, "決": 3})
        water = data["radicalDetails"]["85"]
        self.assertEqual(water, [
            {"glyph": "水", "reading": "みず", "meaning": "water",
             "meaningReferences": ["kanji-alive-radicals-csv"]},
            {"glyph": "氵", "reading": "さんずい", "displayName": "三水",
             "displayNameReferences": ["kotobank-sanzui", "kanjipedia-water-radical"],
             "positionKind": "left", "positionExample": "決",
             "positionReferences": ["kotobank-sanzui", "kanjipedia-water-radical"]},
            {"glyph": "氺", "reading": "したみず", "displayName": "下水",
             "displayNameReferences": ["kotobank-shitamizu", "kanjipedia-water-radical"],
             "positionKind": "bottom", "positionExample": "泰",
             "positionReferences": ["jitenon-shitamizu", "kanjipedia-water-radical"]},
        ])

    def test_all_radicals_and_distinct_variant_positions(self):
        radicals = json.loads(release_metadata(ROOT, set()))["radicalDetails"]
        self.assertEqual(set(radicals), {str(number) for number in range(1, 215)})
        for forms in radicals.values():
            self.assertTrue(forms[0]["meaning"])
            self.assertEqual(len(forms), len({form["glyph"] for form in forms}))
        self.assertEqual(radicals["174"][0]["glyph"], "青")
        self.assertEqual(radicals["174"][0]["canonicalGlyph"], "靑")
        self.assertIn("靑", {form["glyph"] for form in radicals["174"]})
        self.assertEqual(radicals["178"][0]["glyph"], "韋")
        yokome, = (form for form in radicals["109"] if form["glyph"] == "\ue759")
        self.assertEqual(yokome["displayNameReferences"], ["kanji-alive-yokome-eye-row", "kotobank-yokome"])
        forms = json.loads(release_metadata(ROOT, set()))["radicalForms"]
        for number in radicals:
            self.assertEqual(
                [(form["glyph"], form["reading"]) for form in radicals[number]],
                [(form["glyph"], form["reading"]) for form in forms[number]],
                number,
            )

        for number, glyph, placement in (
            ("9", "⺅", "left"), ("9", "𠆢", "top"),
            ("140", "⺾", "top"), ("163", "⻏", "right"), ("170", "⻖", "left"),
        ):
            form, = (form for form in radicals[number] if form["glyph"] == glyph)
            self.assertEqual(form["positionKind"], placement)
        hand, = (form for form in radicals["64"] if form["reading"] == "てへん")
        self.assertEqual(hand["displayName"], "手偏")

    def test_display_overrides_reject_extra_fields_and_unbound_positions(self):
        base = {
            "radicalNumber": 163, "glyph": "⻏", "displayName": "大里",
            "displayNameReferences": ["right-radical"],
        }
        for change, error in (
            ({"reading": "さんずい"}, "unknown field.*reading"),
            ({"radicalNumber": True}, "expected an integer"),
            ({"displayName": ["大里"]}, "nonempty string"),
            ({"displayNameReferences": [["right-radical"]]}, "unique IDs"),
            ({"displayNameReferences": ["right-radical", "right-radical"]}, "unique IDs"),
            ({"positionExample": "都"}, "require positionKind"),
            ({"positionReferences": ["right-radical"]}, "require positionKind"),
            ({"positionKind": "right", "positionExample": "東京都"}, "one Unicode scalar"),
            ({"positionKind": "right"}, "positionReferences.*unique IDs"),
        ):
            document = {"version": 1, "forms": [base | change]}
            with self.subTest(change=change), patch("kanjidb.learner_metadata.yamlio.load", return_value=document):
                with self.assertRaisesRegex(ValueError, error):
                    radical_display_overrides(ROOT, references={"right-radical"})

    def test_radical_art_review_rejects_changed_asset_or_reference_snapshot(self):
        manifest_path = ROOT / "assets/assets.yaml"
        manifest = load(manifest_path)
        references = {item["id"]: item for item in load(ROOT / "sources/registry.yaml")["references"]}
        for field, value in (("revision", "superseded"), ("snapshotHash", "0" * 64)):
            ref = "commons-u5ddd-oracle-sinica-description"
            changed_references = references | {ref: references[ref] | {field: value}}
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "does not match.*snapshots"):
                _reviewed_radical_art(ROOT, changed_references)

        changed_manifest = deepcopy(manifest)
        asset = next(item for item in changed_manifest["items"] if item["id"] == "commons-u5ddd-oracle-sinica-svg")
        asset["sha256"] = "0" * 64
        binary = asset["mediaReference"]
        changed_references = references | {binary: references[binary] | {"snapshotHash": asset["sha256"]}}
        with patch("kanjidb.learner_metadata.yamlio.load",
                   side_effect=lambda path: changed_manifest if path == manifest_path else load(path)):
            with self.assertRaisesRegex(ValueError, "does not match.*snapshots"):
                _reviewed_radical_art(ROOT, changed_references)


    def test_radical_family_index_covers_all_214_and_preserves_exact_membership(self):
        characters = {"竜", "龍", "亀", "龜", "歯", "齒", "斉", "齊", "麦", "麥"}
        forms = radical_forms(ROOT, dictionary_characters=characters)
        self.assertEqual(set(forms), {str(number) for number in range(1, 215)})

        def example_numbers(character):
            return {
                number for number, entries in forms.items()
                if any(item["glyph"] == character for item in entries[0].get("examples", []))
            }

        for character, expected in {
            "竜": "117", "龍": "212", "亀": "5", "龜": "213",
            "歯": "77", "齒": "211", "斉": "67", "齊": "210",
            "麦": "199", "麥": "199",
        }.items():
            with self.subTest(character=character):
                self.assertEqual(example_numbers(character), {expected})

        self.assertEqual(forms["92"][0]["glyph"], "牙")
        self.assertEqual(forms["214"][0]["glyph"], "龠")

    def test_only_visually_reviewed_radical_art_enters_learner_metadata(self):
        forms = radical_forms(ROOT)
        history = {
            item["assetID"]: item
            for entries in forms.values()
            for entry in entries
            for item in entry.get("historicalForms", [])
        }
        expected_new = {
            "commons-u5200-oracle-sinica-svg", "commons-u53e3-oracle-sinica-svg",
            "commons-u571f-oracle-sinica-svg", "commons-u5927-oracle-sinica-svg",
            "commons-u5973-oracle-sinica-svg", "commons-u725b-oracle-sinica-svg",
            "commons-u7530-oracle-sinica-svg", "commons-u77e2-oracle-sinica-svg",
            "commons-u7f8a-oracle-sinica-svg", "commons-u81ea-oracle-sinica-svg",
            "commons-u8eab-oracle-sinica-svg", "commons-u9b5a-oracle-sinica-svg",
        }
        self.assertTrue(expected_new <= history.keys())
        self.assertEqual(
            {"commons-u4eba-oracle-sinica-svg", "commons-u7389-oracle-sinica-svg",
             "commons-u9577-oracle-sinica-svg", "commons-u96e8-oracle-sinica-svg"} & history.keys(),
            set(),
        )
        for asset_id in expected_new:
            with self.subTest(asset_id=asset_id):
                self.assertEqual(history[asset_id]["status"], "approved")
                self.assertTrue(history[asset_id]["paths"][0].startswith("M "))
                self.assertEqual(history[asset_id]["license"], "Public-Domain")
    def test_radical_47_uses_verified_japanese_name_and_explicit_history_link(self):
        data = json.loads(release_metadata(ROOT, {"川", "州"}))
        radical = next(item for item in data["radicalForms"]["47"] if item["glyph"] == "川")
        self.assertEqual(radical["glyph"], "川")
        self.assertEqual(radical["reading"], "かわ")
        self.assertEqual(radical["displayName"], "かわ")
        self.assertEqual(radical["displayNameReferences"], ["shoken-kawa-radical"])
        self.assertEqual(radical["canonicalGlyph"], "巛")
        self.assertEqual(radical["searchAliases"], ["巛", "⼮"])
        self.assertEqual(radical["readingAliases"], [{"reading": "さんぼんがわ", "status": "candidate"}])
        self.assertEqual(radical["readingEvidence"], ["reading-example-u5ddd-donor-v26"])
        self.assertEqual({item["glyph"] for item in radical["examples"]}, {"川", "州"})
        form, = radical["historicalForms"]
        self.assertEqual(form["kind"], "historical-transcription")
        self.assertEqual(form["status"], "approved")
        self.assertEqual(form["assetID"], "commons-u5ddd-oracle-sinica-svg")
        self.assertIn("43.E993", form["caption"])
        self.assertEqual(form["sourceSHA256"], "ab53b9ee5d21822499b9f516f7c70f5825b2271304b5b5a6069c9b8976f5cd66")
        self.assertEqual(form["license"], "Public-Domain")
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

    def test_decoded_art_metadata_only_approves_explicitly_included_art(self):
        data = json.loads(release_metadata(ROOT, {"川"}))
        history = {
            form["assetID"]: form
            for entries in data["radicalForms"].values()
            for entry in entries
            for form in entry.get("historicalForms", [])
        }
        self.assertEqual(history["commons-u5ddd-oracle-sinica-svg"]["status"], "approved")
        self.assertNotIn("commons-u4eba-oracle-sinica-svg", history)
        for entries in data["radicalForms"].values():
            for entry in entries:
                self.assertNotIn("historicalFormCandidates", entry)
        for form in history.values():
            self.assertEqual(form["status"], "approved")
            self.assertIn("viewBox", form)
            self.assertTrue(form["paths"])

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
