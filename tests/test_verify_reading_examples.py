from __future__ import annotations

import gzip
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from scripts import verify_reading_examples as verifier


class ReadingExampleArchiveTests(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        root = Path(workspace.name)
        self.jmdict = root / "dictionary-download"
        self.furigana = root / "furigana-download"
        self.jmdict.write_bytes(gzip.compress(
            (
                "<JMdict>"
                "<entry><ent_seq>101</ent_seq><k_ele><keb>青</keb></k_ele>"
                "<r_ele><reb>あお</reb></r_ele><sense/></entry>"
                "<entry><ent_seq>102</ent_seq><k_ele><keb>清</keb></k_ele>"
                "<r_ele><reb>せい</reb></r_ele><sense/></entry>"
                "</JMdict>"
            ).encode("utf-8")
        ))
        with zipfile.ZipFile(self.furigana, "w") as archive:
            archive.writestr("blue.json", json.dumps([
                {"text": "青", "reading": "あお", "furigana": [{"ruby": "青", "rt": "あお"}]},
            ]))
            archive.writestr("nested/clear.json", json.dumps([
                {"text": "清", "reading": "せい", "furigana": [{"ruby": "清", "rt": "せい"}]},
            ]).encode("utf-8-sig"))

        jm_source = "jmdict-e-test"
        furigana_source = "jmdict-furigana-test"
        self.sources = {
            jm_source: {"revision": "1", "sha256": hashlib.sha256(self.jmdict.read_bytes()).hexdigest()},
            furigana_source: {"revision": "2", "sha256": hashlib.sha256(self.furigana.read_bytes()).hexdigest()},
        }
        self.refs = {
            "unused-ref": self.reference(furigana_source, "Furigana.zip!unused.json"),
            "blue-ref": self.reference(furigana_source, "Furigana.zip!blue.json"),
            "clear-ref": self.reference(furigana_source, "Furigana.zip!nested/clear.json"),
            "jmdict-ref": self.reference(jm_source, "JMdict_e.gz"),
        }
        self.claims = [
            self.claim("blue-example", "blue-ref", 101, "青", "あお"),
            self.claim("clear-example", "clear-ref", 102, "清", "せい"),
        ]

    def reference(self, source: str, external_id: str) -> dict:
        return {
            "source": source,
            "externalId": external_id,
            "revision": self.sources[source]["revision"],
            "snapshotHash": self.sources[source]["sha256"],
        }

    def claim(self, claim_id: str, ruby_ref: str, sequence: int, literal: str, reading: str) -> dict:
        return {
            "id": claim_id,
            "kind": "reading-example",
            "status": "approved",
            "subject": {"type": "character", "literal": literal},
            "evidence": [
                {
                    "reference": "jmdict-ref",
                    "claimField": "claimText",
                    "supportType": "exact-jmdict-spelling-reading-pair",
                    "selector": f"ent_seq={sequence}; keb={literal}; reb={reading}; applicable sense indices=1",
                },
                {
                    "reference": ruby_ref,
                    "claimField": "claimText",
                    "supportType": "exact-single-character-ruby",
                    "selector": (f"row=1; text={literal}; reading={reading}; "
                                 f"Unicode scalar index=0 (zero-based); ruby={literal}; rt={reading}"),
                },
            ],
        }

    def verify(self) -> tuple[int, int]:
        with patch.object(verifier, "load_project", return_value=(self.claims, self.sources, self.refs)):
            return verifier.verify(self.jmdict, self.furigana)

    def test_two_references_use_distinct_members_even_at_the_same_row(self) -> None:
        self.assertEqual(self.verify(), (2, 2))
        self.claims[1]["evidence"][1]["reference"] = "blue-ref"
        with self.assertRaisesRegex(ValueError, "clear-example: Furigana row does not match"):
            self.verify()

    def test_unknown_member_names_the_bound_reference(self) -> None:
        self.refs["clear-ref"]["externalId"] = "Furigana.zip!missing.json"
        with self.assertRaisesRegex(ValueError, "clear-ref: Furigana ZIP member 'missing.json' does not exist"):
            self.verify()

    def test_malformed_member_selector_names_the_bound_reference(self) -> None:
        for external_id in (
            "Furigana.zip",
            "Furigana.zip!",
            "Furigana.zip!blue.json!extra.json",
            "Furigana.zip!/blue.json",
            "Furigana.zip!nested/../blue.json",
            "Furigana.zip!nested\\clear.json",
        ):
            with self.subTest(external_id=external_id):
                self.refs["clear-ref"]["externalId"] = external_id
                with self.assertRaisesRegex(ValueError, "clear-ref: malformed Furigana externalId"):
                    self.verify()

    def test_each_bound_reference_must_match_its_archive_pin(self) -> None:
        for ref_id, field, value, message in (
            ("clear-ref", "snapshotHash", "0" * 64, "JmdictFurigana reference SHA-256"),
            ("clear-ref", "revision", "other", "JmdictFurigana reference revision"),
            ("jmdict-ref", "snapshotHash", "0" * 64, "JMdict reference SHA-256"),
        ):
            with self.subTest(reference=ref_id, field=field):
                current = self.refs[ref_id][field]
                self.refs[ref_id][field] = value
                try:
                    with self.assertRaisesRegex(ValueError, f"{ref_id}: {message} differs"):
                        self.verify()
                finally:
                    self.refs[ref_id][field] = current
