"""Check the random review sample without downloading a learner database."""
import unittest

from scripts.sample_mnemonics import draw


class MnemonicSampleTests(unittest.TestCase):
    rows = [
        ("林", "joyo", 1001, "a"),
        ("膝", "joyo", 2, "b"),
        ("鯖", "frequent-non-joyo", 1000, "c"),
        ("頤", "frequent-non-joyo", 1001, "d"),
        ("𠮟", None, None, "e"),
    ]
    sizes = {"joyo": 1, "frequent-non-joyo": 1, "additional": 2}

    def test_rank_is_independent_of_query_order_and_prose(self):
        result = draw(self.rows, "test", self.sizes)
        self.assertEqual(result, draw(reversed(self.rows), "test", self.sizes))
        self.assertEqual(result["joyo"]["population"], 2)
        self.assertEqual(result["frequent-non-joyo"]["characters"], "鯖")
        self.assertEqual(result["additional"]["revisions"], {"頤": "d", "𠮟": "e"})
        rewritten = [(*row[:3], "new") for row in self.rows]
        self.assertEqual(result["joyo"]["characters"], draw(rewritten, "test", self.sizes)["joyo"]["characters"])

    def test_refuse_duplicate_and_underfilled_draws(self):
        with self.assertRaisesRegex(ValueError, "multiple approved"):
            draw(self.rows + self.rows[:1], "seed", self.sizes)
        with self.assertRaisesRegex(ValueError, "insufficient"):
            draw(self.rows, "seed")
