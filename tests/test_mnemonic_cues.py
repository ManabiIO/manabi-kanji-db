import unittest

from scripts.audit_mnemonic_cues import compare_candidates, describe_card, proposed_card, summarize


class MnemonicCueTests(unittest.TestCase):
    def test_nested_and_repeated_cues_count_each_stroke_once(self):
        record = {"character": "林", "memoryAid": "Two trees.",
                  "groups": [
                      {"id": "both", "attributes": {}, "strokes": [0, 1]},
                      {"id": "left", "attributes": {"position": "left"}, "strokes": [0]},
                      {"id": "right", "attributes": {"position": "right"}, "strokes": [1]},
                  ],
                  "strokes": [{"id": "s1"}, {"id": "s2"}, {"id": "s3"}]}
        card = describe_card(record, [("both", "林", ""), ("left", "木", ""), ("right", "木", "")],
                             [("grove", "grove"), ("tree", "tree"), ("tree", "tree")])
        self.assertEqual(card["boundStrokes"], 2)
        self.assertEqual(card["unboundStrokeIDs"], ["s3"])
        self.assertEqual([c["group"] for c in card["cues"]], ["both", "left", "right"])
        self.assertEqual(summarize([card], form="木", position="left")["storyCount"], 1)
        self.assertEqual(summarize([card], form="林", position="left")["storyCount"], 0)

    def test_order_form_and_label_distinguish_sequences(self):
        def card(c, *cues):
            return {"character": c, "cues": list(cues), "boundStrokes": 1, "totalStrokes": 2}

        tree = {"form": "木", "labelClaim": "tree", "position": "left"}
        sun = {"form": "日", "labelClaim": "sun", "position": "right"}
        cards = [card("東", tree, sun), card("杲", sun, tree), card("林", tree, tree),
                 card("木", tree), card("本", tree), card("末", tree | {"labelClaim": "trunk"}),
                 card("朩", tree | {"form": "朩"})]
        report = summarize(list(reversed(cards)))
        self.assertEqual(report["sharedSequences"], [["木", "本"]])
        self.assertEqual(report["storiesWithSharedCues"], 2)
        self.assertEqual(report["boundStrokes"], 7)
        self.assertEqual(report["totalStrokes"], 14)
        self.assertEqual(report, summarize(cards))

    def test_compare_uses_unchanged_neighbors_and_only_counts_reviewed_strokes(self):
        def card(c, label, strokes):
            return {"character": c, "boundStrokes": strokes, "totalStrokes": 10,
                    "cues": [{"form": "頁", "labelClaim": label}]}

        current = [card("項", "head", 9), card("額", "head", 9), card("類", "page", 10)]
        report = compare_candidates(current, {"項": card("項", "other", 10)})
        self.assertEqual(report["current"], {"boundStrokes": 9, "sharedWithAnotherStory": ["項"]})
        self.assertEqual(report["proposed"], {"boundStrokes": 10, "sharedWithAnotherStory": []})
        self.assertEqual(report["totalStrokes"], 10)
        self.assertEqual(report["characters"][0]["current"], current[0])
        self.assertEqual(current[0]["cues"][0]["labelClaim"], "head")

    def test_candidate_requires_exact_drawing_and_shows_matching_meaning_only(self):
        record = {"character": "理", "memoryAid": "Approved.",
                  "groups": [{"id": "left", "attributes": {"element": "王"}, "strokes": [0]}],
                  "components": [{"groups": ["right"], "roles": ["Meaning"], "label": "village"},
                                 {"groups": ["left"], "roles": ["Sound"], "label": "オウ"},
                                 {"groups": ["left"], "roles": ["Meaning"], "label": "jade"},
                                 {"groups": ["left"], "roles": ["Sound", "Meaning"], "label": "オウ"}],
                  "strokes": [{"id": "s1"}]}
        claim = {"subject": {"literal": "理"}, "claimText": "Draft.",
                 "evidence": [{"claimField": "story.occurrences[0]", "selector": "left; strokes=s1"}],
                 "story": {"occurrences": [{"occurrence": "left", "authoredForm": "王", "labelClaim": "j"}]}}
        card = proposed_card(record, claim, {"j": "jade"})
        self.assertEqual(card["story"], "Draft.")
        self.assertEqual(record["memoryAid"], "Approved.")
        self.assertEqual(card["cues"][0]["meaningLabel"], "jade")
        with self.assertRaisesRegex(ValueError, "missing visual label"):
            proposed_card(record, claim, {})
        claim["evidence"][0]["selector"] = "left; strokes=s2"
        with self.assertRaisesRegex(ValueError, "drawing"):
            proposed_card(record, claim, {"j": "jade"})
