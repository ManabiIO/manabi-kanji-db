from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zlib

from kanjidb import learner, learner_explainer, learner_kanjidic


class LearnerVerificationTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executescript(learner_kanjidic.SCHEMA + learner_explainer.SCHEMA)
        self.conn.execute("INSERT INTO asset VALUES ('manifest.json',?)", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION, "dictionaryCharacters": 1, "glyphs": 1}),
        ))
        literal = "林"
        scalar = ord(literal)
        raw = json.dumps({"literal": literal}).encode()
        self.conn.execute("INSERT INTO kanjidic_glyph VALUES (?,?,?)", (
            scalar, len(raw), zlib.compress(raw, wbits=-15),
        ))
        part = {"id": "left", "shape": "木", "roles": ["Meaning"]}
        learner_explainer.write_block(self.conn, 0, [(scalar, {"character": literal, "components": [part]})])
        self.conn.execute("INSERT INTO component_membership VALUES (?,?,?,?,?)", (
            scalar, "left", "木", "木", "Meaning",
        ))

    def test_checks_complete_lookup_payloads(self):
        self.assertEqual(learner.verify_lookup_payloads(self.conn), {
            "dictionaryCharacters": 1, "glyphs": 1, "componentMemberships": 1,
        })

    def test_rejects_relationally_valid_sqlite_with_missing_explainer_index(self):
        self.conn.execute("DELETE FROM explainer_glyph")
        learner.verify_integrity(self.conn)
        with self.assertRaisesRegex(ValueError, "manifest glyphs does not match"):
            learner.verify_lookup_payloads(self.conn)

    def test_rejects_compressed_data_and_index_ranges_sqlite_cannot_check(self):
        with self.subTest(payload="invalid dictionary deflate"):
            original, = self.conn.execute("SELECT payload FROM kanjidic_glyph").fetchone()
            self.conn.execute("UPDATE kanjidic_glyph SET payload=x'ff'")
            with self.assertRaisesRegex(ValueError, "invalid DEFLATE payload"):
                learner.verify_lookup_payloads(self.conn)
            self.conn.execute("UPDATE kanjidic_glyph SET payload=?", (original,))
        self.conn.execute("UPDATE explainer_glyph SET byte_offset=1")
        with self.assertRaisesRegex(ValueError, "invalid learner glyph range"):
            learner.verify_lookup_payloads(self.conn)

    def test_rejects_component_index_disagreement_with_the_card(self):
        self.conn.execute("UPDATE component_membership SET role='Sound'")
        with self.assertRaisesRegex(ValueError, "missing learner component membership"):
            learner.verify_lookup_payloads(self.conn)

    def test_rejects_wal_sidecars_beside_an_exact_main_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "learner.sqlite"
            with closing(sqlite3.connect(path)) as conn:
                conn.execute("CREATE TABLE consumer_data(value TEXT)")
                self.assertEqual(conn.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
                conn.execute("INSERT INTO consumer_data VALUES ('in the WAL')")
                conn.commit()
                expected = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertTrue(path.with_name(path.name + "-wal").is_file())
                with self.assertRaisesRegex(ValueError, "standalone learner SQLite has a sidecar"):
                    learner.verify_learner(path, expected)
