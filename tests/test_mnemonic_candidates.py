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

    def check_head_radical(self, label):
        # 頁 as a standalone character has "page" and "leaf" in KANJIDIC2.
        # The cue "head" comes from the radical record, with a separate Unicode mapping.
        row, = (r for r in load(ROOT / "data/radicals.yaml")["items"] if r["id"] == "ka-radical-279")
        self.assertEqual((row["literal"], row["codepoint"], row["kangxiNumber"], row["sourceRow"]),
                         ("⾴", "U+2FB4", "181", 280))
        self.assertEqual((label["subject"]["id"], label["claimText"]), ("cmp-u9801", "head"))
        self.assertIn(label["claimText"], row["englishMeaning"].split(", "))
        mapping = "181; 2FB4; 9801"
        self.assertIn(mapping, (ROOT / "sources/CJKRadicals-17.0.0.txt").read_text().splitlines())
        self.assertCountEqual(
            [(e["reference"], e["selector"]) for e in label["evidence"]
             if e["supportType"] != "visible-japanese-form"],
            [(row["reference"], "row=280; Radical=⾴ (U+2FB4); columns=Meaning"),
             (row["idsReference"], "CSV row 280; ID=279; Kangxi#=181; Codepoint=U+2FB4; Radical=⾴"),
             ("unicode-cjk-radicals-17.0.0", mapping)],
        )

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
                if label["id"] == "visual-u9801-head":
                    self.check_head_radical(label)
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
