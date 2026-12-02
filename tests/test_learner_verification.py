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
        part = {"id": "left", "shape": "木", "roles": ["Meaning"], "strokes": [0]}
        self.record = {"character": literal, "strokes": [{"id": "s1", "path": "M0 0L1 1"}], "components": [part]}
        learner_explainer.write_block(self.conn, 0, [(scalar, self.record)])
        self.conn.execute("INSERT INTO component_membership VALUES (?,?,?,?,?)", (
            scalar, "left", "木", "木", "Meaning",
        ))

    def test_checks_complete_lookup_payloads(self):
        self.assertEqual(learner.verify_lookup_payloads(self.conn), {
            "dictionaryCharacters": 1, "glyphs": 1, "componentMemberships": 1,
        })

    def test_producer_selected_history_claim_ids_are_required(self):
        root = Path(__file__).resolve().parents[1]
        expected = learner.required_history_claim_ids(root)
        approved_history_claim_sets = (
            {
                "采": "historical-origin-u91c7",
                "朋": "historical-origin-u670b",
                "宿": "historical-origin-u5bbf",
                "会": "historical-origin-u4f1a",
                "年": "historical-origin-u5e74",
                "政": "historical-origin-u653f",
                "社": "historical-origin-u793e",
            },
            {
                "采": "historical-origin-u91c7",
                "朋": "historical-origin-u670b",
                "宿": "historical-origin-u5bbf",
                "会": "historical-origin-u4f1a",
                "年": "historical-origin-u5e74",
                "政": "historical-origin-u653f",
                "社": "historical-origin-u793e",
                "後": "historical-origin-u5f8c",
                "生": "historical-origin-u751f",
                "間": "historical-origin-u9593",
                "男": "historical-origin-u7537",
                "発": "historical-origin-u767a",
            },
        )
        # The allowlist admits only the current seven claims or the five exact
        # reviewed additions in PR #24; any other selection still fails.
        self.assertIn(expected, approved_history_claim_sets)

        self.conn.execute("DELETE FROM explainer_glyph")
        self.conn.execute("DELETE FROM explainer_block")
        self.conn.execute("DELETE FROM component_membership")
        self.conn.execute("DELETE FROM kanjidic_glyph")
        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION,
                        "dictionaryCharacters": len(expected), "glyphs": len(expected)}),
        ))
        records = {
            character: {
                "character": character,
                "reviewedHistory": {"claimID": claim_id, "text": "Reviewed lesson"},
                "strokes": [],
                "components": [],
            }
            for character, claim_id in expected.items()
        }
        for character in expected:
            raw = json.dumps({"literal": character}).encode()
            self.conn.execute("INSERT INTO kanjidic_glyph VALUES (?,?,?)", (
                ord(character), len(raw), zlib.compress(raw, wbits=-15),
            ))

        def write_records(cards):
            self.conn.execute("DELETE FROM explainer_glyph")
            self.conn.execute("DELETE FROM explainer_block")
            learner_explainer.write_block(
                self.conn, 0, [(ord(character), record) for character, record in cards.items()]
            )

        write_records(records)
        expected_counts = {
            "dictionaryCharacters": len(expected), "glyphs": len(expected), "componentMemberships": 0,
        }
        self.assertEqual(learner.verify_lookup_payloads(
            self.conn, required_history_claim_ids=expected,
        ), expected_counts)

        missing_character = "社"
        missing_records = {key: dict(value) for key, value in records.items() if key != missing_character}
        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION,
                        "dictionaryCharacters": len(expected), "glyphs": len(missing_records)}),
        ))
        write_records(missing_records)
        with self.assertRaisesRegex(ValueError, "lacks selected reviewed history cards: 社"):
            learner.verify_lookup_payloads(self.conn, required_history_claim_ids=expected)
        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION,
                        "dictionaryCharacters": len(expected), "glyphs": len(expected)}),
        ))
        write_records(records)

        for character, claim_id in expected.items():
            for invalid_history in (
                {"claimID": "wrong-claim-id"},
                None,
            ):
                with self.subTest(character=character, invalid_history=invalid_history):
                    invalid_records = {key: dict(value) for key, value in records.items()}
                    invalid_records[character] = dict(records[character])
                    if invalid_history is None:
                        invalid_records[character].pop("reviewedHistory")
                    else:
                        invalid_records[character]["reviewedHistory"] = invalid_history
                    write_records(invalid_records)
                    with self.assertRaisesRegex(ValueError, f"reviewed history claim identity mismatch for {character}"):
                        learner.verify_lookup_payloads(
                            self.conn, required_history_claim_ids=expected,
                        )
            records[character]["reviewedHistory"]["claimID"] = claim_id
        write_records(records)

    def test_standalone_requires_strokes_while_helper_keeps_legacy_fixture_shape(self):
        record = {"character": "林", "components": [{"id": "left", "shape": "木", "roles": ["Meaning"]}]}
        self.replace_explainer_record(record)
        self.assertEqual(learner.verify_lookup_payloads(self.conn), {
            "dictionaryCharacters": 1, "glyphs": 1, "componentMemberships": 1,
        })
        with self.assertRaisesRegex(ValueError, "missing learner strokes"):
            learner.verify_lookup_payloads(self.conn, require_strokes=True)

        record["strokes"] = [{"id": "s1", "path": "M0 0L1 1"}]
        self.replace_explainer_record(record)
        with self.assertRaisesRegex(ValueError, "missing learner component stroke indexes"):
            learner.verify_lookup_payloads(self.conn, require_strokes=True)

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

    def replace_explainer_record(self, record):
        raw = json.dumps(record).encode()
        self.conn.execute("UPDATE explainer_block SET decoded_size=?, payload=?", (len(raw), zlib.compress(raw, wbits=-15)))
        self.conn.execute("UPDATE explainer_glyph SET byte_length=?", (len(raw),))

    def test_rejects_oversized_or_extended_deflate_streams(self):
        original, = self.conn.execute("SELECT payload FROM explainer_block").fetchone()
        for data, error in (
            (original + b"trailer", "invalid DEFLATE payload for explainer block"),
            (original + b"\0" * learner.MAX_EXPLAINER_BLOCK_BYTES, "invalid compressed size"),
            (original[:-1], "invalid DEFLATE payload for explainer block"),
        ):
            with self.subTest(message=error, length=len(data)):
                self.conn.execute("UPDATE explainer_block SET payload=?", (data,))
                with self.assertRaisesRegex(ValueError, error):
                    learner.verify_lookup_payloads(self.conn)
        self.conn.execute("UPDATE explainer_block SET payload=?, decoded_size=1", (original,))
        with self.assertRaisesRegex(ValueError, "DEFLATE payload exceeds declared size"):
            learner.verify_lookup_payloads(self.conn)

    def test_rejects_oversized_decoded_blocks_and_individual_cards(self):
        for limit, error in (
            (learner.MAX_EXPLAINER_BLOCK_BYTES, "invalid decoded size for explainer block"),
            (learner.MAX_EXPLAINER_GLYPH_BYTES, "invalid learner glyph range"),
        ):
            with self.subTest(limit=limit):
                self.replace_explainer_record(self.record | {"explanation": "a" * limit})
                with self.assertRaisesRegex(ValueError, error):
                    learner.verify_lookup_payloads(self.conn)

    def test_rejects_cards_with_extra_strokes_or_invalid_indexes(self):
        self.replace_explainer_record(self.record | {"strokes": self.record["strokes"] * (learner.MAX_EXPLAINER_STROKES + 1)})
        with self.assertRaisesRegex(ValueError, "invalid learner strokes"):
            learner.verify_lookup_payloads(self.conn)
        part, = self.record["components"]
        for index in (True, 0.5, -1, 1):
            with self.subTest(index=index):
                self.replace_explainer_record(self.record | {"components": [part | {"strokes": [index]}]})
                with self.assertRaisesRegex(ValueError, "invalid learner component stroke indexes"):
                    learner.verify_lookup_payloads(self.conn)

    def test_rejects_oversized_learner_metadata_by_byte_count(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "learner.sqlite"
            with closing(sqlite3.connect(path)) as conn:
                conn.executescript(f"""
                    PRAGMA application_id={learner.APPLICATION_ID};
                    PRAGMA user_version={learner.SCHEMA_VERSION};
                    CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB NOT NULL) WITHOUT ROWID;
                """)
                metadata = json.dumps({"note": "日" * (learner.MAX_LEARNER_METADATA_BYTES // 3)}, ensure_ascii=False)
                conn.execute("INSERT INTO asset VALUES (?,?)", (learner.ASSET_NAME, metadata))
                conn.commit()
            with self.assertRaisesRegex(ValueError, f"{learner.ASSET_NAME} must contain 1 to {learner.MAX_LEARNER_METADATA_BYTES} bytes"):
                learner.verify_learner(path, learner.digest(path))

    def test_rejects_component_index_disagreement_with_the_card(self):
        self.conn.execute("UPDATE component_membership SET role='Sound'")
        with self.assertRaisesRegex(ValueError, "missing learner component membership"):
            learner.verify_lookup_payloads(self.conn)

    def test_standalone_manifest_requires_a_lowercase_sha256_generation(self):
        row, = self.conn.execute("SELECT data FROM asset WHERE name='manifest.json'").fetchone()
        manifest = json.loads(row)
        expected = learner.verify_lookup_payloads(self.conn)
        with self.assertRaisesRegex(ValueError, "manifest generation"):
            learner.verify_lookup_payloads(self.conn, require_generation=True)

        for value in (123, "", "A" * 64, "g" * 64, "a" * 63, "a" * 65):
            with self.subTest(value=value):
                self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
                    json.dumps(manifest | {"generation": value}),
                ))
                with self.assertRaisesRegex(ValueError, "manifest generation"):
                    learner.verify_lookup_payloads(self.conn, require_generation=True)

        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps(manifest | {"generation": "0123456789abcdef" * 4}),
        ))
        self.assertEqual(learner.verify_lookup_payloads(self.conn, require_generation=True), expected)

    def test_rejects_empty_or_oversized_standalone_files_before_hashing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "learner.sqlite"
            for size in (0, learner.MAX_LEARNER_DATABASE_BYTES, learner.MAX_LEARNER_DATABASE_BYTES + 1):
                with self.subTest(size=size):
                    with path.open("wb") as stream:
                        stream.truncate(size)
                    with self.assertRaisesRegex(ValueError, "learner database size"):
                        learner.verify_learner(path, "0" * 64)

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
