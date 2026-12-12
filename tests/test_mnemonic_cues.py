import unittest

from scripts.audit_mnemonic_cues import describe_card, summarize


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
