from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from kanjidb.database import build

ROOT = Path(__file__).resolve().parents[1]


class KanjiStomachBindingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp = tempfile.TemporaryDirectory()
        cls.database = Path(cls.temp.name) / "bindings.sqlite"
        build(ROOT, cls.database)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp.cleanup()

    def test_hataraku_person_and_sound_roles_project_from_exact_occurrences(self) -> None:
        with closing(sqlite3.connect(self.database)) as db:
            rows = db.execute("""
                SELECT occurrence_id, visible_form, role_kind, text
                FROM approved_component_role
                WHERE character_literal='働'
                ORDER BY occurrence_id
            """).fetchall()
            evidence = db.execute("""
                SELECT e.reference_id, e.selector
                FROM claim_evidence e
                WHERE e.claim_id='sound-u50cd-u52d5-dou'
                ORDER BY e.reference_id
            """).fetchall()
        self.assertEqual(rows, [
            ("kvg:050cd-g1", "亻", "semantic-function", "The 人 part means person."),
            ("kvg:050cd-g2", "動", "modern-japanese-sound", "動 supplies the on reading ドウ, as in 労働（ろうどう）."),
        ])
        self.assertIn(("jmdict-e-2026-11-27-spelling-reading",
                       "ent_seq=1606450; keb=労働; reb=ろうどう; applicable sense indices=1,2"), evidence)

    def test_jou_detail_remains_projected_on_its_blue_occurrence(self) -> None:
        with closing(sqlite3.connect(self.database)) as db:
            detail = db.execute("""
                SELECT occurrence_id, visible_form, role_kind, text
                FROM approved_component_role
                WHERE character_literal='情' AND claim_id='sound-u60c5-u9752-jou'
            """).fetchone()
        self.assertEqual(detail, (
            "kvg:060c5-g2", "青", "modern-japanese-sound",
            "In the 青 family, 情 has the on reading ジョウ. Learn なさけ as a separate kun reading."
        ))

    def test_buy_net_form_is_a_neutral_visual_binding(self) -> None:
        with closing(sqlite3.connect(self.database)) as db:
            claim = db.execute("""
                SELECT kind, subject_id, text
                FROM current_approved_claim
                WHERE id='visual-u8cb7-net-form'
            """).fetchone()
            role = db.execute("""
                SELECT 1 FROM approved_component_role
                WHERE claim_id='visual-u8cb7-net-form'
            """).fetchone()
            evidence = db.execute("""
                SELECT reference_id, selector FROM claim_evidence
                WHERE claim_id='visual-u8cb7-net-form'
                ORDER BY reference_id
            """).fetchall()
        self.assertEqual(claim, ("visual-name", "kvg:08cb7-g1", "In 買, the visible 罒 is a changed form of 网, “net.”"))
        self.assertIsNone(role)
        self.assertIn(("kanjivg-8cb7", "kanji/08cb7.svg#kvg:08cb7-g1; kvg:element=罒; kvg:original=网; kvg:position=top"), evidence)
        self.assertIn(("kanjipedia-buy-form", "なりたち; 罒は変わった形; 网 (あみ)"), evidence)


if __name__ == "__main__":
    unittest.main()
