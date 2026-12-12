"""Regression checks for the English mnemonic corpus screen."""
import unittest

from scripts.audit_mnemonic_corpus import EDITION, check_row, check_scene, summarize, target_info
from scripts.audit_mnemonic_cues import describe_card
from scripts.import_story_seed import KANJIDIC_SHA256, source_selector


class CorpusScreenTests(unittest.TestCase):
    def setUp(self):
        self.record = {
            "character": "林", "memoryAid": "Two trees.",
            "groups": [
                {"id": "l", "attributes": {"element": "木"}, "strokes": [0, 1, 2, 3]},
                {"id": "r", "attributes": {"element": "木"}, "strokes": [4, 5, 6, 7]},
            ],
            "strokes": [{"id": str(i)} for i in range(8)],
            "components": [{"groups": ["l"], "roles": ["Meaning"], "label": "wood"},
                           {"groups": ["r"], "roles": ["Sound"], "label": "リン"},
                           {"roles": ["Meaning"], "label": "unbound"}],
        }
        self.card = describe_card(self.record, [("l", "木", ""), ("r", "木", "")],
                                  [("tree", "tree"), ("tree", "tree")])
        self.card["target"] = {"source": EDITION}

    def test_repeated_forms_must_have_independent_strokes(self):
        check_scene(self.card, self.record, set())
        self.record["groups"][1]["strokes"][0] = 3
        with self.assertRaisesRegex(ValueError, "overlapping"):
            check_scene(self.card, self.record, set())

    def test_split_component_and_different_form_are_rejected(self):
        for attrs in ({"element": "木", "part": "1"}, {"element": "本"}):
            with self.subTest(attrs=attrs), self.assertRaisesRegex(ValueError, "wrong or split"):
                self.record["groups"][0]["attributes"] = attrs
                check_scene(self.card, self.record, set())

    def test_compare_visible_cues_only_to_the_same_groups_meaning(self):
        left, right = self.card["cues"]
        self.assertEqual((left["label"], left["meaningLabel"]), ("tree", "wood"))
        self.assertNotIn("meaningLabel", right)
        report = summarize([self.card])
        self.assertEqual(report["withMatchingGroupMeaning"], 1)
        self.assertEqual((report["distinctLabels"], report["cues"]), (1, 2))

    def test_small_boundaries_are_review_flags(self):
        self.assertEqual(summarize([self.card | {"boundStrokes": 2}])["belowQuarter"], [])
        self.assertEqual(summarize([self.card | {"boundStrokes": 1}])["belowQuarter"], ["林"])

    def test_screen_text_without_hiding_the_answer_inside_a_word(self):
        seen = set()
        check_scene(self.card, self.record, seen)
        for text in ("The 森林 sign.", "  TWO    trees.", ""):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "scene"):
                check_scene(self.card | {"story": text}, self.record, seen)

    def test_do_not_assign_a_later_gloss_to_an_old_reference(self):
        sources = {"current": (EDITION, KANJIDIC_SHA256), "previous": ("kanjidic2-2026-331", "earlier")}
        meanings = {"林": [[(1, 1, "grove")]]}
        selector = source_selector("林", 1, 1)
        self.assertEqual(target_info("林", "current", selector, sources, meanings)["meaning"], "grove")
        self.assertNotIn("meaning", target_info("林", "previous", selector, sources, meanings))
        with self.assertRaisesRegex(ValueError, "meaning"):
            target_info("林", "current", source_selector("森", 1, 1), sources, meanings)

    def test_preserve_grouped_ruby_and_okurigana(self):
        check_row({"furigana": [{"ruby": "今日", "rt": "きょう"}]}, ("今日", "きょう"))
        row = {"furigana": [{"ruby": "鳴", "rt": "な"}, {"ruby": "く"}]}
        check_row(row, ("鳴く", "なく"))
        for pair in (("鳴る", "なく"), ("鳴く", "なる")):
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, "furigana"):
                check_row(row, pair)
