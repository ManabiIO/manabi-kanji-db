from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from copy import deepcopy
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from kanjidb.database import SCHEMA_VERSION, build
from kanjidb.validation import ValidationError, load_project, parse_reading_example_evidence, validate_claim


class ReadingExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.claims, _, cls.refs = load_project(ROOT)
        cls.claim = next(claim for claim in cls.claims if claim["id"] == "reading-example-u6674-hareru")

    def test_legacy_selectors_normalize_to_an_exact_machine_readable_alignment(self) -> None:
        alignment = parse_reading_example_evidence(self.claim, self.refs, ROOT / "content/examples/reading-example-u6674-hareru.yaml")
        self.assertEqual(alignment, {
            "jmdict_entry_id": 1376470,
            "word": "晴れる",
            "word_reading": "はれる",
            "target_scalar_offset": 0,
            "ruby": "晴",
            "target_reading": "は",
            "applicable_sense_indices": [1, 2, 3, 4],
            "jmdict_reference_id": "jmdict-e-2026-11-27-spelling-reading",
            "furigana_reference_id": "jmdict-furigana-2.3.1-2026-10-25-ruby",
            "furigana_row": 31979,
        })

    def _assert_invalid(self, mutator, message: str) -> None:
        claim = deepcopy(self.claim)
        mutator(claim)
        with self.assertRaisesRegex(ValidationError, message):
            validate_claim(claim, ROOT / "reading-example-test.yaml", self.refs)

    def test_wrong_unicode_offset_is_rejected(self) -> None:
        self._assert_invalid(
            lambda claim: claim["evidence"][1].update(selector=(
                "row=31979; text=晴れる; reading=はれる; Unicode scalar index=1 (zero-based); ruby=晴; rt=は"
            )),
            "Furigana scalar offset must point to the target character",
        )

    def test_disagreeing_jmdict_word_reading_is_rejected(self) -> None:
        self._assert_invalid(
            lambda claim: claim["evidence"][0].update(selector=(
                "ent_seq=1376470; keb=晴れる; reb=はれろ; applicable sense indices=1,2,3,4"
            )),
            "JMdict and Furigana selectors must identify the same exact word and reading",
        )

    def test_unverified_jmdict_sense_order_is_rejected(self) -> None:
        self._assert_invalid(
            lambda claim: claim["evidence"][0].update(selector=(
                "ent_seq=1376470; keb=晴れる; reb=はれる; applicable sense indices=1,3,2,4"
            )),
            "JMdict sense indices must be positive, unique, and ordered",
        )

    def test_independently_worded_claim_prose_is_preserved(self) -> None:
        claim = deepcopy(self.claim)
        claim.update(claimText="晴れる（はれる）では、晴の読みは「は」。", locale="ja")
        validate_claim(claim, ROOT / "reading-example-test.yaml", self.refs)

    def test_grouped_ruby_is_not_misrepresented_as_single_character_ruby(self) -> None:
        self._assert_invalid(
            lambda claim: claim["evidence"][1].update(selector=(
                "row=31979; text=晴れる; reading=はれる; Unicode scalar index=0 (zero-based); ruby=晴れ; rt=はれ"
            )),
            "Furigana ruby must be the claim's target character",
        )

    def test_duplicate_jmdict_alignment_is_rejected(self) -> None:
        self._assert_invalid(
            lambda claim: claim["evidence"].append(deepcopy(claim["evidence"][0])),
            "reading-example requires exactly one exact JMdict spelling/reading pair",
        )

    def test_approved_view_and_legacy_evidence_selectors_coexist(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "kanji.sqlite"
            build(ROOT, database)
            with closing(sqlite3.connect(database)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (SCHEMA_VERSION,))
                self.assertEqual(db.execute("SELECT count(*) FROM approved_reading_example").fetchone()[0], 106)
                self.assertEqual(db.execute(
                    "SELECT character_literal, word, word_reading, target_scalar_offset, ruby, target_reading, "
                    "jmdict_entry_id, furigana_row FROM approved_reading_example WHERE claim_id=?",
                    ("reading-example-u6674-hareru",),
                ).fetchone(), ("晴", "晴れる", "はれる", 0, "晴", "は", 1376470, 31979))
                selector = db.execute(
                    "SELECT selector FROM claim_evidence WHERE claim_id=? AND support_type='exact-single-character-ruby'",
                    ("reading-example-u6674-hareru",),
                ).fetchone()[0]
                self.assertIn("Unicode scalar index=0", selector)
                plan = db.execute(
                    "EXPLAIN QUERY PLAN SELECT claim_id FROM reading_example_alignment WHERE word=? AND word_reading=?",
                    ("晴れる", "はれる"),
                ).fetchall()
                self.assertTrue(any("reading_example_word_lookup" in row[3] for row in plan), plan)


if __name__ == "__main__":
    unittest.main()
