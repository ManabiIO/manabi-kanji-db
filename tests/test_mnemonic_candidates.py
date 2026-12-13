"""Check proposed mnemonic bindings before a reviewer promotes any of them."""
from collections import Counter, defaultdict
import hashlib
from pathlib import Path
import unittest

from kanjidb.yamlio import load
from scripts.import_story_seed import kanjidic_senses, source_selector


ROOT = Path(__file__).resolve().parents[1]


class ContrastCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        candidates = ROOT / "content/candidates/contrast"
        cls.claims = [load(p) for p in sorted(candidates.glob("*.yaml"))]

    def test_distinct_cues_do_not_reuse_a_stroke(self):
        # The project validator checks each selector against the drawing.
        # Here also catch a complete group paired with one of its own children.
        for claim in self.claims:
            if claim["kind"] != "mnemonic":
                continue
            with self.subTest(claim=claim["id"]):
                text = claim["claimText"]
                self.assertNotIn(claim["subject"]["literal"], text)
                self.assertEqual(claim["story"]["textRevision"], hashlib.sha256(text.encode()).hexdigest())
                seen = set()
                for item in claim["evidence"]:
                    if item["supportType"] == "exact-component-occurrence":
                        strokes = set(item["selector"].split("; strokes=")[1].split(","))
                        self.assertFalse(seen & strokes, seen & strokes)
                        seen.update(strokes)

    def check_radical_label(self, label):
        # The radical block and the actual Japanese component are separate codepoints.
        number, index, literal, meaning = {
            "visual-u9801-head": (181, 279, "頁", "head"),
            "visual-u9149-sake-jar": (164, 251, "酉", "sake jar"),
            "visual-u9b3c-demon": (194, 294, "鬼", "demon"),
            "visual-u826e-boundary": (138, 213, "艮", "boundary"),
            "visual-u897e-cover": (146, 222, "襾", "cover"),
            "visual-u8c78-badger": (153, 235, "豸", "badger"),
            "visual-u9b25-fighting": (191, 291, "鬥", "fighting"),
        }[label["id"]]
        row, = (r for r in load(ROOT / "data/radicals.yaml")["items"] if r["id"] == f"ka-radical-{index}")
        symbol, code, source_row = row["literal"], row["codepoint"], row["sourceRow"]
        self.assertEqual(code, f"U+{ord(symbol):04X}")
        self.assertEqual((row["kangxiNumber"], source_row), (str(number), index + 1))
        self.assertEqual((label["subject"]["id"], label["claimText"]), (f"cmp-u{ord(literal):x}", meaning))
        self.assertIn(meaning, row["englishMeaning"].split(", "))
        mapping = f"{number}; {ord(symbol):04X}; {ord(literal):04X}"
        self.assertIn(mapping, (ROOT / "sources/CJKRadicals-17.0.0.txt").read_text().splitlines())
        self.assertCountEqual(
            [(e["reference"], e["selector"]) for e in label["evidence"]
             if e["supportType"] != "visible-japanese-form"],
            [(row["reference"], f"row={source_row}; Radical={symbol} ({code}); columns=Meaning"),
             (row["idsReference"], f"CSV row {source_row}; ID={index}; Kangxi#={number}; Codepoint={code}; Radical={symbol}"),
             ("unicode-cjk-radicals-17.0.0", mapping)],
        )

    def test_scenes_select_the_intended_sense_among_competing_glosses(self):
        # Other valid selectors include "repay" for 酬 and "bitterness" for 酸.
        senses = kanjidic_senses(ROOT / "sources/kanjidic2-2026-332.xml.gz")
        targets = {"酬": "reward", "酸": "sour", "配": "distribute", "酌": "serving sake",
                   "酔": "drunk", "魔": "demon", "魅": "fascination", "孝": "child's respect",
                   "鬼": "devil", "頃": "time", "璃": "lapis lazuli", "箋": "paper", "面": "mask",
                   "幽": "faint", "餓": "starve", "飢": "hungry", "率": "ratio"}
        for claim in self.claims:
            if claim["kind"] != "mnemonic" or claim["subject"]["literal"] not in targets:
                continue
            c = claim["subject"]["literal"]
            with self.subTest(character=c):
                story = claim["story"]
                self.assertEqual(story["targetReference"], "kanjidic2-priority-mnemonic-meanings-2026-332")
                selected = [text for group in senses[c] for g, m, text in group
                            if source_selector(c, g, m) == story["targetSelector"]]
                self.assertEqual(selected, [targets[c]])

    def test_keep_scoped_japanese_targets_without_guessing_dictionary_equivalents(self):
        for claim in self.claims:
            if claim["kind"] != "mnemonic":
                continue
            c = claim["subject"]["literal"]
            if c not in "巷恍摑瑞褄邁":
                continue
            with self.subTest(character=c):
                original = load(ROOT / f"content/stories/en/story-en-u{ord(c):x}.yaml")["story"]
                self.assertTrue(original["targetReference"].startswith("kanjipedia-"))
                for field in ("targetReference", "targetSelector"):
                    self.assertEqual(claim["story"][field], original[field])

    def test_full_jar_and_ghost_groups_and_repeated_dots(self):
        for claim in self.claims:
            if claim["kind"] != "mnemonic":
                continue
            literal = claim["subject"]["literal"]
            evidence = {e["claimField"]: e["selector"] for e in claim["evidence"]}
            cues = claim["story"]["occurrences"]
            with self.subTest(character=literal):
                for i, cue in enumerate(cues):
                    expected = {"visual-u9149-sake-jar": ("酉", 7), "visual-u9b3c-ghost": ("鬼", 10),
                                "visual-u9b3c-demon": ("鬼", 10), "visual-u8001-old-man": ("耂", 4),
                                "visual-u8012-plough": ("耒", 6), "visual-u808b-rib": ("肋", 6),
                                "visual-u5b98-bureaucrat": ("官", 8), "visual-u53f8-director": ("司", 5),
                                "visual-u70cf-crow": ("烏", 10), "visual-u9f52-tooth": ("齒", 15),
                                "visual-u897e-cover": ("覀", 6), "visual-u8c78-badger": ("豸", 7),
                                "visual-u9b25-fighting": ("鬥", 10)}.get(cue["labelClaim"])
                    if expected:
                        selector = evidence[f"story.occurrences[{i}]"]
                        self.assertEqual((cue["authoredForm"], len(set(selector.split("; strokes=")[1].split(",")))),
                                         expected)
                if literal == "酬":
                    self.assertEqual([c["authoredForm"] for c in cues], ["酉", "丶", "丶", "丶"])
                if literal == "醜":
                    self.assertEqual([c["authoredForm"] for c in cues], ["酉", "鬼"])

    def test_variant_shapes_and_context_specific_labels(self):
        forms = {"嫌": "女丨丨", "飼": "飠司", "筋": "竹肋", "籍": "竹耒昔", "管": "竹官",
                 "鬼": "丿田儿厶", "箸": "竹耂日", "第": "竹弓丨丿",
                 "嗚": "口烏", "嚙": "口齒", "齬": "齒吾", "飢": "飠几", "餓": "飠我",
                 "飯": "飠反", "墾": "豸艮土", "懇": "豸艮心", "覆": "覀復",
                 "幽": "丨幺幺", "幾": "幺幺人", "兼": "⺕丨丨", "笹": "竹十"}
        for claim in self.claims:
            if claim["kind"] != "mnemonic":
                continue
            literal = claim["subject"]["literal"]
            cues = claim["story"]["occurrences"]
            with self.subTest(character=literal):
                if literal in forms:
                    self.assertEqual("".join(c["authoredForm"] for c in cues), forms[literal])
                if literal in "魔魂魄":
                    label, = [c["labelClaim"] for c in cues if c["authoredForm"] == "鬼"]
                    self.assertEqual(label, "visual-u9b3c-demon" if literal == "魔" else "visual-u9b3c-ghost")

    def test_whole_head_and_repeated_jade_shapes(self):
        stories = {c["subject"]["literal"]: c for c in self.claims if c["kind"] == "mnemonic"}
        for literal, story in stories.items():
            evidence = {e["claimField"]: e for e in story["evidence"]}
            cues = story["story"]["occurrences"]
            with self.subTest(character=literal):
                for i, cue in enumerate(cues):
                    if cue["labelClaim"] in {"visual-u9801-head", "visual-u9801-page"}:
                        self.assertEqual(cue["authoredForm"], "頁")
                        selector = evidence[f"story.occurrences[{i}]"]["selector"]
                        self.assertEqual(len(set(selector.split("; strokes=")[1].split(","))), 9)
                if literal in "班斑琴":
                    pair = [cue for cue in cues if cue["labelClaim"] == "visual-u7389-jade"]
                    self.assertEqual([cue["authoredForm"] for cue in pair], ["王", "王"])
                    self.assertEqual(len({cue["occurrence"] for cue in pair}), 2)
                if literal in "頭顔顎額頰頷頸項預頒題":
                    self.assertIn("visual-u9801-head", [cue["labelClaim"] for cue in cues])

    def test_visual_labels_match_dictionary_sense_and_every_cited_drawing(self):
        senses = kanjidic_senses(ROOT / "sources/kanjidic2-2026-332.xml.gz")
        uses = defaultdict(Counter)
        for claim in self.claims:
            if claim["kind"] != "mnemonic":
                continue
            evidence = {e["claimField"]: e for e in claim["evidence"]}
            for i, cue in enumerate(claim["story"]["occurrences"]):
                item = evidence[f"story.occurrences[{i}]"]
                uses[cue["labelClaim"]][item["reference"], item["selector"]] += 1
        for label in self.claims:
            if label["kind"] != "visual-name":
                continue
            with self.subTest(label=label["id"]):
                if any(e["supportType"] == "radical-number-evidence" for e in label["evidence"]):
                    self.check_radical_label(label)
                else:
                    literal = chr(int(label["subject"]["id"].removeprefix("cmp-u"), 16))
                    meanings = {source_selector(literal, g, m): text
                                for group in senses[literal] for g, m, text in group}
                    gloss, = [e for e in label["evidence"] if e["supportType"] == "selected-component-label"]
                    self.assertEqual(gloss["reference"], "kanjidic2-priority-mnemonic-meanings-2026-332")
                    self.assertEqual(meanings[gloss["selector"]], label["claimText"])
                cited = Counter((e["reference"], e["selector"]) for e in label["evidence"]
                                if e["supportType"] == "visible-japanese-form")
                self.assertTrue(cited)
                self.assertEqual(cited, uses[label["id"]])
