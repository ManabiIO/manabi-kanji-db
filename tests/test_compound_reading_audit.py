import gzip
import hashlib
from io import BytesIO
import json
import sqlite3
from pathlib import Path
import tempfile
import unittest

from kanjidb import learner
from kanjidb.learner_metadata import COMPOUND_EVIDENCE_ASSET, project_compound_readings
from scripts.build_compound_reading_usage import current_pairs, load_lexical_audit


XML = """<?xml version="1.0" encoding="utf-8"?>
<JMdict>
  <entry>
    <ent_seq>12345</ent_seq>
    <k_ele><keb>解決</keb></k_ele>
    <k_ele><keb>決定</keb></k_ele>
    <r_ele><reb>かいけつ</reb><re_restr>解決</re_restr></r_ele>
    <r_ele><reb>けってい</reb><re_restr>決定</re_restr></r_ele>
    <sense><stagk>解決</stagk><misc>archaic</misc></sense>
    <sense><stagk>解決</stagk></sense>
    <sense><stagk>決定</stagk><misc>archaic</misc></sense>
  </entry>
</JMdict>
""".encode("utf-8")


class CompoundReadingAuditTests(unittest.TestCase):
    def test_audit_parses_the_same_bytes_accounted_for_by_both_hashes(self):
        archive = gzip.compress(XML, mtime=0)
        archive_sha = hashlib.sha256(archive).hexdigest()
        reference = {"id": "test-jmdict", "url": "https://example.com/JMdict_e.gz", "snapshotHash": archive_sha}
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "JMdict_e.gz"
            path.write_bytes(archive)
            xml, receipt = load_lexical_audit(path, reference)
        self.assertEqual(receipt, {
            "url": reference["url"],
            "archiveSHA256": archive_sha,
            "xmlSHA256": hashlib.sha256(XML).hexdigest(),
        })
        self.assertEqual(current_pairs(xml, {
            ("解決", "かいけつ"), ("決定", "けってい"), ("解決", "けってい"),
        }), {("解決", "かいけつ")})

    def test_rejects_different_archive_even_when_xml_matches(self):
        reference = {"id": "test-jmdict", "snapshotHash": hashlib.sha256(gzip.compress(XML, mtime=0)).hexdigest()}
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "JMdict_e.gz"
            path.write_bytes(gzip.compress(XML, mtime=1))
            with self.assertRaisesRegex(ValueError, "does not match reference test-jmdict"):
                load_lexical_audit(path, reference)

    def test_dictionary_locator_names_the_first_applicable_nonarchaic_sense(self):
        self.assertEqual(current_pairs(BytesIO(XML), {
            ("解決", "かいけつ"), ("決定", "けってい"),
        }, with_locators=True), {("解決", "かいけつ"): ("12345", 2)})

    def test_preferred_sense_must_match_entry_and_survive_all_restrictions(self):
        pair = ("解決", "かいけつ")
        xml = XML.replace(b"</entry>", b"<sense/><sense><stagr>other</stagr></sense></entry>")
        for entry, sense, valid in (("12345", 4, True), ("12345", 1, False),
                                    ("12345", 5, False), ("99999", 4, False)):
            with self.subTest(entry=entry, sense=sense):
                selected = current_pairs(BytesIO(xml), {pair}, with_locators=True,
                                         preferred_senses={pair: (entry, sense)})
                self.assertEqual(selected, {pair: (entry, sense)} if valid else {})

    def test_all_qualifiers_have_a_shipped_recountable_cohort(self):
        root = Path(__file__).resolve().parents[1]
        evidence = json.loads((root / "data/compound-reading-usage.json").read_text())
        usage = project_compound_readings(evidence, set(evidence["characters"]))
        self.assertEqual(sum(map(len, usage.values())), 52)
        metadata = {"compoundReadingUsage": usage}
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("CREATE TABLE asset(name, data)")
        with self.assertRaisesRegex(ValueError, "missing compound-reading-evidence"):
            learner.verify_compound_evidence(conn, metadata)
        conn.execute("INSERT INTO asset VALUES (?, ?)", (COMPOUND_EVIDENCE_ASSET, json.dumps(evidence)))
        learner.verify_compound_evidence(conn, metadata)
        citations = list(learner.metadata_citations(metadata))
        self.assertEqual({ref for _, ref, _ in citations}, set(evidence["sourceReferences"].values()))
        for char, readings in usage.items():
            for reading in readings:
                self.assertEqual(reading["evidenceID"], f"{char}/{reading['reading']}")
                self.assertEqual(reading["evidenceAsset"], COMPOUND_EVIDENCE_ASSET)
                self.assertEqual(set(reading["compoundReadingReferences"]), set(evidence["sourceReferences"].values()))

        item, = evidence["characters"]["個"]
        one = next(row for row in item["cohortRows"] if row["word"] == "一個")
        self.assertEqual((one["factRow"], one["globalRank"], one["novelRank"]), (23856, 5048, 3637))
        self.assertEqual((one["entryID"], one["qualifiedSense"], one["alignedReading"]), ("1162290", 1, "コ"))
        # Lose the novel membership while preserving the global sample and both published counts.
        one["novelRank"] = None
        conn.execute("UPDATE asset SET data=?", (json.dumps(evidence),))
        with self.assertRaisesRegex(ValueError, "novelRank counts for 個"):
            learner.verify_compound_evidence(conn, metadata)
