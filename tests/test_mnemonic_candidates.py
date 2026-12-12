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
