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
        meta_hits = []
        negated_cues = []

        for path in sorted((root / "content/stories/en").glob("*.yaml")):
            claim = load(path)
            if claim.get("status") != "approved" or claim.get("kind") != "mnemonic" or claim.get("locale") != "en":
                continue
            literal = claim["subject"]["literal"]
            text = claim["claimText"].strip()
            if not terminal_punct.search(text):
                bad_punct.append((literal, text))
            word_count = len(text.split())
            if word_count < 10:
                too_short.append((literal, text))
            if word_count > 45:
                too_long.append((literal, word_count, text))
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

        self.assertEqual(bad_punct, [], f"approved English stories missing terminal punctuation: {bad_punct}")
        self.assertEqual(too_short, [], f"approved English stories shorter than 10 words: {too_short}")
        self.assertEqual(too_long, [], f"approved English stories longer than 45 words: {too_long}")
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
        high_risk = (
            "hand", "hands", "water", "fire", "wood", "wooden", "metal", "gold", "golden",
            "stone", "stones", "tree", "trees", "mouth", "eye", "eyes", "ear", "ears",
            "foot", "feet", "child", "children", "dog", "dogs", "bird", "birds",
            "rice", "sun", "moon", "rain", "thread", "cloth", "skin", "door", "gate",
            "car", "boat", "knife", "mountain", "roof", "plate", "shell", "jade", "bone",
            "blood", "horse", "cow", "sheep", "pig", "fish", "insect", "bamboo", "grass",
            "flower", "king", "woman", "heart", "soil", "ice", "wind", "snow", "cloud",
            "roofed", "wooded", "watery", "fiery", "stony", "snowy", "windy", "rainy",
            "cloudy", "icy", "doorway", "doorways", "gateway", "gateways", "sunlit",
            "moonlit", "foothill", "foothills", "handful", "handfuls", "eyebrow",
            "eyebrows", "footprint", "footprints", "rooftop", "rooftops",
            "flesh", "spear", "spears", "grain", "grains", "altar", "altars",
            "cliff", "cliffs", "net", "nets", "arrow", "arrows", "tiger", "tigers",
            "white", "village", "villages", "villager", "villagers",
            "deer", "bean", "beans", "hill", "hills",
            "valley", "valleys", "dragon", "dragons", "tongue", "tongues",
            "salt", "flute", "flutes", "frog", "frogs",
            "turtle", "turtles", "melon", "melons", "tile", "tiles",
            "cart", "carts",
            "black", "yellow", "drum", "drums", "feather", "feathers",
            "blue", "page", "pages", "tooth", "teeth", "leather", "hemp",
            "beard", "beards", "sword", "swords",
            "horn", "horns", "nose", "noses", "neck", "necks", "hair", "hairs",
            "jar", "jars", "body", "bodies", "forest", "forests", "field", "fields",
            "millet", "mouse", "mice", "snake", "snakes",
            "red", "silk",
            "book", "books", "egg", "eggs", "fruit", "fruits", "star", "stars",
            "rib", "ribs", "sand", "shield", "shields", "smoke",
            "claw", "claws", "halberd", "halberds", "meat",
            "crow", "crows", "thunder", "spirit", "spirits",
            "ax", "axes", "broom", "brooms", "demon", "demons", "ghost", "ghosts",
            "spoon", "spoons", "wheat", "nun", "nuns", "pheasant", "pheasants", "samurai",
            "army", "armies", "badger", "badgers", "comet", "comets", "mortar", "mortars",
            "soldier", "soldiers", "armor", "ladle", "ladles", "incense",
            "emperor", "emperors", "warrior", "warriors", "rabbit", "rabbits",
            "barb", "barbs", "circuit", "circuits", "fishhook", "fishhooks",
            "heavens", "javelin", "javelins", "locket", "lockets",
            "oracle", "oracles", "phosphorus", "sickness",
            "strider", "striders", "trestle", "trestles", "yawn", "yawns",
            "fringe", "fringes", "ramp", "ramps", "sling", "slings",
            "inch", "inches", "tassel", "tassels", "spout", "spouts",
            "trellis", "trellises", "stairs", "canopy", "canopies",
            "clothing", "strength", "beast", "beasts",
            "retainer", "retainers", "surname", "surnames", "tusk", "tusks",
            "dipper", "dippers", "ballot", "ballots", "bureaucrat", "bureaucrats",
            "divination", "calamity", "calamities", "husband", "husbands",
            "mow", "choke",
            "clouds", "podium", "podiums", "bust", "busts", "mysterious",
            "oneself", "ego", "egos", "pike", "pikes",
            "sprout", "sprouts", "snout", "snouts", "radiant",
            "fishing", "fisherman", "fishermen", "fishmonger",
            "sunrise", "sunset", "sunburn", "sunshine",
            "campfire", "firewood", "firefly",
            "raindrop", "raindrops", "rainbow",
            "cloudless", "doorstep", "earring",
            "handrail", "handmade", "blacksmith", "flagstones",
            "barefoot", "footsteps", "footbridge", "footpath", "underfoot",
            "limestone", "milestone", "headstone",
            "trailhead", "headland", "headline", "hilltop",
            "homestead", "homesteads", "flea", "fleas",
            "boats", "bones", "cars", "cows", "doors", "downhill", "flowers", "gates",
            "hearts", "horses", "indoor", "indoors", "insects", "kings", "knives",
            "mountains", "mouths", "outdoor", "outdoors", "pigs", "plates",
            "riverbank", "rivers", "riverside", "roofs", "shells", "thunderous",
            "uphill", "women", "courage",
            "ascend", "barracks", "battlefield", "battlefields", "bookshelf", "bookshelves",
            "bookshop", "borough", "cloudburst", "cobblestone", "cobblestones", "dollar",
            "doorbell", "doorframe", "doorman", "doormat", "eardrum", "earpiece", "earrings",
            "east", "eight", "eyelash", "eyelid", "eyelids", "eyesight", "firelight", "fireworks",
            "gatekeeper", "gatepost", "gateposts", "goldfish", "grassland", "grasslands", "grassy",
            "gravestone", "handkerchief", "handshake", "handwoven", "handwriting", "headache",
            "headgear", "headlamp", "headwind", "heartache", "heartbeat", "heartfelt", "hillsides",
            "horseback", "horseman", "horsemen", "horseshoe", "knoll", "moonlight", "mountainous",
            "mountainside", "notebooks", "overcast", "perish", "plough", "raincoat", "rainfall",
            "rainstorm", "riverbanks", "riverbed", "riversides", "sandstone", "shellfish", "smoky",
            "snowfall", "snowflake", "snowflakes", "snowstorm", "starfish", "starry", "stonework",
            "summon", "sunbeam", "sunbeams", "sunlight", "tome", "treetop", "treetops", "twenty",
            "waterfall", "waterfront", "waterproof", "waterway", "waterways", "whirlwind",
            "windmill", "windstorm", "windswept", "woodland", "woodlands",
            "anthill", "ashes", "backdoor", "backbone", "barehanded", "bellflower",
            "bellflowers", "birdcage", "birdsong", "blackbird", "bloodshed", "bloodstained",
            "bloodstream", "bloody", "bluebird", "bonfire", "bonfires", "boxwood", "bulldog",
            "catfish", "cauliflower", "cheekbone", "collarbone", "courageous", "cowbell",
            "cowboy", "cowhide", "cowshed", "dockhand", "dockhands", "doghouse", "doorknob",
            "doorknobs", "doorsteps", "driftwood", "earlobe", "earlobes", "earplugs", "earshot",
            "eyeball", "eyeballs", "eyeglass", "eyeglasses", "eyelashes", "eyewitness",
            "firearm", "firearms", "firefighter", "firefighters", "fireplace", "fishbowl",
            "fishnet", "fishpond", "floodgate", "floodgates", "flowerbed", "flowerpot",
            "flowerpots", "footfall", "footfalls", "footloose", "footstep", "footstool",
            "freshwater", "gemstones", "grandchild", "grandchildren", "headlong",
            "headquarters", "kingdom", "kingfisher", "lidded", "mountaineer", "scenery",
            "silkworm", "silky", "snowbound", "songbird", "stomach", "stomachs", "stoneware",
            "sunflower", "sunflowers", "toothed", "watchdog", "wildfire", "wildfires",
            "wildflower", "wildflowers", "woodcutter",
            "cottage", "cottages", "pit", "pits", "scarlet",
            "desert", "deserts", "hole", "holes", "shelter", "sheltered", "shelters",
            "inn", "inns", "pavilion", "pavilions", "waves",
            "bend", "bends",
            "capture", "captures", "plow", "plows",
            "archway", "archways", "bundle", "bundles", "chart", "charts",
            "goldsmith", "goldmine", "marigold", "grasshopper", "grasshoppers",
            "hardwood", "plywood", "redwood", "seawater", "saltwater", "groundwater",
            "awning", "awnings", "big", "direction", "directions", "food", "foods",
            "grove", "groves", "lid", "lids", "moreover", "person", "persons",
            "private", "self", "walk", "walks", "word", "words",
            "compare", "compares", "evening", "evenings", "few", "mistake", "mistakes",
            "nine", "punish", "punishes", "reason", "reasons", "resemble", "resembles",
            "table", "tables", "ten",
            "abundant", "chieftain", "chieftains", "correct", "corrects", "craft", "crafts",
            "damage", "damages", "dawdle", "dawdles", "death", "deaths", "delicious",
            "esteem", "esteems", "fight", "fights", "gigantic", "happiness", "longevity",
            "lowly", "male", "males", "mingle", "mingles", "omen", "omens",
            "oversee", "oversees", "pole", "poles", "religion", "religions", "resist", "resists",
            "reverse", "reverses", "river", "sell", "sells", "strike", "strikes",
            "talent", "talents", "uncle", "uncles", "west",
            "boundaries", "boundary", "command", "commands", "conceal", "conceals",
            "cover", "covers", "divide", "divides", "permission", "permissions",
            "small", "someone", "thorn", "thorns", "world", "worlds",
            "feathered", "head", "heads",
            "home", "homes", "shop", "shops", "soar", "soars",
            "sunny", "warehouse", "warehouses",
            "dries", "dry",
            "plump", "tailor", "tailors",
            "winter", "winters",
            "summer", "summers",
            "craftsperson", "notebook", "spirited",
            "bar", "bars", "again", "born", "director", "directors", "spicy",
            "surplus", "surpluses", "capital", "capitals", "ruler", "rulers", "also",
            "whereupon", "disobedient", "doubtful", "exit", "exits", "juvenile", "juveniles",
            "possibly", "void", "voids", "ability", "abilities", "benefit", "benefits",
            "dedicate", "dedicates", "ignorance", "mister", "misters", "nothingness",
            "rat", "rats", "tenacious", "uncommon", "unlucky", "verbose", "accomplished",
            "ban", "bans", "betray", "betrays", "contend", "contends", "contrary",
            "disperse", "disperses", "exhaust", "exhausts", "forever", "harm", "harms",
            "herbs", "melancholy", "outstanding", "rendezvous", "responsibility", "responsibilities",
            "senility", "softening", "tan", "tans", "thirty", "thirties", "tribe", "tribes",
            "tripod", "tripods", "virtuous", "curriculum", "curriculums", "desire", "desires",
            "fowl", "fowls", "guidepost", "guideposts", "marquis", "marquises", "mixed",
            "pills", "prudence", "quantity", "quantities", "regiment", "regiments",
            "renowned", "somebody", "sorcerer", "sorcerers", "system", "systems",
            "turmoil", "tyrannize", "tyrannizes",
            "alike", "father", "fathers", "negative",
            "exchange", "exchanges", "phrase", "phrases",
            "demand", "demands", "ordinary", "strange",
            "blame", "blames", "lord", "lords",
            "tool", "tools", "assembly", "assemblies",
            "deserted", "timetable", "timetables", "hairline", "hairlines",
            "smokehouse", "smokehouses", "bathhouse", "bathhouses",
            "house", "houses", "summit", "summits", "separate", "separates",
            "face", "faces", "stop", "stops",
            "autumn", "autumns",
            "spring", "springs",
            "meadow", "meadows",
            "branch", "branches",
            "mistaken", "mistaking", "plated", "plating",
            "sweet", "sweets", "volume", "volumes", "walked", "walking",
            "arrive", "arrives", "late", "seal", "seals",
            "blade", "blades", "stand", "stands",
            "old", "stem", "stems",
            "shade", "shades",
            "market", "markets",
            "lane", "lanes",
            "guest", "guests",
            "stranger", "strangers", "boast", "boasts",
            "center", "centers", "sound", "sounds",
            "run", "runs", "fence", "fences", "become", "becomes",
            "empty", "display", "displays",
            "accompany", "accompanies", "address", "addresses", "arrival", "arrivals", "art", "asia",
            "assemble", "assembles", "assist", "assists", "astray", "attach", "attaches", "attack",
            "attacks", "baron", "barons", "beauty", "beauties", "beforehand", "bountiful", "calculate",
            "calculates", "cavity", "cavities", "certain", "change", "changes", "chaos", "char",
            "chars", "chase", "chases", "chop", "chops", "commandment", "commandments", "committee",
            "committees", "commoner", "commoners", "completion", "completions", "concurrently", "congratulations", "convenience",
            "conveniences", "country", "countries", "criminal", "criminals", "cub", "cubs", "curiosity",
            "dangerous", "decline", "declines", "degrees", "departure", "departures", "descendants", "detain",
            "detains", "dice", "dices", "difference", "differences", "difficult", "dislike", "dislikes",
            "doubt", "doubts", "dream", "dreams", "droop", "droops", "easy", "emotion",
            "emotions", "empress", "empresses", "equal", "equip", "equips", "excel", "excels",
            "excuse", "excuses", "expert", "experts", "false", "fear", "fears", "five",
            "flourishing", "foreign", "gauze", "goods", "graduate", "graduates", "great", "guy",
            "guys", "harden", "hardens", "hire", "hires", "hope", "hopes", "hut",
            "huts", "idea", "ideas", "interior", "interval", "intervals", "justice", "justices",
            "lad", "lads", "lamb", "lambs", "likeness", "likenesses", "member", "members",
            "miserly", "music", "mutual", "noon", "north", "origin", "origins", "outburst",
            "outbursts", "overpowering", "participate", "participates", "penalty", "penalties", "people", "pledge",
            "pledges", "prefecture", "prefectures", "products", "profit", "profits", "prolong", "prolongs",
            "quandary", "quandaries", "reject", "rejects", "rejoice", "rejoices", "relax", "relaxes",
            "relaxed", "repeatedly", "replace", "replaces", "request", "requests", "reside", "resides",
            "resume", "resumes", "risk", "risks", "robust", "scarce", "select", "selects",
            "son", "sons", "south", "southeast", "span", "spans", "specialty", "specialties",
            "spine", "spines", "splendor", "springtime", "substitute", "substitutes", "symptom", "symptoms",
            "think", "thinks", "thousand", "trip", "trips", "villain", "villains", "violet",
            "violets", "visor", "visors", "weak", "welfare", "wholesale", "wife",
            "many", "protect", "protects", "six", "stare", "stares", "unravel", "unravels",
            "awaken", "awakens", "bargain", "bargains", "bestow", "bestows", "blessing", "blessings",
            "coffer", "coffers", "comfort", "comforts", "consider", "considers", "diverge", "diverges",
            "elephant", "elephants", "endure", "endures", "guess", "guesses", "hero", "heroes",
            "livestock", "love", "loves", "memorize", "memorizes", "prophecy", "prophecies", "relatives",
            "skull", "skulls", "storehouse", "storehouses", "stunned", "universal", "utmost",
            "district", "districts", "seven", "hundred", "hundreds", "mother", "mothers", "wives",
            "sovereign", "sovereigns", "signpost", "signposts", "carrier", "carriers", "badge", "badges",
            "ceremony", "ceremonies", "commander", "commanders", "leader", "leaders", "doctor", "doctors",
            "officer", "officers", "prison", "prisons", "lodge", "lodges", "crossroads", "china",
            "shining",
            "respect", "respects", "enjoy", "enjoys", "parallel", "tie", "ties", "beg",
            "begs", "contain", "contains", "wish", "wishes", "enter", "enters", "fighting",
            "age", "ages", "belong", "belongs", "copy", "copies", "task", "tasks",
            "letters", "flame", "flames", "revered", "early", "hay", "peaceful", "ward",
            "wards", "color", "colors", "daring", "granary", "granaries",
            "everything", "farmers", "precious", "proclaim", "proclaims", "rank", "ranks", "retreat",
            "retreats", "signature", "signatures", "simple", "thought", "thoughts", "journey", "journeys",
            "rapidly", "ride", "rides",
            "teahouse", "teahouses", "housekeeping", "craftsman", "craftsmen", "dried", "enduring", "audience",
            "audiences", "need", "needs", "needed",
            "public", "know", "knows", "lineage", "lineages", "lofty", "trust", "trusts",
            "ritual", "rituals", "sash", "sashes", "forearm", "forearms", "fiber", "fibers",
            "fly", "flies",
            "complete", "completes", "already", "cause", "causes", "friends", "bent", "follow",
            "follows", "offer", "offers", "pierce", "pierces", "praise", "praises",
            "resolve", "resolves", "seedling", "seedlings", "rule", "rules", "steward", "stewards",
            "skewer", "skewers", "province", "provinces", "standard", "standards", "court", "courts",
            "support", "supports", "now", "receive", "receives", "lose", "loses", "return",
            "returns", "half", "halves",
            "path", "paths", "pennant", "pennants", "why", "sacred", "measure", "measures",
            "meet", "meets",
            "visiting", "stride", "strides", "voice", "voices", "name", "names", "add",
            "adds", "well", "wells", "good",
            "meeting", "meetings", "baby", "babies", "decide", "decides", "night", "nights",
            "friend", "announce", "announces",
            "middle", "arms", "fast", "next", "fit", "fits", "true",
            "closing", "tell", "tells", "parcel", "parcels", "distant", "say", "says",
            "waters", "crossbar", "crossbars", "barbed", "grandfather", "grandfathers", "drummed",
            "facing", "brimming", "linen", "desk", "desks",
            "rush", "rushes", "stern", "level", "levels", "delicate",
            "temple", "temples", "instant", "build", "builds", "imperial",
            "dawn", "dawns", "light", "lights", "basin", "basins",
            "hall", "halls", "tip", "tips", "season", "seasons",
            "palace", "palaces", "together", "upright",
            "prize", "prizes", "fold", "folds", "shoot", "shoots",
            "row", "rows", "rowed", "rowing", "quietly", "solemn",
            "yield", "yields", "yielded", "yielding", "manage", "manages", "managed", "managing",
            "move", "moves", "moved", "moving",
            "scroll", "scrolls", "scrolled", "scrolling", "end", "ends", "ended", "ending",
            "go", "goes", "going",
            "same", "tender", "lively",
            "visitor", "visitors", "round", "rounds", "rounded", "rounding",
            "bullseye", "bullseyes", "polearm", "polearms", "overnight", "bearded", "shines", "shine",
            "shone", "miser", "misers",
            "see", "sees", "saw", "seeing", "settle", "settles", "settled", "settling",
            "other", "others",
            "courtyard", "courtyards",
            "three", "magistrate", "magistrates",
            "hard", "full",
            "hillside", "line", "lines", "lined", "lining",
            "wild", "official", "officials",
            "flat", "flats", "morning", "mornings",
            "far", "because",
            "come", "comes", "came", "coming", "high",
            "drop", "drops", "dropped", "dropping",
            "step", "steps", "stepped", "stepping",
            "happy", "happily", "runaway", "runaways", "protective", "protected", "protecting", "loft",
            "lofts", "arch", "arches", "arched", "arching",
            "left", "below",
            "farmer",
            "prized",
            "cut", "cuts", "cutting", "both",
            "fill", "fills", "filled", "filling", "call", "calls", "called", "calling",
            "pull", "pulls", "pulled", "pulling", "reach", "reaches", "reached", "reaching",
            "guard", "guards", "guarded", "guarding",
            "young", "broad",
            "once", "tall",
            "stretch", "stretches", "stretched", "stretching", "which",
            "give", "gives", "gave", "given", "giving",
            "raise", "raises", "raised", "raising",
            "rise", "rises", "rose", "risen", "rising",
            "two",
            "right", "rights",
            "single",
            "use", "uses", "used", "using",
            "breastplate", "breastplates", "drooping", "drooped", "respected", "respecting", "respectful", "teller",
            "tellers", "centered", "centering", "runoff", "runoffs", "bundled", "bundling", "lightly",
            "midline",
            "whole",
            "long",
            "this",
            "wide", "wider", "widest",
            "past",
            "take", "takes", "took", "taken", "taking",
            "all",
            "dark", "darker", "darkest", "darkness",
            "bright", "brighter", "brightest", "brightly",
            "above",
            "turn", "turns", "turned", "turning",
            "straight", "straighten", "straightens", "straightened", "straightening",
            "begin", "begins", "began", "begun", "beginning",
            "heavy", "heavier", "heaviest", "heavily",
            "clear", "clears", "cleared", "clearing", "clearly", "clearest",
            "how",
            "have", "has", "had", "having",
            "you", "your", "yours", "yourself",
            "open", "opens", "opened", "opening", "openly",
            "each",
            "inside",
            "spanning", "drumhead", "widen", "widens", "comparing", "comparison", "storyteller", "storytellers",
            "hearty", "lighthearted", "newborn", "newborns", "visit", "visits", "tanned", "breakfast",
            "twilight", "daylight", "highlight", "highlights", "measuring", "measured", "measurement", "measurements",
            "fasten", "fastens", "fastened", "fastening", "steadfast",
            "ceremonial",
            "completely", "truly", "standing", "shaded", "shady", "following", "seasoned",
            "rushing", "striding", "sealed", "returning", "folded", "folding", "fearless",
            "younger", "dedicated", "rider", "offering", "exhausted", "thoughtful", "instantly", "announcer",
            "runner", "running", "winding", "tied", "endless", "builder", "builders", "building",
            "friendly", "numbered", "soaring", "tripping", "arrived", "arriving", "commanding", "covered",
            "fired", "fully",
            "hardened", "later", "manager", "naming", "prisoner", "trusted", "wildly", "newly",
            "divided", "dividing", "earlier", "easily", "entering", "higher", "hoping", "colored",
            "colorful", "bending", "betrayed", "chasing", "chopping", "armory",
            "musical", "seasonal", "seasoning", "foolish", "charred", "knowing", "lighting", "loving",
            "nightly", "opener", "peacefully", "ruling", "sandy", "selfless", "shading", "shoppers",
            "solemnly", "sprouted", "sprouting", "stretchy", "striking", "summons", "telling", "thorny",
            "tiled", "tribal", "trusting",
            "charcoal", "charring", "seer", "seers", "seen", "highest", "graduation", "graduated",
            "graduating", "scarecrow", "scarecrows",
            "armored", "assembled", "belonging", "blaming", "boastful", "boasting", "branched", "brighten",
            "caller", "canopied", "captured", "capturing", "caused", "chased", "coloring", "comforting",
            "concealed", "container", "contending", "crafted", "dangerously", "decided", "deciding", "diverging",
            "doubted", "emotional", "empties", "emptiness", "enjoying", "exchanging", "excusing", "fearing",
            "fringed", "goodness", "handed", "handing", "hardest", "harmless", "inching", "ladling",
            "leveling", "lodged", "lodging", "longer", "longest", "loved", "lovely", "memorizing",
            "metals", "movement", "mutually", "needing", "nosing", "phrasing", "plumpest", "punishment",
            "receiving", "rejoicing", "resembling", "riding", "rightful", "risked", "rushed", "salty",
            "sanding", "selfish", "selling", "separating", "settlement", "settlers", "sheepish", "shielded",
            "skinned", "smaller", "smoked", "soiled", "soundly", "spoonful", "springing", "stopper",
            "stopping", "summoned", "tailored", "tailoring", "tasseled", "tenderly", "thinkers", "threaded",
            "thundering", "thunders", "trusty", "wholly", "winds", "wording", "worldly", "youngest",
            "courthouse", "hallway", "sandbar", "skyline", "skyward", "arrowhead", "lighthouse", "halfway",
            "close", "closed", "closes", "closely", "closer", "closest", "everyone",
        )
        norm_map = {
            "hands": "hand", "wooden": "wood", "golden": "gold", "stones": "stone",
            "trees": "tree", "eyes": "eye", "ears": "ear", "feet": "foot",
            "children": "child", "dogs": "dog", "birds": "bird",
            "roofed": "roof", "wooded": "tree", "watery": "water", "fiery": "fire",
            "stony": "stone", "snowy": "snow", "windy": "wind", "rainy": "rain",
            "cloudy": "cloud", "icy": "ice", "doorway": "door", "doorways": "door",
            "gateway": "gate", "gateways": "gate", "sunlit": "sun", "moonlit": "moon",
            "foothill": "foot", "foothills": "foot", "handful": "hand", "handfuls": "hand",
            "eyebrow": "eye", "eyebrows": "eye", "footprint": "foot", "footprints": "foot",
            "rooftop": "roof", "rooftops": "roof",
            "spears": "spear", "grains": "grain", "altars": "altar",
            "cliffs": "cliff", "nets": "net", "arrows": "arrow", "tigers": "tiger",
            "villages": "village", "villager": "village", "villagers": "village",
            "beans": "bean", "hills": "hill", "valleys": "valley",
            "dragons": "dragon", "tongues": "tongue",
            "flutes": "flute", "frogs": "frog", "turtles": "turtle",
            "melons": "melon", "tiles": "tile", "carts": "cart",
            "drums": "drum", "feathers": "feather",
            "pages": "page", "teeth": "tooth", "beards": "beard", "swords": "sword",
            "horns": "horn", "noses": "nose", "necks": "neck", "hairs": "hair",
            "jars": "jar", "bodies": "body", "forests": "forest", "fields": "field",
            "mice": "mouse", "snakes": "snake",
            "books": "book", "eggs": "egg", "fruits": "fruit", "stars": "star",
            "ribs": "rib", "shields": "shield", "claws": "claw", "halberds": "halberd",
            "crows": "crow", "spirits": "spirit",
            "axes": "ax", "brooms": "broom", "demons": "demon", "ghosts": "ghost",
            "spoons": "spoon", "nuns": "nun", "pheasants": "pheasant", "armies": "army",
            "badgers": "badger", "comets": "comet", "mortars": "mortar", "soldiers": "soldier",
            "ladles": "ladle", "emperors": "emperor", "warriors": "warrior", "rabbits": "rabbit",
            "barbs": "barb", "circuits": "circuit", "fishhooks": "fishhook",
            "javelins": "javelin", "lockets": "locket", "oracles": "oracle",
            "striders": "strider", "trestles": "trestle", "yawns": "yawn",
            "fringes": "fringe", "ramps": "ramp", "slings": "sling",
            "inches": "inch", "tassels": "tassel", "spouts": "spout",
            "trellises": "trellis", "canopies": "canopy", "beasts": "beast",
            "retainers": "retainer", "surnames": "surname", "tusks": "tusk",
            "dippers": "dipper", "ballots": "ballot", "bureaucrats": "bureaucrat",
            "calamities": "calamity", "husbands": "husband",
            "clouds": "cloud", "podiums": "podium", "busts": "bust",
            "egos": "ego", "pikes": "pike",
            "sprouts": "sprout", "snouts": "snout",
            "fishing": "fish", "fisherman": "fish", "fishermen": "fish", "fishmonger": "fish",
            "sunrise": "sun", "sunset": "sun", "sunburn": "sun", "sunshine": "sun",
            "campfire": "fire", "firewood": "fire", "firefly": "fire",
            "raindrop": "rain", "raindrops": "rain", "rainbow": "rain",
            "cloudless": "cloud", "doorstep": "door", "earring": "ear",
            "handrail": "hand", "handmade": "hand", "blacksmith": "black", "flagstones": "stone",
            "barefoot": "foot", "footsteps": "foot", "footbridge": "foot", "footpath": "foot", "underfoot": "foot",
            "limestone": "stone", "milestone": "stone", "headstone": "stone",
            "trailhead": "head", "headland": "head", "headline": "head", "hilltop": "hill",
            "homesteads": "homestead", "fleas": "flea",
            "boats": "boat", "bones": "bone", "cars": "car", "cows": "cow",
            "doors": "door", "downhill": "hill", "flowers": "flower", "gates": "gate",
            "hearts": "heart", "horses": "horse", "indoor": "door", "indoors": "door",
            "insects": "insect", "kings": "king", "knives": "knife", "mountains": "mountain",
            "mouths": "mouth", "outdoor": "door", "outdoors": "door", "pigs": "pig",
            "plates": "plate", "riverbank": "river", "rivers": "river", "riverside": "river",
            "roofs": "roof", "shells": "shell", "thunderous": "thunder", "uphill": "hill",
            "women": "woman",
            "battlefield": "field", "battlefields": "field", "bookshelf": "book",
            "bookshelves": "book", "bookshop": "book", "cloudburst": "cloud",
            "cobblestone": "stone", "cobblestones": "stone", "doorbell": "door",
            "doorframe": "door", "doorman": "door", "doormat": "door", "eardrum": "ear",
            "earpiece": "ear", "earrings": "ear", "eyelash": "eye", "eyelid": "eye",
            "eyelids": "eye", "eyesight": "eye", "firelight": "fire", "fireworks": "fire",
            "gatekeeper": "gate", "gatepost": "gate", "gateposts": "gate", "goldfish": "fish",
            "grassland": "grass", "grasslands": "grass", "grassy": "grass", "gravestone": "stone",
            "handkerchief": "hand", "handshake": "hand", "handwoven": "hand",
            "handwriting": "hand", "headache": "head", "headgear": "head", "headlamp": "head",
            "headwind": "head", "heartache": "heart", "heartbeat": "heart", "heartfelt": "heart",
            "hillsides": "hill", "horseback": "horse", "horseman": "horse", "horsemen": "horse",
            "horseshoe": "horse", "moonlight": "moon", "mountainous": "mountain",
            "mountainside": "mountain", "notebooks": "book", "overcast": "cloud",
            "raincoat": "rain", "rainfall": "rain", "rainstorm": "rain", "riverbanks": "river",
            "riverbed": "river", "riversides": "river", "sandstone": "stone", "shellfish": "fish",
            "smoky": "smoke", "snowfall": "snow", "snowflake": "snow", "snowflakes": "snow",
            "snowstorm": "snow", "starfish": "fish", "starry": "star", "stonework": "stone",
            "sunbeam": "sun", "sunbeams": "sun", "sunlight": "sun", "treetop": "tree",
            "treetops": "tree", "waterfall": "water", "waterfront": "water",
            "waterproof": "water", "waterway": "water", "waterways": "water", "whirlwind": "wind",
            "windmill": "wind", "windstorm": "wind", "windswept": "wind", "woodland": "tree",
            "woodlands": "tree",
            "anthill": "hill", "backdoor": "door", "backbone": "bone", "barehanded": "hand",
            "bellflower": "flower", "bellflowers": "flower", "birdcage": "bird",
            "birdsong": "bird", "blackbird": "bird", "bloodshed": "blood",
            "bloodstained": "blood", "bloodstream": "blood", "bloody": "blood",
            "bluebird": "bird", "bonfire": "fire", "bonfires": "fire", "boxwood": "tree",
            "bulldog": "dog", "catfish": "fish", "cauliflower": "flower", "cheekbone": "bone",
            "collarbone": "bone", "courageous": "courage", "cowbell": "cow", "cowboy": "cow",
            "cowhide": "cow", "cowshed": "cow", "dockhand": "hand", "dockhands": "hand",
            "doghouse": "dog", "doorknob": "door", "doorknobs": "door", "doorsteps": "door",
            "driftwood": "tree", "earlobe": "ear", "earlobes": "ear", "earplugs": "ear",
            "earshot": "ear", "eyeball": "eye", "eyeballs": "eye", "eyeglass": "eye",
            "eyeglasses": "eye", "eyelashes": "eye", "eyewitness": "eye", "firearm": "fire",
            "firearms": "fire", "firefighter": "fire", "firefighters": "fire",
            "fireplace": "fire", "fishbowl": "fish", "fishnet": "fish", "fishpond": "fish",
            "floodgate": "gate", "floodgates": "gate", "flowerbed": "flower",
            "flowerpot": "flower", "flowerpots": "flower", "footfall": "foot",
            "footfalls": "foot", "footloose": "foot", "footstep": "foot", "footstool": "foot",
            "freshwater": "water", "gemstones": "stone", "grandchildren": "grandchild",
            "headlong": "head", "headquarters": "head", "kingdom": "king",
            "kingfisher": "king", "lidded": "lid", "mountaineer": "mountain",
            "silkworm": "silk", "silky": "silk", "snowbound": "snow", "songbird": "bird",
            "stomachs": "stomach", "stoneware": "stone", "sunflower": "sun",
            "sunflowers": "sun", "toothed": "tooth", "watchdog": "dog", "wildfire": "fire",
            "wildfires": "fire", "wildflower": "flower", "wildflowers": "flower",
            "woodcutter": "tree",
            "cottages": "cottage", "pits": "pit",
            "deserts": "desert", "holes": "hole", "sheltered": "shelter", "shelters": "shelter",
            "inns": "inn", "pavilions": "pavilion",
            "bends": "bend",
            "captures": "capture", "plow": "plough", "plows": "plough",
            "archways": "archway", "bundles": "bundle", "charts": "chart",
            "goldsmith": "gold", "goldmine": "gold", "marigold": "gold",
            "grasshopper": "grass", "grasshoppers": "grass",
            "hardwood": "tree", "plywood": "tree", "redwood": "tree",
            "seawater": "water", "saltwater": "water", "groundwater": "water",
            "awnings": "awning", "directions": "direction", "foods": "food",
            "groves": "grove", "lids": "lid", "persons": "person",
            "walks": "walk", "words": "word",
            "compares": "compare", "evenings": "evening", "mistakes": "mistake",
            "punishes": "punish", "reasons": "reason", "resembles": "resemble",
            "tables": "table",
            "chieftains": "chieftain", "corrects": "correct", "crafts": "craft",
            "damages": "damage", "dawdles": "dawdle", "deaths": "death",
            "esteems": "esteem", "fights": "fight", "males": "male",
            "mingles": "mingle", "omens": "omen", "oversees": "oversee",
            "poles": "pole", "religions": "religion", "resists": "resist",
            "reverses": "reverse", "sells": "sell", "strikes": "strike",
            "talents": "talent", "uncles": "uncle",
            "boundaries": "boundary", "commands": "command", "conceals": "conceal",
            "covers": "cover", "divides": "divide", "permissions": "permission",
            "thorns": "thorn", "worlds": "world",
            "feathered": "feather", "heads": "head",
            "homes": "home", "shops": "shop", "soars": "soar",
            "sunny": "sun", "warehouses": "warehouse",
            "dries": "dry",
            "tailors": "tailor",
            "winters": "winter",
            "summers": "summer",
            "craftsperson": "person", "notebook": "book", "spirited": "spirit",
            "bars": "bar", "directors": "director", "surpluses": "surplus",
            "capitals": "capital", "rulers": "ruler",
            "exits": "exit", "juveniles": "juvenile", "voids": "void",
            "abilities": "ability", "benefits": "benefit", "dedicates": "dedicate",
            "misters": "mister", "rats": "rat", "bans": "ban", "betrays": "betray",
            "contends": "contend", "disperses": "disperse", "exhausts": "exhaust",
            "harms": "harm", "responsibilities": "responsibility", "tans": "tan",
            "thirties": "thirty", "tribes": "tribe", "tripods": "tripod",
            "curriculums": "curriculum", "desires": "desire", "fowls": "fowl",
            "guideposts": "guidepost", "marquises": "marquis", "quantities": "quantity",
            "regiments": "regiment", "sorcerers": "sorcerer", "systems": "system",
            "tyrannizes": "tyrannize",
            "fathers": "father", "exchanges": "exchange", "phrases": "phrase",
            "demands": "demand", "blames": "blame", "lords": "lord",
            "tools": "tool", "assemblies": "assembly",
            "deserted": "desert",
            "timetable": "table", "timetables": "table",
            "hairline": "hair", "hairlines": "hair",
            "smokehouse": "smoke", "smokehouses": "smoke",
            "bathhouse": "house", "bathhouses": "house",
            "houses": "house", "summits": "summit", "separates": "separate",
            "faces": "face", "stops": "stop",
            "autumns": "autumn",
            "springs": "spring",
            "meadows": "meadow",
            "branches": "branch",
            "mistaken": "mistake", "mistaking": "mistake",
            "plated": "plate", "plating": "plate",
            "sweets": "sweet", "volumes": "volume",
            "walked": "walk", "walking": "walk",
            "arrives": "arrive", "seals": "seal",
            "blades": "blade", "stands": "stand",
            "stems": "stem",
            "shades": "shade",
            "markets": "market",
            "lanes": "lane",
            "guests": "guest",
            "stranger": "strange", "strangers": "strange",
            "boasts": "boast", "centers": "center", "sounds": "sound",
            "runs": "run", "fences": "fence", "becomes": "become",
            "displays": "display",
            "accompanies": "accompany", "addresses": "address", "arrivals": "arrival", "assembles": "assemble", "assists": "assist",
            "attaches": "attach", "attacks": "attack", "barons": "baron", "beauties": "beauty", "calculates": "calculate",
            "cavities": "cavity", "changes": "change", "chars": "char", "chases": "chase", "chops": "chop",
            "commandments": "commandment", "committees": "committee", "commoners": "commoner", "completions": "completion", "conveniences": "convenience",
            "countries": "country", "criminals": "criminal", "cubs": "cub", "declines": "decline", "departures": "departure",
            "detains": "detain", "dices": "dice", "differences": "difference", "dislikes": "dislike", "doubts": "doubt",
            "dreams": "dream", "droops": "droop", "emotions": "emotion", "empresses": "empress", "equips": "equip",
            "excels": "excel", "excuses": "excuse", "experts": "expert", "fears": "fear", "graduates": "graduate",
            "guys": "guy", "hardens": "harden", "hires": "hire", "hopes": "hope", "huts": "hut",
            "ideas": "idea", "intervals": "interval", "justices": "justice", "lads": "lad", "lambs": "lamb",
            "likenesses": "likeness", "members": "member", "origins": "origin", "outbursts": "outburst", "participates": "participate",
            "penalties": "penalty", "pledges": "pledge", "prefectures": "prefecture", "profits": "profit", "prolongs": "prolong",
            "quandaries": "quandary", "rejects": "reject", "rejoices": "rejoice", "relaxes": "relax", "replaces": "replace",
            "requests": "request", "resides": "reside", "resumes": "resume", "risks": "risk", "selects": "select",
            "sons": "son", "spans": "span", "specialties": "specialty", "spines": "spine", "substitutes": "substitute",
            "symptoms": "symptom", "thinks": "think", "trips": "trip", "villains": "villain", "violets": "violet",
            "visors": "visor",
            "protects": "protect", "stares": "stare", "unravels": "unravel", "awakens": "awaken", "bargains": "bargain",
            "bestows": "bestow", "blessings": "blessing", "coffers": "coffer", "comforts": "comfort", "considers": "consider",
            "diverges": "diverge", "elephants": "elephant", "endures": "endure", "guesses": "guess", "heroes": "hero",
            "loves": "love", "memorizes": "memorize", "prophecies": "prophecy", "skulls": "skull", "storehouses": "storehouse",
            "districts": "district", "hundreds": "hundred", "mothers": "mother", "wives": "wife", "sovereigns": "sovereign",
            "signposts": "signpost", "carriers": "carrier", "badges": "badge", "ceremonies": "ceremony", "commanders": "commander",
            "leaders": "leader", "doctors": "doctor", "officers": "officer", "prisons": "prison", "lodges": "lodge",
            "respects": "respect", "enjoys": "enjoy", "ties": "tie", "begs": "beg", "contains": "contain",
            "wishes": "wish", "enters": "enter", "ages": "age", "belongs": "belong", "copies": "copy",
            "tasks": "task",
            "flames": "flame", "wards": "ward", "colors": "color", "granaries": "granary",
            "proclaims": "proclaim", "ranks": "rank", "retreats": "retreat", "signatures": "signature", "thoughts": "thought",
            "journeys": "journey", "rides": "ride",
            "teahouse": "house", "teahouses": "house", "housekeeping": "house", "craftsman": "craft", "craftsmen": "craft",
            "dried": "dry", "enduring": "endure", "audiences": "audience", "needs": "need", "needed": "need",
            "knows": "know", "lineages": "lineage", "trusts": "trust", "rituals": "ritual", "sashes": "sash",
            "forearms": "forearm", "fibers": "fiber", "flies": "fly",
            "completes": "complete", "causes": "cause", "follows": "follow", "offers": "offer", "pierces": "pierce",
            "praises": "praise",
            "resolves": "resolve", "seedlings": "seedling", "rules": "rule", "stewards": "steward", "skewers": "skewer",
            "provinces": "province", "standards": "standard", "courts": "court",
            "supports": "support", "receives": "receive", "loses": "lose", "returns": "return", "halves": "half",
            "paths": "path", "pennants": "pennant", "measures": "measure", "meets": "meet",
            "strides": "stride", "voices": "voice", "names": "name", "adds": "add", "wells": "well",
            "meetings": "meeting", "babies": "baby", "decides": "decide", "nights": "night", "friends": "friend",
            "announces": "announce",
            "fits": "fit",
            "tells": "tell", "parcels": "parcel", "says": "say",
            "waters": "water", "crossbar": "bar", "crossbars": "bar", "barbed": "barb", "grandfather": "father",
            "grandfathers": "father", "drummed": "drum",
            "desks": "desk",
            "rushes": "rush", "levels": "level",
            "temples": "temple", "builds": "build",
            "dawns": "dawn", "lights": "light", "basins": "basin",
            "halls": "hall", "tips": "tip", "seasons": "season",
            "palaces": "palace",
            "prizes": "prize", "folds": "fold", "shoots": "shoot",
            "rows": "row", "rowed": "row", "rowing": "row",
            "yields": "yield", "yielded": "yield", "yielding": "yield", "manages": "manage", "managed": "manage",
            "managing": "manage", "moves": "move", "moved": "move", "moving": "move",
            "scrolls": "scroll", "scrolled": "scroll", "scrolling": "scroll", "ends": "end", "ended": "end",
            "ending": "end", "goes": "go", "going": "go",
            "visitors": "visitor", "rounds": "round", "rounded": "round", "rounding": "round",
            "bullseye": "eye", "bullseyes": "eye", "polearm": "pole", "polearms": "pole", "overnight": "night",
            "bearded": "beard", "shines": "shining", "shine": "shining", "shone": "shining", "miser": "miserly",
            "misers": "miserly",
            "sees": "see", "saw": "see", "seeing": "see", "settles": "settle", "settled": "settle",
            "settling": "settle",
            "others": "other",
            "courtyards": "courtyard",
            "magistrates": "magistrate",
            "hillside": "hill", "lines": "line", "lined": "line", "lining": "line",
            "officials": "official",
            "flats": "flat", "mornings": "morning",
            "comes": "come", "came": "come", "coming": "come",
            "drops": "drop", "dropped": "drop", "dropping": "drop",
            "steps": "step", "stepped": "step", "stepping": "step",
            "happy": "happiness", "happily": "happiness", "runaway": "run", "runaways": "run", "protective": "protect",
            "protected": "protect", "protecting": "protect", "loft": "lofty", "lofts": "lofty", "arch": "archway",
            "arches": "archway", "arched": "archway", "arching": "archway",
            "farmer": "farmers",
            "prized": "prize",
            "cuts": "cut", "cutting": "cut",
            "fills": "fill", "filled": "fill", "filling": "fill", "calls": "call", "called": "call",
            "calling": "call",
            "pulls": "pull", "pulled": "pull", "pulling": "pull", "reaches": "reach", "reached": "reach",
            "reaching": "reach",
            "guards": "guard", "guarded": "guard", "guarding": "guard",
            "stretches": "stretch", "stretched": "stretch", "stretching": "stretch",
            "gives": "give", "gave": "give", "given": "give", "giving": "give",
            "raises": "raise", "raised": "raise", "raising": "raise",
            "rises": "rise", "rose": "rise", "risen": "rise", "rising": "rise",
            "rights": "right",
            "uses": "use", "used": "use", "using": "use",
            "breastplate": "plate", "breastplates": "plate", "drooping": "droop", "drooped": "droop", "respected": "respect",
            "respecting": "respect", "respectful": "respect", "teller": "tell", "tellers": "tell", "centered": "center",
            "centering": "center", "runoff": "run", "runoffs": "run", "bundled": "bundle", "bundling": "bundle",
            "lightly": "light", "midline": "line",
            "wider": "wide", "widest": "wide",
            "takes": "take", "took": "take", "taken": "take", "taking": "take",
            "darker": "dark", "darkest": "dark", "darkness": "dark",
            "brighter": "bright", "brightest": "bright", "brightly": "bright",
            "turns": "turn", "turned": "turn", "turning": "turn",
            "straighten": "straight", "straightens": "straight", "straightened": "straight", "straightening": "straight",
            "begins": "begin", "began": "begin", "begun": "begin", "beginning": "begin",
            "heavier": "heavy", "heaviest": "heavy", "heavily": "heavy",
            "clears": "clear", "cleared": "clear", "clearing": "clear", "clearly": "clear", "clearest": "clear",
            "has": "have", "had": "have", "having": "have",
            "your": "you", "yours": "you", "yourself": "you",
            "opens": "open", "opened": "open", "opening": "open", "openly": "open",
            "spanning": "span", "drumhead": "head", "widen": "wide", "widens": "wide", "comparing": "compare",
            "comparison": "compare", "storyteller": "tell", "storytellers": "tell", "hearty": "heart", "lighthearted": "heart",
            "newborn": "born", "newborns": "born", "visit": "visiting", "visits": "visiting", "tanned": "tan",
            "breakfast": "fast",
            "twilight": "light", "daylight": "light", "highlight": "light", "highlights": "light", "measuring": "measure",
            "measured": "measure", "measurement": "measure", "measurements": "measure", "fasten": "fast", "fastens": "fast",
            "fastened": "fast", "fastening": "fast", "steadfast": "fast",
            "ceremonial": "ceremony",
            "completely": "complete", "truly": "true", "standing": "stand", "shaded": "shade", "shady": "shade",
            "following": "follow", "seasoned": "season",
            "rushing": "rush", "striding": "stride", "sealed": "seal", "returning": "return", "folded": "fold",
            "folding": "fold", "fearless": "fear",
            "younger": "young", "dedicated": "dedicate", "rider": "ride", "offering": "offer", "exhausted": "exhaust",
            "thoughtful": "thought", "instantly": "instant", "announcer": "announce",
            "runner": "run", "running": "run", "winding": "wind", "tied": "tie", "endless": "end",
            "builder": "build", "builders": "build", "building": "build", "friendly": "friend", "numbered": "number",
            "soaring": "soar", "tripping": "trip", "arrived": "arrive", "arriving": "arrive", "commanding": "command",
            "covered": "cover", "fired": "fire", "fully": "full",
            "hardened": "harden", "later": "late", "manager": "manage", "naming": "name", "prisoner": "prison",
            "trusted": "trust", "wildly": "wild", "newly": "new", "divided": "divide", "dividing": "divide",
            "earlier": "early", "easily": "easy", "entering": "enter", "higher": "high", "hoping": "hope",
            "colored": "color", "colorful": "color", "bending": "bend", "betrayed": "betray", "chasing": "chase",
            "chopping": "chop", "armory": "armor",
            "musical": "music", "seasonal": "season", "seasoning": "season", "foolish": "fool", "charred": "char",
            "knowing": "know", "lighting": "light", "loving": "love", "nightly": "night", "opener": "open",
            "peacefully": "peaceful", "ruling": "rule", "sandy": "sand", "selfless": "self", "shading": "shade",
            "shoppers": "shop", "solemnly": "solemn", "sprouted": "sprout", "sprouting": "sprout", "stretchy": "stretch",
            "striking": "strike", "summons": "summon", "telling": "tell", "thorny": "thorn", "tiled": "tile",
            "tribal": "tribe", "trusting": "trust",
            "charcoal": "char", "charring": "char", "seer": "see", "seers": "see", "seen": "see",
            "highest": "high", "graduation": "graduate", "graduated": "graduate", "graduating": "graduate", "scarecrow": "crow",
            "scarecrows": "crow",
            "armored": "armor", "assembled": "assemble", "belonging": "belong", "blaming": "blame", "boastful": "boast",
            "boasting": "boast", "branched": "branch", "brighten": "bright", "caller": "call", "canopied": "canopy",
            "captured": "capture", "capturing": "capture", "caused": "cause", "chased": "chase", "coloring": "color",
            "comforting": "comfort", "concealed": "conceal", "container": "contain", "contending": "contend", "crafted": "craft",
            "dangerously": "dangerous", "decided": "decide", "deciding": "decide", "diverging": "diverge", "doubted": "doubt",
            "emotional": "emotion", "empties": "empty", "emptiness": "empty", "enjoying": "enjoy", "exchanging": "exchange",
            "excusing": "excuse", "fearing": "fear", "fringed": "fringe", "goodness": "good", "handed": "hand",
            "handing": "hand", "hardest": "hard", "harmless": "harm", "inching": "inch", "ladling": "ladle",
            "leveling": "level", "lodged": "lodge", "lodging": "lodge", "longer": "long", "longest": "long",
            "loved": "love", "lovely": "love", "memorizing": "memorize", "metals": "metal", "movement": "move",
            "mutually": "mutual", "needing": "need", "nosing": "nose", "phrasing": "phrase", "plumpest": "plump",
            "punishment": "punish",
            "receiving": "receive", "rejoicing": "rejoice", "resembling": "resemble", "riding": "ride", "rightful": "right",
            "risked": "risk", "rushed": "rush", "salty": "salt", "sanding": "sand", "selfish": "self",
            "selling": "sell", "separating": "separate", "settlement": "settle", "settlers": "settle", "sheepish": "sheep",
            "shielded": "shield", "skinned": "skin", "smaller": "small", "smoked": "smoke", "soiled": "soil",
            "soundly": "sound", "spoonful": "spoon", "springing": "spring", "stopper": "stop", "stopping": "stop",
            "summoned": "summon", "tailored": "tailor", "tailoring": "tailor", "tasseled": "tassel", "tenderly": "tender",
            "thinkers": "think", "threaded": "thread", "thundering": "thunder", "thunders": "thunder", "trusty": "trust",
            "wholly": "whole", "winds": "wind", "wording": "word", "worldly": "world", "youngest": "young",
            "courthouse": "court", "hallway": "hall", "sandbar": "sand", "skyline": "sky", "skyward": "sky",
            "arrowhead": "arrow", "lighthouse": "light", "halfway": "half",
            "close": "closing", "closed": "closing", "closes": "closing", "closely": "closing", "closer": "closing",
            "closest": "closing", "everyone": "every",
        }
        # Pure English function words intentionally excluded so future story edits
        # aren't forced into stiff prose (concrete component labels remain enforced).
        function_word_exclusions = {
            "above", "again", "all", "already", "also", "because", "below", "both",
            "each", "everyone", "everything", "few", "how", "later", "many", "next",
            "now", "once", "other", "same", "somebody", "someone", "this", "which", "why",
        }
        enforced_high_risk = tuple(w for w in high_risk if w not in function_word_exclusions)
        pat = re.compile(r"\b(" + "|".join(enforced_high_risk) + r")\b", re.IGNORECASE)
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
            "吽拶瞑閉"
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
