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

    def test_context_includes_picture_lessons_even_without_history(self):
        from scripts.audit_mnemonic_cues import adjacent_context

        picture = {"kind": "picture", "text": "A picture of a dog seen from the side."}
        example = {"word": "犬", "reading": "いぬ"}
        card = dict(takeaway=picture, wholeCharacterLessons=[picture], history=None,
                    example=example, memoryAid="A big dog with a drop of drool.")
        self.assertEqual(adjacent_context(card), {"wholeCharacterLessons": [picture["text"]], "example": example})
        self.assertEqual(adjacent_context({"takeaway": picture}), {"takeaway": [picture["text"]]})
        self.assertEqual(adjacent_context({"history": None, "wholeCharacterLessons": None}), {})

    def test_context_separates_captions_and_omits_media_and_unreviewed_material(self):
        from scripts.audit_mnemonic_cues import adjacent_context

        card = dict(history={"caption": "Older spelling", "paths": [1, 2]},
                    educationalHistory={"caption": "Teaching drawing", "paths": [3]},
                    explanation="Part used for sound", formationEvidence=[{"text": "candidate"}])
        self.assertEqual(adjacent_context(card), {"history": ["Older spelling"],
                                                "educationalHistory": ["Teaching drawing"],
                                                "explanation": "Part used for sound"})

    def test_selected_senses_and_lookalikes_keep_their_distinguishing_cues(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        directory = Path(__file__).resolve().parents[1] / "content/stories/en"
        # A changed editorial target merits a fresh contrast check. These are
        # intentionally narrow checks for known regressions, not a prose score.
        for literal, selector, recall in (
            ("由", "経由", r"\b(via|through|by way of)\b"),
            ("呂", "music", r"\b(scale|pitch|music|notes)\b"),
            ("劉", "劉氏", r"\bliu\b"),
            ("那", "刹那", r"\bsetsuna\b"),
            ("鎬", "cooking pot", r"\b(pot|cauldron)\b"),
            ("于", "comparison", r"\b(compar\w*|than)\b"),
            ("曜", "kmeaning", r"\bday of the week\b"),
            # The general word overlap check has no alphabetic tokens for “?”.
            ("乎", "meaning", r"\?|\bquestion mark\b"),
            ("未", "meaning", r"\bshort\w*\b.*\b(upper|top|treetop)\b"),
        ):
            with self.subTest(literal=literal):
                claim = load(directory / f"story-en-u{ord(literal):04x}.yaml")
                self.assertIn(selector, claim["story"]["targetSelector"])
                self.assertRegex(claim["claimText"].casefold(), recall)

    def test_big_and_drop_keep_distinct_images_on_their_own_drawings(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        # The drawing carries the dot's position. The two stories need a
        # memorable distinction without having to narrate that position.
        directory = Path(__file__).resolve().parents[1] / "content/stories/en"
        for c, meaning, image, other in (("犬", "dog", "drool", "paint"),
                                         ("太", "thick", "paint", "drool")):
            with self.subTest(character=c):
                claim = load(directory / f"story-en-u{ord(c):04x}.yaml")
                story = claim["story"]
                self.assertIn(f"literal='{c}'", story["targetSelector"])
                self.assertIn("meaning", story["targetSelector"])
                self.assertEqual([(o["authoredForm"], o["occurrence"]) for o in story["occurrences"]],
                                 [("大", f"kvg:{ord(c):05x}-g1"), ("丶", f"kvg:{ord(c):05x}-g2")])
                text = claim["claimText"].casefold()
                for cue in ("big", "drop", meaning, image):
                    self.assertRegex(text, rf"\b{cue}\b")
                self.assertNotIn(other, text)
                if c == "犬":
                    # The visible dot and adjacent profile lesson already
                    # locate the drop. Keep the line's final beat on drool.
                    self.assertRegex(text, r"\bdrool[.!]$")

    def test_scene_specific_nicknames_stay_on_cited_drawings(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        content = Path(__file__).resolve().parents[1] / "content"
        for c, form in (("祖", "且"), ("阻", "且"), ("嫌", "兼"), ("謙", "兼"),
                        ("疫", "殳"), ("設", "殳"), ("遷", "覀"), ("盲", "亡")):
            with self.subTest(character=c):
                claim = load(content / f"stories/en/story-en-u{ord(c):x}.yaml")
                bindings = claim["story"]["occurrences"]
                index, = [i for i, cue in enumerate(bindings) if cue["authoredForm"] == form]
                label = load(content / "labels" / (bindings[index]["labelClaim"] + ".yaml"))
                self.assertIn(label["claimText"], claim["claimText"].casefold())
                evidence, = [e for e in claim["evidence"] if e["claimField"] == f"story.occurrences[{index}]"]
                self.assertIn(dict(evidence, claimField="claimText", supportType="mnemonic-visual-name"),
                              label["evidence"])

    def test_plant_and_river_senses_have_japanese_lexical_support(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        references = {row["id"]: row for row in load(root / "sources/registry.yaml")["references"]}
        for c, entries in (("桔", {"kanji/0001341400", "kotoba/0001341700"}),
                           ("湘", {"kanji/0003411100"})):
            with self.subTest(character=c):
                doc = load(root / f"content/stories/en/story-en-u{ord(c):x}.yaml")
                self.assertEqual(doc["story"]["targetSelector"],
                                 f"character[literal='{c}']/reading_meaning/rmgroup[1]/meaning[1]")
                sources = set()
                for item in doc["evidence"]:
                    if item["claimField"] != "claimText" or item["supportType"] != "lexical-context":
                        continue
                    ref = references[item["reference"]]
                    self.assertEqual(ref["source"], "kanjipedia-citation-only")
                    self.assertEqual(item["selector"], ref["locator"])
                    self.assertEqual(ref["url"], "https://www.kanjipedia.jp/" + ref["externalId"])
                    sources.add(ref["externalId"])
                self.assertTrue(entries <= sources)
                if c == "湘":
                    self.assertIn("Xiang", doc["claimText"])
                    self.assertNotIn("Sagami", doc["claimText"])
                else:
                    self.assertNotIn("bellflower tree", doc["claimText"].casefold())

    def test_smaller_cues_cover_the_complete_right_side_of_taste_and_fin(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        directory = Path(__file__).resolve().parents[1] / "content/stories/en"
        for c, left, start in (("嗜", "口", 4), ("鰭", "魚", 12)):
            with self.subTest(character=c):
                claim = load(directory / f"story-en-u{ord(c):x}.yaml")
                cues = claim["story"]["occurrences"]
                self.assertEqual([cue["authoredForm"] for cue in cues], [left, "老", "日"])
                selectors = {e["claimField"]: e["selector"] for e in claim["evidence"]}
                for index, strokes in ((1, range(start, start + 6)), (2, range(start + 6, start + 10))):
                    group, ids = selectors[f"story.occurrences[{index}]"].split("; strokes=")
                    self.assertEqual(group, cues[index]["occurrence"])
                    self.assertCountEqual(ids.split(","), [f"kvg:{ord(c):05x}-s{n}" for n in strokes])

    def test_split_strokes_do_not_turn_one_object_into_several(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        directory = Path(__file__).resolve().parents[1] / "content/stories/en"
        # Each repeated form below is one KanjiVG object, interrupted by
        # other strokes. Keep every binding without multiplying its cue.
        for literal, form, parts, plural in (
            ("卵", "卯", 2, "hares"),
            ("堰", "匚", 2, "crates"),
            ("戚", "戊", 2, "scythes"),
            ("截", "戈", 2, "spears"),
            ("輿", "臼", 3, "mortars"),
        ):
            with self.subTest(literal=literal):
                claim = load(directory / f"story-en-u{ord(literal):04x}.yaml")
                forms = [item["authoredForm"] for item in claim["story"]["occurrences"]]
                self.assertEqual(forms.count(form), parts)
                self.assertNotRegex(claim["claimText"].casefold(), rf"\b{plural}\b")

    def test_distinguish_partial_and_repeated_shapes_in_reviewed_stories(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        directory = Path(__file__).resolve().parents[1] / "content/stories/en"
        for c, forms in (("形", "干彡"), ("栞", "干干木"), ("呆", "口木"), ("杏", "木口"),
                         ("晶", "日日日"), ("唱", "口日日"), ("卒", "亠人人十")):
            with self.subTest(c=c):
                claim = load(directory / f"story-en-u{ord(c):x}.yaml")
                ordered = "".join(o["authoredForm"] for o in claim["story"]["occurrences"])
                self.assertEqual(ordered, forms)
                if c == "形":
                    self.assertEqual(claim["story"]["occurrences"][0]["occurrence"], "kvg:05f62-g2")
                    self.assertNotIn("dry again", claim["claimText"].casefold())
                if c == "栞":
                    self.assertRegex(claim["claimText"].casefold(), r"(two|pair of) dry leaves")
                if c in "呆杏":
                    text = claim["claimText"].casefold()
                    self.assertEqual(text.index("mouth") < text.index("tree"), c == "呆")

    def test_insect_cue_is_separate_from_the_animal_being_recalled(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        directory = Path(__file__).resolve().parents[1] / "content/stories/en"
        animals = {"蛭": "leech", "蛇": "snake", "蜘": "spider", "蛛": "spider", "蝸": "snail",
                   "蠍": "scorpion", "蝎": "scorpion", "蝦": "shrimp", "蚯": "earthworm",
                   "蚓": "earthworm", "蜥": "lizard", "蠣": "oyster", "蛤": "clam", "蜃": "clam"}
        for c, animal in animals.items():
            with self.subTest(character=c):
                claim = load(directory / f"story-en-u{ord(c):x}.yaml")
                self.assertIn("虫", [o["authoredForm"] for o in claim["story"]["occurrences"]])
                text = claim["claimText"].casefold()
                self.assertIn(animal, text)
                self.assertIn("insect", text)
                self.assertNotRegex(text, r"(legless|web-spinning|shelled|slimy|mud|curved) insect")
                self.assertNotRegex(text, rf"insect[^.!?]* (emerges as|turns into|becomes|surfaces as|pounces as) (a|an) (?:\\w+ )?{animal}\\b(?![’'])")

    def test_partial_stroke_is_not_a_second_full_shape(self):
        left, right = self.record["groups"]
        right["strokes"] = [4]
        right["attributes"]["partial"] = "true"
        card = self.card | {"boundStrokes": 5}
        with self.assertRaisesRegex(ValueError, "partial stroke"):
            check_scene(card, self.record, set())
        # The same one-stroke piece is legitimate when bound alongside
        # the rest of a split element (e.g. the first part of 衣 in 衷).
        left["attributes"]["part"] = "2"
        right["attributes"]["part"] = "1"
        check_scene(card, self.record, set())

    def test_length_uses_whole_shapes_and_preserves_independent_repeats(self):
        from scripts.audit_mnemonic_corpus import scene_length

        def group(key, **attrs):
            return {"id": key, "attributes": attrs}

        # The two parts of 正 in 歪 supply one object, whereas each
        # freestanding dot in 州 counts even though the labels match.
        split = [group(i, element="正", part=str(i)) for i in (1, 2)]
        self.assertEqual(scene_length("test " * 15, [group("a", element="不"), *split]),
                         {"words": 15, "objects": 2, "suggestedMaximum": 14})
        river = [group(i, element="川", part=str(i)) for i in (1, 2, 3)]
        dots = [group(i, element="丶") for i in (4, 5, 6)]
        self.assertEqual(scene_length("test " * 18, river + dots),
                         {"words": 18, "objects": 4, "suggestedMaximum": 18})
        self.assertIsNone(scene_length("test", river + dots + [group(7)])["suggestedMaximum"])

    def test_length_flags_are_editorial_only(self):
        for words, above, long in ((14, 0, []), (15, 1, []), (24, 1, []), (25, 1, ["林"])):
            with self.subTest(words=words):
                card = self.card | {"story": "tree " * words}
                check_scene(card, self.record, set())
                report = summarize([card])
                self.assertEqual(report["aboveSuggestedMaximum"], above)
                self.assertEqual(report["over24Words"], long)

    def test_segment_count_is_not_component_count(self):
        from scripts.audit_mnemonic_corpus import split_count_warnings

        split = [({"element": "犬", "part": part}, "dog") for part in ("1", "2")]
        self.assertEqual(split_count_warnings("A dog and a second dog sniff.", split), [("犬", "dog")])
        self.assertEqual(split_count_warnings("Two hungry dogs sniff.", split), [("犬", "dog")])
        self.assertFalse(split_count_warnings("One dog sniffs.", split))
        self.assertFalse(split_count_warnings("Two trees.", [({"element": "木"}, "tree")] * 2))
        separate = [(a | {"number": number}, label) for number in ("1", "2") for a, label in split]
        self.assertFalse(split_count_warnings("Two dogs sniff.", separate))

    def test_spatially_separated_cues_count_as_two_objects(self):
        from scripts.audit_mnemonic_corpus import split_count_warnings

        crate = [({"element": "匚", "part": part}, "open crate") for part in ("1", "2")]
        scenes = (
            "His head rests on an open crate atop an open crate, propping his chin.",
            "One open crate inside an open crate supports your head right under the chin.",
        )
        two_crates = [(attrs | {"number": number}, label)
                      for number in ("1", "2") for attrs, label in crate]
        for story in scenes:
            with self.subTest(story=story):
                self.assertEqual(split_count_warnings(story, crate), [("匚", "open crate")])
                self.assertFalse(split_count_warnings(story, two_crates))

        self.assertFalse(split_count_warnings(
            "An open crate props his chin. He takes the open crate away.", crate))
        self.assertFalse(split_count_warnings(
            "An open crate props his chin. An open crate makes a good headrest.", crate))

    def test_distinct_props_in_a_single_split_shape(self):
        from scripts.audit_mnemonic_corpus import split_count_warnings

        for label, text in (
            ("small bird", "A perching small bird and a nesting small bird."),
            ("open crate", "I stack open crate after open crate."),
            ("spear", "A left spear crosses the right spear."),
            ("clothing", "Outer clothing hides the inner clothing."),
            ("sling", "It flies from sling to sling."),
        ):
            with self.subTest(text=text):
                split = [({"element": "形", "part": part}, label) for part in ("1", "2")]
                self.assertEqual(split_count_warnings(text, split), [("形", label)])
                independent = [(a | {"number": n}, l) for n in ("1", "2") for a, l in split]
                self.assertFalse(split_count_warnings(text, independent))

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

    def test_paired_split_component_passes_when_all_parts_are_bound(self):
        self.record["groups"][0]["attributes"] = {"element": "木", "part": "1"}
        self.record["groups"][1]["attributes"] = {"element": "木", "part": "2"}
        check_scene(self.card, self.record, set())
        half_card = describe_card(self.record, [("l", "木", "")], [("tree", "tree")])
        with self.assertRaisesRegex(ValueError, "wrong or split"):
            check_scene(half_card, self.record, set())

    def test_cross_parent_split_component_requires_all_matching_parts(self):
        self.record["groups"][0]["parent"] = "branch-a"
        self.record["groups"][1]["parent"] = "branch-b"
        self.record["groups"][0]["attributes"] = {"element": "木", "part": "1", "number": "1"}
        self.record["groups"][1]["attributes"] = {"element": "木", "part": "2", "number": "1"}
        check_scene(self.card, self.record, set())
        half_card = describe_card(self.record, [("l", "木", "")], [("tree", "tree")])
        with self.assertRaisesRegex(ValueError, "wrong or split"):
            check_scene(half_card, self.record, set())

    def test_approved_english_stories_have_no_leaks_duplicates_or_stroke_overlaps(self):
        import hashlib
        import re
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        cjk_ideograph = re.compile(r"[\u4e00-\u9fff]")
        meta_talk = re.compile(r"\b(?:this kanji|mnemonic)\b", re.IGNORECASE)
        retired_compound_labels = {
            "visual-u571f-stroke-cue": "土",
            "visual-u7af9-priority-drawing": "竹",
            "visual-u738b-priority-drawing": "王",
            "visual-u9149-priority-drawing": "酉",
            "visual-u53c8-stroke-cue": "又",
            "visual-u8fb6-priority-drawing": "辶",
            "visual-u9577-priority-drawing": "長",
            "visual-u572d-stroke-cue": None,
            "visual-u4ea0-stroke-cue": "亠",
            "visual-u975e-priority-drawing": "非",
            "visual-u4e95-stroke-cue": "井",
            "visual-u5de8-priority-drawing": "巨",
            "visual-u6bcd-priority-drawing": "母",
            "visual-u897f-priority-drawing": "西",
            "visual-u826f-priority-drawing": "良",
            "visual-u535c-priority-drawing": "卜",
            "visual-u5f61-stroke-cue": None,
            "visual-u51ab-stroke-cue": None,
            "visual-u4e8c-stroke-cue": "二",
            "visual-u4e09-stroke-cue": None,
            "visual-u8eab-priority-drawing": "身",
            "visual-u54c1-stroke-cue": None,
            "visual-u7f36-priority-drawing": "缶",
            "visual-u4e59-priority-drawing": "乙",
            "visual-u76ee-stroke-cue": "目",
            "visual-u5e7a-priority-drawing": None,
            "visual-u5ddb-stroke-cue": None,
            "visual-u5df4-priority-drawing": "巴",
            "visual-u66f0-priority-drawing": "曰",
        }
        seen = {}
        count = 0
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim["status"] != "approved":
                continue
            count += 1
            literal = claim["subject"]["literal"]
            text = claim["claimText"]
            self.assertEqual(text, text.strip(), f"outer whitespace in {literal}")
            self.assertNotIn("  ", text, f"double space in {literal}")
            self.assertIsNone(meta_talk.search(text), f"meta-talk in story for {literal}: {text}")
            self.assertNotIn(literal, text, f"answer-revealing story for {literal}")
            self.assertIsNone(cjk_ideograph.search(text), f"untranslated kanji in English story for {literal}: {text}")
            if literal not in ("休", "語"):
                self.assertNotIn("'", text, f"straight single quote in story for {literal}")
                self.assertNotIn('"', text, f"straight double quote in story for {literal}")
                self.assertNotIn("—", text, f"em dash in story for {literal}")
                self.assertNotIn(";", text, f"semicolon in story for {literal}")
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            self.assertEqual(claim["localizedRevision"], digest, claim["id"])
            self.assertEqual(claim["story"]["textRevision"], digest, claim["id"])
            normalized = " ".join(text.casefold().split())
            self.assertNotIn(normalized, seen, f"duplicate story text: {literal} vs {seen.get(normalized)}")
            seen[normalized] = literal
            for occ in claim["story"]["occurrences"]:
                lid = occ["labelClaim"]
                if lid in retired_compound_labels and literal != retired_compound_labels[lid]:
                    self.fail(f"retired stroke-description label {lid} used on compound kanji {literal}")
            strokes = set()
            for item in claim["evidence"]:
                if item["supportType"] == "exact-component-occurrence":
                    bound = set(item["selector"].split("; strokes=")[1].split(","))
                    self.assertFalse(strokes & bound, f"overlapping strokes in {literal}: {strokes & bound}")
                    strokes.update(bound)
        self.assertGreaterEqual(count, 3636)

    def test_grade1_english_stories_mention_cues_in_ascending_stroke_order(self):
        import gzip
        import re
        import xml.etree.ElementTree as ET
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        grade1 = set()
        with gzip.open(root / "sources/kanjidic2-2026-332.xml.gz", "rb") as handle:
            for _, elem in ET.iterparse(handle, events=("end",)):
                if elem.tag == "character":
                    if elem.findtext("misc/grade") == "1":
                        grade1.add(elem.findtext("literal"))
                    elem.clear()
        labels = {}
        for path in (root / "content/labels").glob("*.yaml"):
            claim = load(path)
            if claim.get("status") == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name":
                labels[claim["id"]] = claim["claimText"].strip().casefold()
        out_of_order = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic":
                continue
            literal = claim["subject"]["literal"]
            if literal not in grade1 or literal == "休":
                continue
            cues = [labels[occ["labelClaim"]] for occ in claim["story"]["occurrences"]]
            if len(cues) < 2 or len(set(cues)) < len(cues):
                continue
            low = claim["claimText"].casefold()
            matches = [re.search(r"\b" + re.escape(cue), low) for cue in cues]
            if all(matches):
                positions = [m.start() for m in matches]
                if positions != sorted(positions):
                    out_of_order.append((literal, cues))
        self.assertEqual(
            out_of_order,
            [],
            f"Grade-1 English stories mentioning cues out of ascending stroke order: {out_of_order}",
        )

    def test_approved_english_stories_list_occurrences_in_ascending_stroke_order(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        non_ascending = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim["status"] != "approved":
                continue
            occs = claim["story"]["occurrences"]
            if len(occs) < 2:
                continue
            occ_ev_by_id = {
                item["selector"].split(";")[0].strip(): item
                for item in claim["evidence"]
                if item["supportType"] == "exact-component-occurrence"
            }
            mins = []
            for idx, occ in enumerate(occs):
                ev = occ_ev_by_id[occ["occurrence"]]
                self.assertEqual(
                    ev["claimField"],
                    f"story.occurrences[{idx}]",
                    f"evidence claimField mismatch in {claim['subject']['literal']}",
                )
                strokes = [int(s.rsplit("-s", 1)[1]) for s in ev["selector"].split("; strokes=")[1].split(",")]
                mins.append(min(strokes))
            if mins != sorted(mins):
                non_ascending.append((claim["subject"]["literal"], mins))
        self.assertEqual(
            non_ascending,
            [],
            f"approved English stories with non-ascending occurrence stroke order: {non_ascending}",
        )

    def test_approved_english_visual_names_have_no_new_duplicate_texts(self):
        from collections import defaultdict
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        allowed_shared_texts = {
            "claw",
            "fire",
            "hand",
            "knife",
            "net",
            "person",
            "sheep",
            "ticked box over three tails",
            "tooth",
            "walk",
            "water",
        }
        by_text = defaultdict(list)
        for path in sorted((root / "content/labels").glob("*.yaml")):
            claim = load(path)
            if claim["status"] != "approved" or claim.get("locale") != "en" or claim.get("kind") != "visual-name":
                continue
            by_text[claim["claimText"].strip().casefold()].append(claim["id"])
        unexpected = {
            txt: ids for txt, ids in by_text.items()
            if len(ids) > 1 and txt not in allowed_shared_texts
        }
        self.assertEqual(unexpected, {}, f"unexpected duplicate English visual-name texts: {unexpected}")

    def test_approved_english_stories_reference_approved_labels_and_avoid_compound_self_binding(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        approved_labels = {
            claim["id"]
            for path in sorted((root / "content/labels").glob("*.yaml"))
            for claim in (load(path),)
            if claim["status"] == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name"
        }
        allowed_root_self_bindings = set(
            "一乙二人入八几刀力匕十卜又口土士夕大女子寸小尸山川工己巳巾弓心戸手斤日曰月木欠止毛氏水火父片牛王瓦生用田皮皿目示竹米糸缶羊耳肉臣臼舟良西身車金長門雨非面食"
            "井尺巨巴才母玉甘由甲酉首"
        )
        missing_labels = []
        unexpected_root_bindings = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim["status"] != "approved":
                continue
            literal = claim["subject"]["literal"]
            root_id = f"kvg:{ord(literal):05x}"
            for occ in claim["story"]["occurrences"]:
                if occ["labelClaim"] not in approved_labels:
                    missing_labels.append((literal, occ["labelClaim"]))
                if occ["occurrence"] == root_id and literal not in allowed_root_self_bindings:
                    unexpected_root_bindings.append(literal)
        self.assertEqual(missing_labels, [], f"stories referencing unapproved/missing visual labels: {missing_labels}")
        self.assertEqual(
            unexpected_root_bindings,
            [],
            f"unexpected root self-binding on stories outside frozen primitives: {unexpected_root_bindings}",
        )

    def test_approved_claims_enforce_independent_review_and_disjoint_story_strokes(self):
        import re
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        self_reviewed = []
        overlapping_strokes = []
        empty_stroke_bindings = []

        for folder in ("content/labels", "content/stories/en"):
            for path in sorted((root / folder).glob("*.yaml")):
                claim = load(path)
                if claim["status"] != "approved":
                    continue
                author = (claim.get("author") or {}).get("name")
                reviewer = (claim.get("review") or {}).get("reviewer")
                if not author or not reviewer or author == reviewer:
                    self_reviewed.append(claim["id"])
                if claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                    continue
                literal = claim["subject"]["literal"]
                seen_strokes = {}
                occ_ev = [
                    ev for ev in claim.get("evidence", [])
                    if ev.get("claimField", "").startswith("story.occurrences[")
                ]
                self.assertEqual(
                    len(occ_ev),
                    len(claim["story"]["occurrences"]),
                    f"occurrence evidence count mismatch on {literal}",
                )
                for ev in occ_ev:
                    sel = ev.get("selector", "")
                    m = re.search(r"strokes=([^\s;]+)", sel)
                    strokes = [s for s in (m.group(1).split(",") if m else []) if s]
                    if not strokes:
                        empty_stroke_bindings.append((literal, ev["claimField"]))
                    for stroke_id in strokes:
                        if stroke_id in seen_strokes:
                            overlapping_strokes.append((literal, seen_strokes[stroke_id], ev["claimField"], stroke_id))
                        seen_strokes[stroke_id] = ev["claimField"]

        self.assertEqual(self_reviewed, [], f"approved claims missing independent reviewer: {self_reviewed}")
        self.assertEqual(empty_stroke_bindings, [], f"empty stroke bindings in approved stories: {empty_stroke_bindings}")
        self.assertEqual(overlapping_strokes, [], f"overlapping stroke bindings in approved stories: {overlapping_strokes}")

    def test_non_self_english_stories_avoid_retired_visual_labels(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        retired_labels = {
            "visual-u4e09-stroke-cue",
            "visual-u5f61-stroke-cue",
            "visual-u51ab-stroke-cue",
            "visual-u4e0b-stroke-cue",
            "visual-u4e0a-stroke-cue",
            "visual-u5341-stroke-cue",
            "visual-u4e8c-stroke-cue",
            "visual-u516b-stroke-cue",
            "visual-u5e7a-priority-drawing",
            "visual-u5ddb-stroke-cue",
            "visual-u897f-priority-drawing",
            "visual-u9577-priority-drawing",
            "visual-u8fb6-priority-drawing",
            "visual-u7f36-priority-drawing",
            "visual-u5df3-closed-box-with-upturned-tail",
            "visual-u4e42-stroke-cue",
            "visual-u43cd-triangle-over-moon",
            "visual-u22189-two-dots-over-crossbars",
            "visual-u21c2a-box-under-bent-roof",
            "visual-u5917-crescent-and-bent-hook",
            "visual-u4a57-leather-beside-moon",
            "visual-u2e97-ka-radical",
        }
        root = Path(__file__).resolve().parents[1]
        offenders = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            literal = claim["subject"]["literal"]
            for occ in claim["story"]["occurrences"]:
                lid = occ["labelClaim"]
                if lid in retired_labels and occ.get("authoredForm") != literal:
                    offenders.append((literal, occ["occurrence"], lid))
        self.assertEqual(offenders, [], f"non-self approved English stories bound retired visual labels: {offenders}")

    def test_approved_english_stories_meet_prose_hygiene_and_positive_cue_framing(self):
        import re
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        label_texts = {
            claim["id"]: claim["claimText"].strip().casefold()
            for path in sorted((root / "content/labels").glob("*.yaml"))
            for claim in (load(path),)
            if claim.get("status") == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name"
        }
        terminal_punct = re.compile(r'[.!?]["”\']?$')
        meta_lang = re.compile(
            r"\b(?:kanji|radical|corner stroke|numerary adjunct|glyph|katakana|"
            r"horizontal stroke|vertical stroke|dot stroke|leftward sweep|shallow cover|"
            r"wrapping hook|outer enclosure|box open at the top|frame open at the bottom|"
            r"box open on the right|sun between crosses|tilted frame with two marks inside)\b|[\u3040-\u30FF]",
            re.IGNORECASE,
        )
        bad_punct = []
        too_short = []
        too_long = []
        above_suggested_max = []
        meta_hits = []
        negated_cues = []
        structures = {
            item["id"]: {occ["id"]: occ for occ in item["occurrences"]}
            for item in load(root / "data/structures.yaml")["items"]
        }

        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            literal = claim["subject"]["literal"]
            text = claim["claimText"].strip()
            if not terminal_punct.search(text):
                bad_punct.append((literal, text))
            word_count = len(text.split())
            if word_count < 5:
                too_short.append((literal, text))
            if word_count > 18:
                too_long.append((literal, word_count, text))
            objects = set()
            for occ in claim["story"]["occurrences"]:
                struct_occ = structures[occ["structure"]][occ["occurrence"]]
                attrs = struct_occ.get("attributes") or {}
                if attrs.get("part"):
                    objects.add((attrs["element"], attrs.get("number")))
                else:
                    objects.add(struct_occ["id"])
            obj_count = len(objects)
            suggested_max = 14 if obj_count <= 2 else 18 if obj_count <= 4 else None
            if suggested_max is not None and word_count > suggested_max:
                above_suggested_max.append((literal, word_count, suggested_max, obj_count))
            if meta_lang.search(text):
                meta_hits.append((literal, text))
            lowered = text.casefold()
            for occ in claim["story"]["occurrences"]:
                cue = label_texts.get(occ["labelClaim"], "")
                if cue and (
                    re.search(
                        r"\b(?:without|no longer|never|cannot|can't|not to)\s+"
                        r"(?:a\s+|an\s+|the\s+|any\s+|his\s+|her\s+|their\s+|my\s+|single\s+)?"
                        + re.escape(cue)
                        + r"\b",
                        lowered,
                    )
                    or re.search(r"\bnot a\s+(?:\w+\s+){0,4}" + re.escape(cue) + r"\b", lowered)
                ):
                    negated_cues.append((literal, cue, text))

        non_part = ['Anything', 'Boiling', 'Bring', 'Ceiling', 'Cling', 'Clothing', 'During', 'Evening', 'Everything', 'Fling', 'Freezing', 'King', 'Lightning', 'Morning', 'Nothing', 'Ring', 'Shivering', 'Singing', 'Sling', 'Something', 'Spring', 'Springtime', 'Sting', 'String', 'Swing', 'Thing', 'Wing']
        ing_openers = sum(
            1 for p in sorted((root / "content/stories/en").glob("*.yaml"))
            for c in (load(p),)
            if c.get("status") == "approved" and c.get("kind") == "mnemonic"
            and (m := re.match(r"^([A-Z][a-z]+ing)\b", c["claimText"])) and m.group(1) not in non_part
        )
        self.assertEqual(ing_openers, 0, f"participial -ing openers regressed above 0: {ing_openers}")
        self.assertEqual(bad_punct, [], f"approved English stories missing terminal punctuation: {bad_punct}")
        self.assertEqual(too_short, [], f"approved English stories shorter than 5 words: {too_short}")
        self.assertEqual(too_long, [], f"approved English stories longer than 18 words: {too_long}")
        self.assertEqual(
            above_suggested_max,
            [],
            f"approved English stories above suggested maximum word count: {above_suggested_max}",
        )
        # Permanent Round 3 anti-slop prose ratchets across all approved English stories.
        from scripts.import_story_seed import kanjidic_senses, source_selector
        non_part_ing = {
            "thing", "ring", "king", "wing", "sing", "sling", "sting", "string", "swing",
            "spring", "morning", "evening", "ceiling", "clothing", "nothing", "everything",
            "something", "anything", "during", "lighting", "lightning", "freezing", "boiling",
            "building", "painting", "writing", "drawing", "carving", "reading", "teaching",
            "landing", "opening", "closing", "ending", "beginning", "meaning", "feeling",
            "learning", "warning", "turning", "burning", "crossing", "missing", "falling",
            "rising", "standing", "sitting", "sleeping", "walking", "running", "cooking",
            "wedding", "meeting", "greeting", "blessing", "offering", "suffering", "hearing",
            "smelling", "tasting", "touching", "fishing", "hunting", "dancing", "climbing",
            "swimming", "flying", "driving", "riding", "shining", "flowing", "blowing",
            "glowing", "bending", "winding", "folding", "molding", "padding", "bedding",
            "pudding", "icing", "lining", "fencing", "siding", "tiling", "tubing", "piping",
            "wiring", "timing", "pricing", "sizing", "shaping", "grading", "shading", "trading",
            "staging", "caging", "aging", "dying", "lying", "tying", "crying", "drying", "frying",
        }
        comma_ing_pat = re.compile(r",\s+([a-z]+ing)\b")
        weak_meta_pat = re.compile(r"(?<!-)\b(marks?|marking|signals?|signaling|symbolizes?|represents?|signifies?|denotes?)\b", re.IGNORECASE)
        senses = kanjidic_senses(root / "sources/kanjidic2-2026-332.xml.gz")
        gloss_by_sel = {
            (lit, source_selector(lit, g, m)): text
            for lit, grps in senses.items()
            for grp in grps
            for g, m, text in grp
        }
        colons = []
        trailing_ing_clauses = []
        weak_meta = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            literal = claim["subject"]["literal"]
            text = claim["claimText"].strip()
            if ":" in text:
                colons.append((literal, text))
            for match in comma_ing_pat.finditer(text):
                if match.group(1).casefold() not in non_part_ing:
                    trailing_ing_clauses.append((literal, match.group(1), text))
                    break
            gloss = (gloss_by_sel.get((literal, claim["story"]["targetSelector"])) or "").casefold()
            cue_words = set(re.findall(r"[a-z]+", " ".join(label_texts.get(occ["labelClaim"], "") for occ in claim["story"]["occurrences"])))
            for match in weak_meta_pat.finditer(text):
                word = match.group(1).casefold()
                stem = re.sub(r"(?:s|ing|es)$", "", word)
                if stem not in gloss and word not in cue_words and stem not in cue_words:
                    weak_meta.append((literal, word, text))
                    break
        self.assertEqual(colons, [], f"approved English stories containing colons: {colons}")
        self.assertEqual(trailing_ing_clauses, [], f"approved English stories with trailing comma -ing clauses: {trailing_ing_clauses}")
        self.assertEqual(weak_meta, [], f"approved English stories with abstract meta-verbs: {weak_meta}")
        # Permanent Round 4 causal-craft and split-part ratchets across all approved English stories.
        ed_opener_pat = re.compile(
            r"^[A-Z][a-z]+ed\s+(?:by|on|in|into|under|over|with|around|between|behind|beside|"
            r"above|below|beneath|across|through|inside|against|from|to|off|down|up|out|along|as|at|for|of)\b"
        )
        passive_pat = re.compile(r"\b(?:is|are|was|were)\s+[a-z]+(?:ed|en)\b", re.IGNORECASE)
        ed_openers = []
        passive_constructions = []
        incomplete_split_parts = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            literal = claim["subject"]["literal"]
            text = claim["claimText"].strip()
            gloss_words = set(re.findall(r"[a-z]+", (gloss_by_sel.get((literal, claim["story"]["targetSelector"])) or "").casefold()))
            cue_words = set(re.findall(r"[a-z]+", " ".join(label_texts.get(occ["labelClaim"], "") for occ in claim["story"]["occurrences"])))
            if ed_opener_pat.search(text):
                ed_openers.append((literal, text))
            pm = passive_pat.search(text)
            if pm:
                participle = pm.group(0).split()[1].casefold()
                if participle not in cue_words and participle not in gloss_words:
                    passive_constructions.append((literal, pm.group(0), text))
            occs = claim["story"]["occurrences"]
            bound_ids = {occ["occurrence"] for occ in occs}
            for occ in occs:
                s_map = structures[occ["structure"]]
                attrs = s_map[occ["occurrence"]].get("attributes") or {}
                if attrs.get("part"):
                    siblings = [
                        oid for oid, so in s_map.items()
                        if (so.get("attributes") or {}).get("element") == attrs.get("element")
                        and (so.get("attributes") or {}).get("number") == attrs.get("number")
                        and (so.get("attributes") or {}).get("part")
                    ]
                    if len(siblings) < 2 or not set(siblings) <= bound_ids:
                        incomplete_split_parts.append((literal, occ["occurrence"], attrs.get("element"), siblings))
        self.assertEqual(ed_openers, [], f"approved English stories with -ed participial openers: {ed_openers}")
        self.assertEqual(passive_constructions, [], f"approved English stories with passive constructions: {passive_constructions}")
        self.assertEqual(incomplete_split_parts, [], f"approved English stories with incomplete split-part bindings: {incomplete_split_parts}")
        self.assertEqual(meta_hits, [], f"approved English stories containing raw meta-language: {meta_hits}")
        self.assertEqual(negated_cues, [], f"approved English stories with negated cue framing: {negated_cues}")
        or_disjunction_labels = sorted({
            (occ["labelClaim"], label_texts[occ["labelClaim"]])
            for path in sorted((root / "content/stories/en").glob("*.yaml"))
            for claim in (load(path),)
            if claim.get("status") == "approved" and claim.get("kind") == "mnemonic" and claim.get("locale") == "en"
            for occ in claim["story"]["occurrences"]
            if " or " in label_texts.get(occ["labelClaim"], "")
        })
        self.assertEqual(or_disjunction_labels, [], f"active story visual labels containing raw ' or ' disjunctions: {or_disjunction_labels}")
        leading_article_labels = sorted({
            (occ["labelClaim"], label_texts[occ["labelClaim"]])
            for path in sorted((root / "content/stories/en").glob("*.yaml"))
            for claim in (load(path),)
            if claim.get("status") == "approved" and claim.get("kind") == "mnemonic" and claim.get("locale") == "en"
            for occ in claim["story"]["occurrences"]
            if re.match(r"^(?:a|an|the)\s+", label_texts.get(occ["labelClaim"], ""))
        })
        self.assertEqual(leading_article_labels, [], f"active story visual labels starting with leading articles: {leading_article_labels}")
        passive_be_labels = sorted({
            (occ["labelClaim"], label_texts[occ["labelClaim"]])
            for path in sorted((root / "content/stories/en").glob("*.yaml"))
            for claim in (load(path),)
            if claim.get("status") == "approved" and claim.get("kind") == "mnemonic" and claim.get("locale") == "en"
            for occ in claim["story"]["occurrences"]
            if re.match(r"^be\s+", label_texts.get(occ["labelClaim"], ""))
        })
        self.assertEqual(passive_be_labels, [], f"active story visual labels starting with passive 'be ': {passive_be_labels}")
        infinitive_to_labels = sorted({
            (occ["labelClaim"], label_texts[occ["labelClaim"]])
            for path in sorted((root / "content/stories/en").glob("*.yaml"))
            for claim in (load(path),)
            if claim.get("status") == "approved" and claim.get("kind") == "mnemonic" and claim.get("locale") == "en"
            for occ in claim["story"]["occurrences"]
            if re.match(r"^to\s+", label_texts.get(occ["labelClaim"], ""))
        })
        self.assertEqual(infinitive_to_labels, [], f"active story visual labels starting with infinitive 'to ': {infinitive_to_labels}")

    def test_approved_english_stories_avoid_multi_false_radical_distractors(self):
        import re
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        label_texts = {
            claim["id"]: claim["claimText"].strip().casefold()
            for path in sorted((root / "content/labels").glob("*.yaml"))
            for claim in (load(path),)
            if claim.get("status") == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name"
        }
        # Core concrete visual-radical nouns guarded against unrelated mention.
        # Everyday verbs, adjectives, adverbs, abstract nouns, numbers, and function
        # words are intentionally omitted so stories stay concise and natural instead
        # of forcing awkward euphemisms.
        high_risk = (
            "altar", "altars", "archway", "archways", "armor", "army", "armies", "arrow",
            "arrows", "awning", "awnings", "ax", "axes", "bamboo", "bar", "bars",
            "barb", "barbs", "basin", "basins", "bean", "beans", "beast", "beasts",
            "bird", "birds", "blood", "boat", "boats", "body", "bodies", "bone",
            "bones", "bundle", "bundles", "canopy", "canopies", "car", "cars", "child",
            "children", "claw", "claws", "cliff", "cliffs", "cloth", "cloths", "clothing",
            "cloud", "clouds", "courtyard", "courtyards", "cow", "cows", "deer", "dipper",
            "dippers", "dog", "dogs", "door", "doors", "dragon", "dragons", "drop",
            "drops", "ear", "ears", "eye", "eyes", "feather", "feathers", "fire",
            "fires", "fish", "fishhook", "fishhooks", "flesh", "flower", "flowers", "food",
            "foods", "foot", "feet", "fruit", "fruits", "gate", "gates", "ghost",
            "ghosts", "gold", "grain", "grains", "grass", "grasses", "grove", "groves",
            "hair", "hairs", "hand", "hands", "head", "heads", "heart", "hearts",
            "hemp", "hill", "hills", "hole", "holes", "horse", "horses", "husband",
            "husbands", "ice", "inch", "inches", "insect", "insects", "jade", "javelin",
            "javelins", "king", "kings", "knife", "knives", "ladle", "ladles", "leather",
            "lid", "lids", "metal", "moon", "moons", "mortar", "mortars", "mountain",
            "mountains", "mouth", "mouths", "net", "nets", "oracle", "oracles", "parcel",
            "parcels", "person", "persons", "pheasant", "pheasants", "pig", "pigs", "pike",
            "pikes", "plate", "plates", "podium", "podiums", "pole", "poles", "rain",
            "rains", "ramp", "ramps", "rice", "river", "rivers", "roof", "roofs",
            "samurai", "seal", "seals", "sheep", "shell", "shells", "shelter", "shelters",
            "silk", "skin", "skins", "sling", "slings", "snow", "soil", "spear",
            "spears", "spoon", "spoons", "spout", "spouts", "star", "stars", "stem",
            "stems", "stone", "stones", "sun", "suns", "sword", "swords", "table",
            "tables", "temple", "temples", "thorn", "thorns", "thread", "threads", "tiger",
            "tigers", "tongue", "tongues", "tooth", "teeth", "tree", "trees", "trellis",
            "trellises", "trestle", "trestles", "tusk", "tusks", "valley", "valleys", "village",
            "villages", "water", "waters", "wind", "winds", "woman", "women", "wood",
            "word", "words",
        )
        norm_map = {
            "altars": "altar", "archways": "archway", "armies": "army", "arrows": "arrow", "awnings": "awning",
            "axes": "ax", "barbs": "barb", "bars": "bar", "basins": "basin", "beans": "bean",
            "beasts": "beast", "birds": "bird", "boats": "boat", "bodies": "body", "bones": "bone",
            "bundles": "bundle", "canopies": "canopy", "cars": "car", "children": "child", "claws": "claw",
            "cliffs": "cliff", "cloths": "cloth", "clouds": "cloud", "courtyards": "courtyard", "cows": "cow",
            "dippers": "dipper", "dogs": "dog", "doors": "door", "dragons": "dragon", "drops": "drop",
            "ears": "ear", "eyes": "eye", "feathers": "feather", "feet": "foot", "fires": "fire",
            "fishhooks": "fishhook", "flowers": "flower", "foods": "food", "fruits": "fruit", "gates": "gate",
            "ghosts": "ghost", "grains": "grain", "grasses": "grass", "groves": "grove", "hairs": "hair",
            "hands": "hand", "heads": "head", "hearts": "heart", "hills": "hill", "holes": "hole",
            "horses": "horse", "husbands": "husband", "inches": "inch", "insects": "insect", "javelins": "javelin",
            "kings": "king", "knives": "knife", "ladles": "ladle", "lids": "lid", "moons": "moon",
            "mortars": "mortar", "mountains": "mountain", "mouths": "mouth", "nets": "net", "oracles": "oracle",
            "parcels": "parcel", "persons": "person", "pheasants": "pheasant", "pigs": "pig", "pikes": "pike",
            "plates": "plate", "podiums": "podium", "poles": "pole", "rains": "rain", "ramps": "ramp",
            "rivers": "river", "roofs": "roof", "seals": "seal", "shells": "shell", "shelters": "shelter",
            "skins": "skin", "slings": "sling", "spears": "spear", "spoons": "spoon", "spouts": "spout",
            "stars": "star", "stems": "stem", "stones": "stone", "suns": "sun", "swords": "sword",
            "tables": "table", "teeth": "tooth", "temples": "temple", "thorns": "thorn", "threads": "thread",
            "tigers": "tiger", "tongues": "tongue", "trees": "tree", "trellises": "trellis", "trestles": "trestle",
            "tusks": "tusk", "valleys": "valley", "villages": "village", "waters": "water", "winds": "wind",
            "women": "woman", "words": "word",
        }
        pat = re.compile(r"\b(" + "|".join(high_risk) + r")\b", re.IGNORECASE)
        # Characters whose own target gloss inherently contains the matching word(s) above
        multi_gloss_inherent = set("麓谺魎魑魍斗棹膳螺璽梗万腔萬誅夭謁餉慌菩湘祥廷拱儲幀紆尹狛鍔桔鍬徹柾驀幾埜詣韋輜")
        single_gloss_inherent = set(
            "児凰土娠幹徒戌掬昆栃殻氈氷渓燵犬狗王目石禽稟稲穂童竹笹箪篠紬絨綸綺翅肌腥膚花血襖谺轡酉銜雪雲顆風飯餅馬骨魎魑魚鳥黛"
            "寅槍矢箭粒白駱村邑里"
            "鹿豆餡饅丘岡崗谷竜蛟辰龍舌"
            "亀塩瓜笛蛙鹵"
            "涅羽鳶黄黒"
            "佩刀剣歯蒼鋒青革頁髯鬚麻"
            "鼻頚頸首梳壷壺甕体森野粟黍鼠巳蛇"
            "丹瓊赤"
            "卵嗾宍庇星沙烏煙爪盾砂綴肋蛋矛雷霆霊霹靂魍鴉"
            "尼雉侍軍狢彗兵鎧帝皇武戎兎卯魔"
            "卦噎噴夫姓官服牙獣票禍薙衣"
            "壇自玄我"
            "芽萌陽篝薪蛍虹欄柴蚤勇胆東蓑貝灰膂魏蚕孫翠翡胃鮎坑緋孔穴漠亭宿舎浪涛瀾俯屈撓曲鋤束表者身耄歩蓋幌丼醬齋杜林方旬九玖寡少理訳誤謬非比較懲辟似宵卓敲撻叩打棒桿竿杞瀞河交正匡訂逆損尚裕饒卑兆牡鳳雄監旨幸抵巨鵬伯叔寿西闘忌死宗販売匹閤簞艘鈴礫祠懐恫境辺奄被蔽掩令界世剖荊茨髪翔倉庫屋舗宅郷乾干涸燥冬夏暑袢帳帖且亦京余再剰又司洛畿誕辛舅不替句需凡庸奇妙咎責侯卿弑具家峯嶺頂顚別隔顔寄逗駐秋泉原朶枝冊封捺緘届台胛茎古翁陰巷客賓中央玲瓏音奔尽走轢堵柵孕成昵痺禿黙空"
            "乏予五亘亜付代伴佑便備傭元免兼冒冤利到劾化北千午卒南危卸厭参后咫品員喜嗇囃困固国國垂壮変夢奏契奥奧奴如妻嫌嫡嫣安完宛専居差巽希庄度庶延弱彦復思恐悴意感慄懼戒換撃擢攘改攻斉斥旅旺易春昼暴望本某楽欣殷毘民求沌淘添爵留疑症発益盧相県祉秀等算紗罰羅美義考聚胡脊艱菫華萎藹虞蠱衰襲訝謂豊豪賀賽追違酪間陪雇難頻頼頽"
            "保六多察廉忍惚惟愛慮慰戚按普琲畜瞠磊福稽綻英蔵護象防髏髑"
            "七儀億典区医唐姑将尉帥式徽昭標母百禊郡"
            "乞享写務孝容属御念恭抄括搦敬欽歳結維縛虔謄願齢"
            "尊敢早炎焔焰色芻靖"
            "乗亞位単却往想疾級署行貴退"
            "耐要"
            "信公知祭系蝿蠅識飛"
            "供勾因奉已従扈捧攣故既沿献穿褒誉貫辿随"
            "串制則州志苗規"
            "今半受失戴戻支返還"
            "尺會榊測覿逅邂量"
            "井加吉名声宜称穣良駿"
            "会催友告夜嬰宣朋決逢"
            "合次真箝聡"
            "云堺曰言遠遥遼"
            "撥波"
            "向机"
            "坦夷微"
            "刹勅即寺建朕構築詔"
            "光旦曙炯燭麩"
            "堂季末殿節"
            "俱倶共宮"
            "摺畳筍賞"
            "列漕粛"
            "動撼"
            "亨仲媒幅廻斡碁竟過遡邏饐"
            "同活溌疇"
            "丸円回"
            "泊輝"
            "見鋸"
            "魁"
            "庭"
            "三鼎"
            "抗満硬"
            "並線裏裡"
            "吏宦曹柘葡雁鴨鴻"
            "平扁朝枚璧"
            "迄遙"
            "來出喬堆峨来隆"
            "雫"
            "段践踏蹂陛"
            "下左"
            "両切截"
            "充召呼喊塡填湛"
            "及引抽曳達"
            "守"
            "妹稚若"
            "昔曽高"
            "伸張"
            "与呉産諦"
            "挙育"
            "勃旭昂昇立舜薔"
            "二坪"
            "右是"
            "使慣馴"
            "軽"
            "久悠憧袁長"
            "此"
            "弘恢曼浩茫闊"
            "就摂脱連"
            "全咸悉惣揃渾皆"
            "冥昧晦暗杳濛蒙闇黎"
            "昌明"
            "上"
            "挽番転"
            "矯"
            "始孟肇"
            "重"
            "亮冴彰拓晃晰晴曖澄瞭"
            "焉"
            "申痙魘"
            "你君汝爾"
            "叭听墾沖灘爆開闢"
            "各"
            "内"
            "于伺訪"
            "升寸暮繫"
            "翌"
            "弟忽牲疲贄"
            "至館"
            "俎宰袴"
            "卜愚痴筑譜魯"
            "炭"
            "互刑剌喀善器囚彩拮煉虚"
            "恣洲皙鏃鏑騎"
            "吽拶瞑閉虫"
        )
        multi_offenders = []
        single_offenders = []
        approved_stories = []
        active_multi_word = set()
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            literal = claim["subject"]["literal"]
            cue_list = [label_texts[occ["labelClaim"]] for occ in claim["story"]["occurrences"]]
            for cue in cue_list:
                if " " in cue:
                    active_multi_word.add(cue)
            cues_txt = " ".join(cue_list)
            approved_stories.append((literal, set(cue_list), claim["claimText"]))
            found = set()
            for match in pat.finditer(claim["claimText"]):
                word = match.group(1).casefold()
                root_word = norm_map.get(word, word)
                if root_word in cues_txt or word in cues_txt:
                    continue
                if root_word == "wood" and "tree" in cues_txt:
                    continue
                if root_word == "gold" and "metal" in cues_txt:
                    continue
                if root_word == "silk" and "thread" in cue_list:
                    continue
                found.add(root_word)
            if len(found) >= 2 and literal not in multi_gloss_inherent:
                multi_offenders.append((literal, sorted(found)))
            elif len(found) == 1 and literal not in single_gloss_inherent and literal not in multi_gloss_inherent:
                single_offenders.append((literal, sorted(found)))
        self.assertEqual(multi_offenders, [], f"approved English stories with >=2 unbound high-risk false-radical words: {multi_offenders}")
        self.assertEqual(single_offenders, [], f"approved English stories with unbound high-risk false-radical word: {single_offenders}")
        # Permanent zero-unbound-multi-word-active-label guard across all active multi-word visual labels (143+ phrases).
        mw_gloss_inherent = {
            ("而", "and yet"), ("兄", "elder brother"), ("吉", "good luck"), ("蜀", "green caterpillar"),
            ("郷", "home town"), ("湯", "hot water"), ("幾", "how many"), ("袁", "long kimono"),
            ("久", "long time"), ("悠", "long time"), ("升", "measuring box"), ("尉", "military officer"),
            ("勿", "must not"), ("莫", "must not"), ("未", "not yet"), ("翁", "old man"),
            ("積", "pile up"), ("蘊", "pile up"), ("奏", "play music"), ("戌", "sign of the dog"),
            ("卯", "sign of the hare"), ("亥", "sign of the hog"), ("丑", "sign of the ox"),
            ("巳", "sign of the snake"), ("寅", "sign of the tiger"), ("連", "take along"),
            ("韋", "tanned leather"), ("万", "ten thousand"), ("萬", "ten thousand"),
            ("旬", "ten-day period"), ("雁", "wild goose"), ("鴻", "wild goose"), ("弟", "younger brother"),
        }
        mw_pat = re.compile(
            r"\b(" + "|".join(re.escape(lbl) for lbl in sorted(active_multi_word, key=len, reverse=True)) + r")\b",
            re.IGNORECASE,
        )
        mw_offenders = []
        for literal, cue_set, text in approved_stories:
            for match in mw_pat.finditer(text):
                phrase = match.group(1).casefold()
                if phrase not in cue_set and (literal, phrase) not in mw_gloss_inherent:
                    mw_offenders.append((literal, phrase))
        self.assertEqual(mw_offenders, [], f"approved English stories with unbound multi-word active visual labels: {mw_offenders}")

    def test_approved_english_stories_have_no_split_part_double_mentions(self):
        import re
        from collections import defaultdict
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        labels = {}
        for path in (root / "content/labels").glob("*.yaml"):
            claim = load(path)
            if claim.get("status") == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name":
                labels[claim["id"]] = claim["claimText"].strip().casefold()
        structures = {
            s["id"]: {o["id"]: o for o in s["occurrences"]}
            for s in load(root / "data/structures.yaml")["items"]
        }
        offenders = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            occs = claim["story"]["occurrences"]
            if not occs:
                continue
            occ_map = structures[occs[0]["structure"]]
            by_el = defaultdict(list)
            for occ in occs:
                attrs = occ_map[occ["occurrence"]].get("attributes") or {}
                if attrs.get("part") and attrs.get("element"):
                    by_el[(attrs["element"], attrs.get("number", ""))].append(labels[occ["labelClaim"]])
            low = claim["claimText"].casefold()
            for (el, _num), lbls in by_el.items():
                if len(set(lbls)) == 1 and lbls[0] and len(lbls[0]) >= 2:
                    pat = re.escape(lbls[0]) + (r"(?:s|es)?" if " " not in lbls[0] else "")
                    hits = list(re.finditer(rf"\b{pat}\b", low))
                    if len(hits) >= 2:
                        offenders.append((claim["subject"]["literal"], el, lbls[0], len(hits)))
        self.assertEqual(
            offenders,
            [],
            f"approved English stories mentioning a single split-part component label twice: {offenders}",
        )

    def test_compare_visible_cues_only_to_the_same_groups_meaning(self):
        left, right = self.card["cues"]
        self.assertEqual((left["label"], left["meaningLabel"]), ("tree", "wood"))
        self.assertNotIn("meaningLabel", right)
        report = summarize([self.card])
        self.assertEqual(report["withMatchingGroupMeaning"], 1)
        self.assertEqual((report["distinctLabels"], report["cues"]), (1, 2))

    def test_conflicts_require_a_meaning_on_the_bound_group(self):
        for form, nickname, meaning in (("王", "king", "jade; precious stone"), ("頁", "page", "head")):
            with self.subTest(form=form):
                for group in self.record["groups"]:
                    group["attributes"]["element"] = form
                self.record["components"][0]["label"] = meaning
                bindings = [("l", form, ""), ("r", form, "")]

                def report(left):
                    card = describe_card(self.record, bindings, [(left, left), (nickname, nickname)])
                    return summarize([card | {"target": {"source": EDITION}}])["meaningConflicts"]

                self.assertEqual(report(nickname), [
                    dict(character="林", group="l", cue=nickname, meaning=meaning)
                ])
                # The other occurrence has only sound evidence.
                self.assertEqual(report(meaning.split(";")[0]), [])
        self.assertEqual(summarize([self.card])["meaningConflicts"], [])  # tree and wood

    def test_material_and_head_cues_keep_the_drawn_form(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        directory = Path(__file__).resolve().parents[1] / "content/stories/en"
        for chars, form, label, cue in (
            ("琉瑠璃琥珀珊瑚瑪瑙瑕瑞環碧", "王", "visual-u7389-jade", "jade"),
            ("皇主", "王", "visual-u738b-king", "king"),
            ("題頭", "頁", "visual-u9801-head", "head"),
            ("頃顕類", "頁", "visual-u9801-page", "page"),
        ):
            for c in chars:
                with self.subTest(c=c):
                    claim = load(directory / f"story-en-u{ord(c):x}.yaml")
                    # A 玉 authored selector can explicitly map back to drawn 王.
                    drawn = [(o["crosswalk"] or {}).get("fromCodepoint", f"U+{ord(o['authoredForm']):04X}")
                             for o in claim["story"]["occurrences"] if o["labelClaim"] == label]
                    self.assertEqual(drawn, [f"U+{ord(form):04X}"])
                    self.assertRegex(claim["claimText"].casefold(), rf"\b{cue}\b")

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

    def test_approved_english_stories_have_no_third_person_pronoun_openers(self):
        import re
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        pronoun_opener = re.compile(r"^(?:He|She|They|It|His|Her|Their|Its)\b")
        offenders = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            text = claim.get("claimText", "").strip()
            if pronoun_opener.search(text):
                offenders.append((claim["subject"]["literal"], text))
        self.assertEqual(offenders, [], f"approved English stories opening with third-person pronoun: {offenders}")

    def test_approved_english_stories_have_no_generic_placeholder_actors(self):
        import gzip
        import re
        import xml.etree.ElementTree as ET
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        labels = {
            claim["id"]: claim["claimText"].strip().casefold()
            for path in sorted((root / "content/labels").glob("*.yaml"))
            for claim in (load(path),)
            if claim.get("status") == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name"
        }
        meanings = {}
        with gzip.open(root / "sources/kanjidic2-2026-332.xml.gz", "rb") as fh:
            for _, el in ET.iterparse(fh, events=("end",)):
                if el.tag == "character":
                    lit = el.findtext("literal")
                    rm = el.find("reading_meaning")
                    if rm is not None and lit:
                        for ri, rmg in enumerate(rm.findall("rmgroup"), 1):
                            mi = 0
                            for m in rmg.findall("meaning"):
                                if m.attrib.get("m_lang") is None:
                                    mi += 1
                                    meanings[(lit, ri, mi)] = (m.text or "").strip().casefold()
                    el.clear()

        generic_actor = re.compile(r"\b(?:someone|somebody|everyone|anyone|people)\b", re.IGNORECASE)
        locked_exempt = {"推"}  # pinned in data/learner/card-vocabulary-priority.json
        offenders = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            lit = claim["subject"]["literal"]
            if lit in locked_exempt:
                continue
            text = claim.get("claimText", "").strip()
            hits = generic_actor.findall(text)
            if not hits:
                continue
            story = claim["story"]
            target_gloss = ""
            if story.get("targetReference", "").startswith("kanjidic2-"):
                sel_match = re.search(r"rmgroup\[(\d+)\]/meaning\[(\d+)\]", story.get("targetSelector", ""))
                if sel_match:
                    target_gloss = meanings.get((lit, int(sel_match.group(1)), int(sel_match.group(2))), "")
            cues = {labels.get(occ["labelClaim"], "") for occ in story["occurrences"]}
            for hit in hits:
                token = hit.casefold()
                if token in target_gloss or any(token in cue for cue in cues):
                    continue
                offenders.append((lit, hit, text))
        self.assertEqual(offenders, [], f"approved English stories with generic placeholder actors: {offenders}")

    def test_approved_english_stories_have_no_slop_ly_adverbs(self):
        import gzip
        import re
        import xml.etree.ElementTree as ET
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        labels = {
            claim["id"]: claim["claimText"].strip().casefold()
            for path in sorted((root / "content/labels").glob("*.yaml"))
            for claim in (load(path),)
            if claim.get("status") == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name"
        }
        meanings = {}
        with gzip.open(root / "sources/kanjidic2-2026-332.xml.gz", "rb") as fh:
            for _, el in ET.iterparse(fh, events=("end",)):
                if el.tag == "character":
                    lit = el.findtext("literal")
                    rm = el.find("reading_meaning")
                    if rm is not None and lit:
                        for ri, rmg in enumerate(rm.findall("rmgroup"), 1):
                            mi = 0
                            for m in rmg.findall("meaning"):
                                if m.attrib.get("m_lang") is None:
                                    mi += 1
                                    meanings[(lit, ri, mi)] = (m.text or "").strip().casefold()
                    el.clear()

        slop_ly = re.compile(
            r"\b(?:quietly|gently|softly|suddenly|slowly|carefully|silently|simply|merely|"
            r"truly|really|actually|literally|clearly|vividly|fiercely|bravely|proudly|"
            r"calmly|deeply|tightly|firmly|swiftly|neatly|cleanly|steadily|boldly|keenly|"
            r"eagerly|warmly|coldly|sharply|brightly|dimly|heavily|lightly)\b",
            re.IGNORECASE,
        )
        offenders = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            lit = claim["subject"]["literal"]
            text = claim.get("claimText", "").strip()
            hits = slop_ly.findall(text)
            if not hits:
                continue
            story = claim["story"]
            target_gloss = ""
            if story.get("targetReference", "").startswith("kanjidic2-"):
                sel_match = re.search(r"rmgroup\[(\d+)\]/meaning\[(\d+)\]", story.get("targetSelector", ""))
                if sel_match:
                    target_gloss = meanings.get((lit, int(sel_match.group(1)), int(sel_match.group(2))), "")
            cues = {labels.get(occ["labelClaim"], "") for occ in story["occurrences"]}
            for hit in hits:
                token = hit.casefold()
                if token in target_gloss or any(token in cue for cue in cues):
                    continue
                offenders.append((lit, hit, text))
        self.assertEqual(offenders, [], f"approved English stories with filler -ly adverbs: {offenders}")

    def test_approved_english_stories_stay_within_16_words(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        offenders = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            text = claim.get("claimText", "").strip()
            word_count = len(text.split())
            if word_count > 16:
                offenders.append((claim["subject"]["literal"], word_count, text))
        self.assertEqual(offenders, [], f"approved English stories exceeding 16 words: {offenders}")

    def test_approved_english_stories_include_kanjidic2_target_gloss(self):
        import gzip
        import re
        import xml.etree.ElementTree as ET
        from pathlib import Path
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        meanings = {}
        with gzip.open(root / "sources/kanjidic2-2026-332.xml.gz", "rb") as fh:
            for _, el in ET.iterparse(fh, events=("end",)):
                if el.tag == "character":
                    lit = el.findtext("literal")
                    rm = el.find("reading_meaning")
                    if rm is not None and lit:
                        for ri, rmg in enumerate(rm.findall("rmgroup"), 1):
                            mi = 0
                            for m in rmg.findall("meaning"):
                                if m.attrib.get("m_lang") is None:
                                    mi += 1
                                    meanings[(lit, ri, mi)] = (m.text or "").strip()
                    el.clear()

        stop = {
            "a", "an", "the", "to", "of", "in", "on", "at", "for", "by", "with", "from",
            "be", "is", "are", "as", "or", "and", "one", "ones", "someone", "something",
            "up", "out", "off", "down", "into", "over", "back",
        }

        def has_target_gloss(text, gloss):
            if not gloss:
                return True
            tl = text.casefold()
            gl = re.sub(r"\([^)]*\)", "", gloss).strip().casefold()
            if gl and gl in tl:
                return True
            twords = set(re.findall(r"[a-z]+", tl))
            gwords = [w for w in re.findall(r"[a-z]+", gl) if w not in stop and len(w) >= 3]
            if not gwords:
                return True
            for gw in gwords:
                if gw in twords:
                    return True
                stems = {gw}
                for suf in ("s", "es", "ed", "ing", "er", "ly", "y", "e"):
                    if gw.endswith(suf) and len(gw) - len(suf) >= 3:
                        stems.add(gw[:-len(suf)])
                for st in stems:
                    for tw in twords:
                        if tw.startswith(st) and abs(len(tw) - len(st)) <= 4:
                            return True
            return False

        locked_exempt = {"果"}  # pinned in data/learner/mnemonic-recall.json ("peaches" for "fruit")
        offenders = []
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            lit = claim["subject"]["literal"]
            if lit in locked_exempt:
                continue
            story = claim["story"]
            if not story.get("targetReference", "").startswith("kanjidic2-"):
                continue
            sel_match = re.search(r"rmgroup\[(\d+)\]/meaning\[(\d+)\]", story.get("targetSelector", ""))
            if not sel_match:
                continue
            gloss = meanings.get((lit, int(sel_match.group(1)), int(sel_match.group(2))), "")
            text = claim.get("claimText", "").strip()
            if gloss and not has_target_gloss(text, gloss):
                offenders.append((lit, gloss, text))
        self.assertEqual(offenders, [], f"approved English stories missing KANJIDIC2 target gloss: {offenders}")

    def test_retired_round7b_clunky_visual_labels_stay_retired(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        retired = {
            "insert between", "spit out", "put together", "rise high",
            "at ease", "measure out", "three hooked arms", "fork in road", "what?",
        }
        root = Path(__file__).resolve().parents[1]
        offenders = []
        for path in sorted((root / "content/labels").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name":
                txt = claim.get("claimText", "").strip().casefold()
                if txt in retired:
                    offenders.append((claim["id"], claim["claimText"]))
        self.assertEqual(offenders, [], f"retired Round 7B clunky visual-name labels reappeared: {offenders}")

    def test_reviewed_semantic_component_selections_floor(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        selections = json.loads((root / "data/learner/semantic-component-selections.json").read_text(encoding="utf-8"))
        self.assertIsInstance(selections, list)
        self.assertGreaterEqual(
            len(selections),
            2095,
            f"semantic-component-selections.json regressed below 2095 items: {len(selections)}",
        )

    def test_story_stroke_binding_and_chunking_floor(self):
        from pathlib import Path
        from kanjidb.validation import _story_occurrence_strokes
        from kanjidb.yamlio import load

        root = Path(__file__).resolve().parents[1]
        structures = {s["id"]: s for s in load(root / "data/structures.yaml")["items"]}
        occ_maps = {sid: {o["id"]: o for o in s["occurrences"]} for sid, s in structures.items()}
        total_bound_strokes = 0
        # Two reviewed cards can use the whole 耆 group or its two complete
        # children. Keep a separate limit for the other stories so the extra
        # occurrence on each card cannot be spent on an unrelated character.
        layouts = {
            "嗜": ("口", 2, 3, 7, 13),
            "鰭": ("魚", 6, 7, 11, 21),
        }
        checked = set()
        other_cues = 0
        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            occs = claim["story"]["occurrences"]
            literal = claim["subject"]["literal"]
            bound = set()
            for occ in occs:
                st = structures[occ["structure"]]
                bound.update(_story_occurrence_strokes(st, occ_maps[occ["structure"]][occ["occurrence"]]))
            total_bound_strokes += len(bound)
            if literal not in layouts:
                other_cues += len(occs)
                continue
            with self.subTest(literal=literal):
                self.assertNotIn(literal, checked)
                checked.add(literal)
                left, parent, elder, sun, count = layouts[literal]
                prefix = f"kvg:{ord(literal):05x}"
                self.assertIn(
                    [(b["authoredForm"], b["occurrence"]) for b in occs],
                    ([(left, prefix + "-g1"), ("耆", f"{prefix}-g{parent}")],
                     [(left, prefix + "-g1"), ("老", f"{prefix}-g{elder}"), ("日", f"{prefix}-g{sun}")]),
                )
                self.assertEqual(bound, {f"{prefix}-s{i}" for i in range(1, count + 1)})
        self.assertEqual(checked, set(layouts))
        self.assertGreaterEqual(
            total_bound_strokes,
            41508,
            f"total unique bound strokes regressed below 41508: {total_bound_strokes}",
        )
        self.assertLessEqual(
            other_cues,
            7863 - 4,  # The two original layouts each used two groups.
            f"story cue occurrences outside 嗜 and 鰭 regressed above 7859: {other_cues}",
        )

    def test_retired_round8c_clunky_visual_labels_stay_retired(self):
        from pathlib import Path
        from kanjidb.yamlio import load

        retired = {
            "pile up", "paired legs over splashes", "use up",
            "sun over rack", "horse under dotted bars",
        }
        root = Path(__file__).resolve().parents[1]
        offenders = []
        for path in sorted((root / "content/labels").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") == "approved" and claim.get("locale") == "en" and claim.get("kind") == "visual-name":
                txt = claim.get("claimText", "").strip().casefold()
                if txt in retired:
                    offenders.append((claim["id"], claim["claimText"]))
        self.assertEqual(offenders, [], f"retired Round 8C clunky visual-name labels reappeared: {offenders}")

    def test_curated_mnemonic_vocabulary_alignment_floor(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        total = sum(
            len(json.loads((root / "data/learner" / name).read_text(encoding="utf-8"))["characters"])
            for name in ("mnemonic-examples.json", "mnemonic-context.json", "mnemonic-readings.json")
        )
        self.assertGreaterEqual(
            total,
            697,
            f"combined curated mnemonic vocabulary overlay count regressed below 697: {total}",
        )
