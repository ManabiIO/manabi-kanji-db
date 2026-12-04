from __future__ import annotations

from contextlib import closing
import gzip
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from kanjidb import codh_catalogue, codh_history
from kanjidb.validation import validate_registry
from kanjidb.yamlio import load
from test_codh_history import database

ROOT = Path(__file__).resolve().parents[1]
COUNTS = {
    "historicalCatalogueWorks": 36,
    "historicalCatalogueAssignments": 33984,
    "historicalCatalogueCharacters": 8019,
    "historicalPrintReferenceCharacters": 8392,
}


def prepare(conn):
    conn.executescript(codh_history.SCHEMA + codh_catalogue.SCHEMA)
    conn.executescript("""
        CREATE TABLE source(
            id, url, license, license_version, license_evidence_url, revision, sha256, retrieved_at
        );
        CREATE TABLE reference(id, source_id, url, external_id, revision, snapshot_hash, retrieved_at);
    """)
    registry = ROOT / "sources/registry.yaml"
    sources, references = validate_registry(load(registry), registry)
    source = sources[codh_catalogue.SOURCE_ID]
    conn.execute("INSERT INTO source VALUES (?,?,?,?,?,?,?,?)", (
        codh_catalogue.SOURCE_ID, *(source[field] for field in codh_catalogue.SOURCE_FIELDS),
    ))
    conn.executemany("INSERT INTO reference VALUES (?,?,?,?,?,?,?)", (
        tuple(references[ref_id][field] for field in codh_catalogue.REF_FIELDS)
        for ref_id in sorted(codh_catalogue.reference_ids())
    ))
    codh_history.build_historical_references(conn, ROOT)


class CODHCatalogueTests(unittest.TestCase):
    def test_all_dictionary_entries_and_exact_variant_lookup(self):
        with gzip.open(ROOT / "sources/kanjidic2-2026-332.xml.gz", "rb") as file:
            entries = ET.parse(file).getroot().findall("character")
        scalars = {ord(entry.findtext("literal")) for entry in entries}
        self.assertEqual(len(scalars), 13108)
        with closing(database(scalars)) as conn:
            prepare(conn)
            self.assertEqual(codh_catalogue.build_catalogue(conn, ROOT), COUNTS)
            self.assertEqual(codh_catalogue.verify_catalogue(conn, ROOT, required=True), COUNTS)
            rows = conn.execute("""
                SELECT work_id, catalogue_entry_url, gallery_url
                FROM historical_print_reference WHERE scalar=? ORDER BY work_id
            """, (ord("神"),)).fetchall()
            self.assertEqual(rows, [
                (work, f"https://codh.rois.ac.jp/tensho/book/{work}/#U+FA19",
                 f"https://codh.rois.ac.jp/tensho/unicode/U+FA19/#{work}")
                for work in ("TE00002", "TE00033")
            ])
            self.assertIsNone(conn.execute("""
                SELECT 1 FROM historical_print_reference WHERE scalar=? AND work_id=?
            """, (ord("神"), "TE00002")).fetchone())
            self.assertIsNone(conn.execute("""
                SELECT 1 FROM historical_print_reference WHERE scalar=?
            """, (ord("国"),)).fetchone())
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            plan = conn.execute("""
                EXPLAIN QUERY PLAN SELECT gallery_url FROM historical_print_reference WHERE scalar=?
            """, (ord("年"),)).fetchall()
            self.assertTrue(any("SEARCH a USING PRIMARY KEY (scalar=?)" in row[-1] for row in plan), plan)

    def test_older_snapshot_and_incorrect_locator(self):
        with closing(database(map(ord, "年下〓"))) as conn:
            self.assertEqual(codh_catalogue.verify_catalogue(conn, ROOT), {})
            with self.assertRaisesRegex(ValueError, "historical print reference schema"):
                codh_catalogue.verify_catalogue(conn, ROOT, required=True)
            prepare(conn)
            codh_catalogue.build_catalogue(conn, ROOT)
            self.assertIsNone(conn.execute("""
                SELECT 1 FROM historical_print_reference WHERE scalar=0x3013
            """).fetchone())
            definition, = conn.execute(
                "SELECT sql FROM sqlite_schema WHERE name='historical_print_reference'"
            ).fetchone()
            conn.executescript("DROP VIEW historical_print_reference; " + definition.replace("#U+", "#wrong"))
            with self.assertRaisesRegex(ValueError, "lookup links or provenance differ"):
                codh_catalogue.verify_catalogue(conn, ROOT, required=True)
