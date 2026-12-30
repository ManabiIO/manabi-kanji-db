import unittest

from scripts.audit_mnemonic_cues import (
    audit, compare_candidates, competing_cues, describe_card, neighbors, proposed_card, summarize,
)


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

    def test_split_parts_compare_as_one_object_but_remain_selectable(self):
        # Synthetic stroke IDs isolate the group boundaries. The two 木 groups
        # of 束 surround 口 in the drawing and belong to the same tree.
        drawing = {"character": "束", "memoryAid": "A bundle.",
                   "groups": [
                       {"id": "first", "attributes": {"element": "木", "part": "1"}, "strokes": [0]},
                       {"id": "middle", "attributes": {"element": "口"}, "strokes": [1]},
                       {"id": "last", "attributes": {"element": "木", "part": "2",
                                                     "position": "bottom"}, "strokes": [2, 3]}],
                   "strokes": [{"id": str(i)} for i in range(4)]}
        tree, mouth = ("tree", "tree"), ("mouth", "mouth")
        split = describe_card(drawing, [("first", "木", ""), ("middle", "口", ""), ("last", "木", "")],
                              [tree, mouth, tree])
        whole = dict(split, character="杏", cues=[{"form": "木", "labelClaim": "tree", "label": "tree"},
                                                split["cues"][1]])
        report = summarize([split, whole])
        self.assertEqual(report["sharedSequences"], [sorted("杏束")])
        self.assertEqual((report["boundGroups"], report["cueObjects"]), (5, 4))
        self.assertEqual(competing_cues([split, whole], {"杏"}, "label"), [sorted("杏束")])
        filtered = summarize([split], form="木", position="bottom")
        self.assertEqual(filtered["boundStrokes"], 4)
        self.assertEqual([g["group"] for g in filtered["characters"][0]["cues"]], ["first", "middle", "last"])
        self.assertEqual(summarize([split], form="口", position="bottom")["storyCount"], 0)
        split["cues"][-1]["labelClaim"] = "timber"
        with self.assertRaisesRegex(ValueError, "conflicting split cues for 束 at last"):
            summarize([split])

    def test_separately_numbered_split_sets_keep_independent_occurrences(self):
        tree = {"form": "木", "labelClaim": "tree", "label": "tree"}
        base = {"character": "林", "cues": [tree, tree], "boundStrokes": 8, "totalStrokes": 8}
        interleaved = dict(base, character="A", cues=[
            dict(tree, element="木", number=n, part=p) for p in ("1", "2") for n in ("1", "2")])
        single = dict(base, character="木", cues=[tree])
        cards = [interleaved, single, base]
        self.assertEqual(summarize(cards)["sharedSequences"], [["A", "林"]])
        for field in ("label", "form"):
            self.assertEqual(competing_cues(cards, {"A"}, field), [["A", "林"]])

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
                    "cues": [{"form": "頁", "labelClaim": label, "label": label}]}

        current = [card("項", "head", 9), card("額", "head", 9), card("類", "page", 10)]
        report = compare_candidates(current, {"項": card("項", "other", 10)})
        self.assertEqual(report["current"]["boundStrokes"], 9)
        self.assertEqual(report["proposed"]["boundStrokes"], 10)
        self.assertEqual(report["current"]["sharedWithAnotherStory"], ["項"])
        self.assertEqual(report["proposed"]["sharedWithAnotherStory"], [])
        self.assertEqual(report["current"]["sameLabelsAnyOrder"], [sorted("項額")])
        self.assertEqual(report["proposed"]["sameLabelsAnyOrder"], [])
        self.assertEqual(report["proposed"]["sameFormsAnyOrder"], [sorted("項額類")])
        self.assertEqual(report["totalStrokes"], 10)
        self.assertEqual(report["characters"][0]["current"], current[0])
        self.assertEqual(current[0]["cues"][0]["labelClaim"], "head")

    def test_competition_by_word_or_form_preserves_multiplicity(self):
        def card(c, *parts):
            return {"character": c, "cues": [dict(form=g, label=word) for g, word in parts]}

        mouth, food = ("口", "mouth"), ("食", "food")
        cards = [card("喰", mouth, food), card("飼", ("飠", "food"), mouth),
                 card("呪", mouth, mouth, food), card("固", mouth), card("否", mouth),
                 card("朦", ("月", "moon"), ("艹", "grass")),
                 card("臓", ("艹", "grass"), ("月", "flesh"))]
        # Synthetic bindings isolate order, spelling variants and repeated occurrences.
        drafts = {"飼", "朦"}
        self.assertEqual(competing_cues(cards, drafts, "label"), [sorted("喰飼")])
        self.assertEqual(competing_cues(reversed(cards), drafts, "form"), [sorted("朦臓")])

    def test_neighbors_only_include_direct_matches_and_preserve_ordered_sequences(self):
        def card(c, *parts):
            return {"character": c, "boundStrokes": 1, "totalStrokes": 2,
                    "cues": [dict(form=g, label=word, labelClaim=word) for g, word in parts]}

        mouth, tree = ("口", "mouth"), ("木", "tree")
        cards = [card("杏", tree, mouth), card("束", tree, mouth), card("呆", mouth, tree),
                 card("A", mouth, ("木", "trunk")), card("B", ("朩", "tree"), mouth),
                 card("C", ("朩", "trunk"), mouth), card("D", tree, tree, mouth)]
        report = neighbors(iter(cards), "束")
        self.assertEqual(report["sharedSequences"], [sorted("杏束")])
        self.assertEqual(report["sameFormsAnyOrder"], [sorted("杏束呆A")])
        self.assertEqual(report["sameLabelsAnyOrder"], [sorted("杏束呆B")])
        self.assertEqual([c["character"] for c in report["characters"]], sorted("杏束呆AB"))
        self.assertEqual(neighbors(cards, "D")["storyCount"], 1)
        with self.assertRaisesRegex(ValueError, "no approved"):
            neighbors(cards, "未")
        for option in ({"form": "木"}, {"position": "top"}, {"compare": True}):
            with self.assertRaisesRegex(ValueError, "neighbors"):
                audit(None, neighbor="束", **option)

    def test_candidate_crosswalk_matches_rendered_form_and_cited_original(self):
        # 久 uses the supplementary-plane 𠂊 with the original form 勹.
        group = {"id": "kvg:04e45-g1", "strokes": [0, 1],
                 "attributes": {"element": "𠂊", "original": "勹"}}
        record = {"character": "久", "memoryAid": "Approved.", "groups": [group],
                  "strokes": [{"id": "s1"}, {"id": "s2"}]}
        link = {"fromCodepoint": "U+2008A", "toCodepoint": "U+52F9",
                "sourceAttribute": "original", "reference": "kanjivg-4e45"}
        binding = {"occurrence": group["id"], "structure": "kv-4e45", "authoredForm": "勹",
                   "labelClaim": "sling", "crosswalk": link}
        evidence = {"claimField": "story.occurrences[0]", "reference": link["reference"],
                    "selector": "kvg:04e45-g1; strokes=s1,s2"}
        claim = {"subject": {"literal": "久"}, "claimText": "Draft.",
                 "evidence": [evidence], "story": {"occurrences": [binding]}}
        labels = {"sling": "sling"}
        card = proposed_card(record, claim, labels)
        self.assertEqual(card["cues"][0]["form"], "𠂊")
        self.assertEqual(card["cues"][0]["label"], "sling")
        self.assertEqual(summarize([card], form="勹")["storyCount"], 0)
        self.assertEqual(summarize([card], form="𠂊")["storyCount"], 1)
        self.assertEqual(binding["authoredForm"], "勹")
        for change in (None, {}, link | {"fromCodepoint": "U+52F9"}, link | {"toCodepoint": "U+2008A"},
                       link | {"sourceAttribute": "variant"}, link | {"reference": "kanjivg-89d2"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                proposed_card(record, claim | {"story": {"occurrences": [binding | {"crosswalk": change}]}}, labels)
        with self.assertRaisesRegex(ValueError, "this drawing"):
            proposed_card(record, claim | {"evidence": [evidence | {"reference": "kanjivg-89d2"}]}, labels)
        with self.assertRaisesRegex(ValueError, "drawing"):
            proposed_card(record, claim | {"evidence": [evidence | {"selector": "kvg:04e45-g1; strokes=s1"}]}, labels)
        with self.assertRaisesRegex(ValueError, "duplicate candidate evidence"):
            proposed_card(record, claim | {"evidence": [evidence, evidence]}, labels)
        group["attributes"].pop("original")
        with self.assertRaisesRegex(ValueError, "original attribute"):
            proposed_card(record, claim, labels)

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
