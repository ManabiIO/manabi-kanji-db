from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from kanjidb import joyo_main_table
from kanjidb.validation import ValidationError, validate_registry
from kanjidb.yamlio import load

ROOT = Path(__file__).resolve().parents[1]


class JoyoMainTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry_path = ROOT / "sources/registry.yaml"
        cls.sources, cls.references = validate_registry(load(registry_path), registry_path)
        cls.entries, cls.readings = joyo_main_table.load(ROOT, cls.sources, cls.references)

    def test_complete_reading_inventory_preserves_every_official_gap(self):
        self.assertEqual(len(self.entries), 2136)
        self.assertEqual(len(self.readings), 4388)
        self.assertEqual(sum(row[4] for row in self.readings), 178)
        self.assertEqual([(row[0], row[2]) for row in self.readings if row[7] is None], [
            ("茨", "いばら"), ("岡", "おか"), ("宮", "ク"), ("京", "ケイ"), ("埼", "さい"),
            ("升", "ショウ"), ("朕", "チン"), ("栃", "とち"), ("阜", "フ"), ("弥", "や"),
        ])

    def test_source_line_alignment_and_printed_groups(self):
        entries = {row[0]: row for row in self.entries}
        self.assertEqual(entries["𠮟"][1:5], (830, 69, 1, 972))
        self.assertEqual(entries["埼"][5], "埼玉県")
        self.assertIn("「京浜」，「京阪」などと使う。", entries["京"][5])
        readings = {(row[0], row[2]): row[3:] for row in self.readings}
        self.assertEqual(readings["哀", "あわれ"], ("kun", 0, 2, 2, "哀れ，哀れな話，哀れがる"))
        self.assertEqual(readings["羽", "は"], ("kun", 0, 2, 2, "白羽の矢，一羽（わ），三羽（ば），六羽（ぱ）"))
        self.assertEqual(readings["羽", "はね"], ("kun", 0, 4, 3, "羽，羽飾り"))
        self.assertEqual(readings["極", "きわめる"],
                         ("kun", 0, 3, 3, "極める，極め付き，\n極めて〔副〕"))
        self.assertEqual(readings["真", "ま"],
                         ("kun", 0, 2, 2, "真南，真新しい，真っ先，\n真ん中"))
        self.assertEqual(readings["把", "ハ"],
                         ("on", 0, 1, 1, "把握，把持，一把（ワ），\n三把（バ），十把（パ）"))
        self.assertEqual(readings["行", "アン"], ("on", 1, 3, 3, "行脚，行火"))
        self.assertEqual(readings["京", "ケイ"], ("on", 0, 2, None, None))
        self.assertEqual(readings["埼", "さい"], ("kun", 1, 1, None, None))

    def test_registered_projection_requires_canonical_material_and_exact_binding(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tsv = root / joyo_main_table.CANONICAL_PATH
            tsv.parent.mkdir()
            with self.assertRaisesRegex(ValidationError, "requires the canonical example file"):
                joyo_main_table.load(root, self.sources, self.references)

            tsv.write_bytes((ROOT / joyo_main_table.CANONICAL_PATH).read_bytes().replace(
                "亜流".encode(), "愛流".encode(), 1,
            ))
            with self.assertRaisesRegex(ValidationError, "bytes differ"):
                joyo_main_table.load(root, self.sources, self.references)

        altered = deepcopy(self.references)
        altered[joyo_main_table.PDF_REFERENCE]["locator"] = "Physical page 7"
        with self.assertRaisesRegex(ValidationError, "exact official main-table PDF and index bindings"):
            joyo_main_table.load(ROOT, self.sources, altered)

    def test_rejects_unpinned_html_before_parsing(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "index.html"
            source.write_bytes(b"<html><table id='urlist'></table></html>")
            with self.assertRaisesRegex(ValidationError, "does not match the pinned"):
                joyo_main_table.render_index(source)
