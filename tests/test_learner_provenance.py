import json
import sqlite3
import unittest

from kanjidb import learner_provenance


def _make_review_db() -> sqlite3.Connection:
    review = sqlite3.connect(":memory:")
    review.executescript("""
        CREATE TABLE current_approved_claim(
            id TEXT, kind TEXT, subject_type TEXT, subject_id TEXT, subject_structure_id TEXT,
            subject_literal TEXT, subject_codepoint TEXT, revision TEXT, status TEXT,
            target_language TEXT, author TEXT, license TEXT, review_state TEXT, reviewer TEXT,
            review_date TEXT, review_claim_revision TEXT, review_source_revision TEXT,
            review_rationale TEXT, locale TEXT, text_revision TEXT, text TEXT
        );
        CREATE TABLE reference(
            id TEXT, source_id TEXT, url TEXT, external_id TEXT, locator TEXT,
            revision TEXT, snapshot_hash TEXT, retrieved_at TEXT, supports_json TEXT
        );
        CREATE TABLE claim_evidence(
            claim_id TEXT, reference_id TEXT, claim_field TEXT, support_type TEXT, selector TEXT
        );
        CREATE TABLE story(
            claim_id TEXT, target_reference_id TEXT, target_selector TEXT,
            originality TEXT, fictional INTEGER, text_revision TEXT
        );
        CREATE TABLE story_occurrence(
            claim_id TEXT, ordinal INTEGER, structure_id TEXT, occurrence_id TEXT,
            label_claim_id TEXT, authored_form TEXT, crosswalk_json TEXT,
            visible_form TEXT, group_id TEXT
        );
    """)
    h1 = "a" * 64
    h2 = "b" * 64
    h3 = "c" * 64
    story_source_revisions = f"src2:{h3}|legacy|src1:v1:{h2}|src2:{h3}"
    review.executemany(
        "INSERT INTO current_approved_claim VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            ("c-lbl", "visual-name", "occurrence", "occ-1", "s1", "氵", "U+6C35", h1,
             "approved", "ja", "author1", "CC-BY-4.0", "approved", "rev1", "2026-12-01",
             h1, f"src1:v1:{h2}|src2:{h3}", "Clear label", "en", h1, "water"),
            ("c-story", "mnemonic", "character", "ch-1", None, "清", "U+6E05", h2,
             "approved", "ja", "author1", "CC-BY-4.0", "approved", "rev1", "2026-12-01",
             h2, story_source_revisions, "Story rationale", "en", h3, "Rinse blue ink in water."),
            ("c-story", "mnemonic", "character", "ch-1", None, "清", "U+6E05", h2,
             "approved", "ja", "author1", "CC-BY-4.0", "approved", "rev1", "2026-12-01",
             h2, story_source_revisions, "Story rationale", "ja", h2, "青いインクを水ですすぐ。"),
            ("c-synth", "origin", "character", "ch-2", None, "水", "non-auto-cp", "nonhex-rev",
             "approved", "ja", "author2", "CC-BY-4.0", "approved", "rev2", "2026-12-02",
             "nonhex-rcrev", "", None, "en", "nonhex-trev", "Synthetic non-hex claim"),
            ("c-null-cp", "origin", "character", "ch-3", None, None, None, h3,
             "approved", "ja", "author2", "CC-BY-4.0", "approved", "rev2", "2026-12-02",
             h3, None, None, "en", h3, "Null literal and codepoint claim"),
        ],
    )
    review.executemany(
        "INSERT INTO reference VALUES (?,?,?,?,?,?,?,?,?)",
        [
            ("r1", "src1", "https://example.org/dir/entry1", "e1", "p1", "v1", h1, "2026-12-01", "[]"),
            ("r2", "src2", "noslash-url", None, "p2", "v2", "nonhex-snap", "2026-12-02", '["a"]'),
        ],
    )
    review.executemany(
        "INSERT INTO claim_evidence VALUES (?,?,?,?,?)",
        [
            ("c-lbl", "r1", "claimText", "direct", "sec1; detail=water"),
            ("c-story", "r2", "claimText", "derived", "nosemi"),
            ("c-synth", "r1", "claimText", "direct", ""),
            ("c-story", "r1", "claimText", "direct", "left; strokes=kvg:0652a-s1,kvg:0652a-s2,kvg:0652a-s3"),
        ],
    )
    review.executemany(
        "INSERT INTO story VALUES (?,?,?,?,?,?)",
        [
            ("c-story", "r1", "character[literal='清']/reading_meaning/rmgroup[1]/meaning[1]", "original", 1, h3),
            ("c-synth", "missing-ref", "plain-selector", "original", 1, "nonhex-st"),
        ],
    )
    review.executemany(
        "INSERT INTO story_occurrence VALUES (?,?,?,?,?,?,?,?,?)",
        [
            ("c-story", 0, "s1", "kvg:06e05-g1", "c-lbl", "氵", "[]", "氵", "kvg:06e05-g1"),
            ("c-story", 1, "s1", "occ-2", "missing-lbl", "青", None, "青", "kvg:06e05-g2"),
        ],
    )
    return review


class LearnerProvenanceTests(unittest.TestCase):
    def test_round_trip_trusted_schema_off_and_index_plans(self):
        review = _make_review_db()
        queries = {
            "approved_claim": "SELECT * FROM current_approved_claim ORDER BY id,locale",
            "reference": "SELECT * FROM reference WHERE id != ? ORDER BY id",
            "claim_evidence": "SELECT * FROM claim_evidence ORDER BY claim_id,reference_id,claim_field,support_type,selector",
            "story": "SELECT * FROM story ORDER BY claim_id",
            "story_occurrence": "SELECT * FROM story_occurrence ORDER BY claim_id,ordinal",
        }
        # Match write_normalized_provenance signature (json param for reference query)
        queries["reference"] = (
            "SELECT * FROM reference WHERE id IS NOT NULL OR id IN (SELECT value FROM json_each(?)) ORDER BY id"
        )
        out = sqlite3.connect(":memory:")
        learner_provenance.write_normalized_provenance(out, review, queries, ())
        out.commit()

        # Verify exact column names & bit-for-bit values under Reader pragmas.
        out.executescript("PRAGMA query_only = ON; PRAGMA trusted_schema = OFF;")
        for table, query in queries.items():
            params = (json.dumps([]),) if table == "reference" else ()
            expected_cur = review.execute(query, params)
            expected_cols = [d[0] for d in expected_cur.description]
            expected_rows = expected_cur.fetchall()

            actual_cur = out.execute(f"SELECT * FROM {table}")
            actual_cols = [d[0] for d in actual_cur.description]
            actual_rows = actual_cur.fetchall()

            self.assertEqual(actual_cols, expected_cols, table)
            self.assertEqual(sorted(actual_rows, key=str), sorted(expected_rows, key=str), table)

        # Preserve the token sequence, including repeated tokens, for both locales.
        suffix = "WHERE id='c-story' ORDER BY locale"
        expected = review.execute(
            f"SELECT locale, review_source_revision FROM current_approved_claim {suffix}"
        ).fetchall()
        self.assertEqual([locale for locale, _ in expected], ["en", "ja"])
        out.execute("PRAGMA reverse_unordered_selects = ON")
        self.assertEqual(out.execute(
            f"SELECT locale, review_source_revision FROM approved_claim {suffix}"
        ).fetchall(), expected)
        out.execute("PRAGMA reverse_unordered_selects = OFF")

        # Verify index seeks for the Reader origin join.
        origin_plan = " ".join(
            row[3] for row in out.execute("""
                EXPLAIN QUERY PLAN
                SELECT DISTINCT c.id, c.text, r.id, r.source_id, r.url, r.locator, r.revision, r.snapshot_hash
                FROM approved_claim c
                JOIN claim_evidence e ON e.claim_id = c.id AND e.claim_field = 'claimText'
                JOIN reference r ON r.id = e.reference_id
                WHERE c.subject_literal = '清' AND c.locale = 'en'
            """)
        )
        self.assertIn("_prov_claim_char", origin_plan)
        self.assertNotIn("SCAN a", origin_plan)
        self.assertNotIn("SCAN e", origin_plan)
        self.assertNotIn("SCAN r", origin_plan)

        # Reference keeps the limited mutations required by existing Reader
        # verification paths. Both operations can roll back with their caller.
        out.execute("PRAGMA query_only = OFF")
        original_locator = out.execute("SELECT locator FROM reference WHERE id='r1'").fetchone()[0]
        out.execute("BEGIN")
        out.execute("UPDATE reference SET locator='changed' WHERE id='r1'")
        self.assertEqual(out.execute("SELECT locator FROM reference WHERE id='r1'").fetchone(), ("changed",))
        out.rollback()
        self.assertEqual(out.execute("SELECT locator FROM reference WHERE id='r1'").fetchone(), (original_locator,))

        out.execute("BEGIN")
        out.execute("DELETE FROM reference WHERE id='r2'")
        self.assertIsNone(out.execute("SELECT id FROM reference WHERE id='r2'").fetchone())
        out.rollback()
        self.assertIsNotNone(out.execute("SELECT id FROM reference WHERE id='r2'").fetchone())

        with self.assertRaisesRegex(sqlite3.IntegrityError, "reference update may change locator only"):
            out.execute("UPDATE reference SET locator='changed', source_id='other' WHERE id='r1'")

        # Keep query_only effective even for the two compatibility triggers.
        out.execute("PRAGMA query_only = ON")
        with self.assertRaisesRegex(sqlite3.OperationalError, "readonly database"):
            out.execute("UPDATE reference SET locator='changed' WHERE id='r1'")
        out.execute("PRAGMA query_only = OFF")

        # Every other public provenance view remains read-only.
        for table, key in (
            ("approved_claim", "id"),
            ("claim_evidence", "claim_id"),
            ("story", "claim_id"),
            ("story_occurrence", "claim_id"),
        ):
            for statement in (f"UPDATE {table} SET {key}={key}", f"DELETE FROM {table}"):
                with self.subTest(statement=statement), self.assertRaisesRegex(
                    sqlite3.OperationalError, f"cannot modify {table} because it is a view"
                ):
                    out.execute(statement)


if __name__ == "__main__":
    unittest.main()
