import gzip
import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.build_compound_reading_usage import current_pairs, load_lexical_audit


XML = """<?xml version="1.0" encoding="utf-8"?>
<JMdict>
  <entry>
    <k_ele><keb>解決</keb></k_ele>
    <k_ele><keb>決定</keb></k_ele>
    <r_ele><reb>かいけつ</reb><re_restr>解決</re_restr></r_ele>
    <r_ele><reb>けってい</reb><re_restr>決定</re_restr></r_ele>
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
