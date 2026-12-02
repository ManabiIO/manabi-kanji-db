from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from email.message import Message
from http.client import IncompleteRead
from io import BytesIO
from pathlib import Path
from unittest.mock import call, patch

import yaml

from kanjidb.audit import audit


class FakeResponse:
    status = 200

    def __init__(self, body: bytes, content_type: str, final_url: str) -> None:
        self.body = body
        self.stream = BytesIO(body)
        self.final_url = final_url
        self.headers = Message()
        self.headers["Content-Type"] = content_type

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        return None

    def read(self, limit: int) -> bytes:
        return self.stream.read(limit)

    def geturl(self) -> str:
        return self.final_url


class CitationAuditTests(unittest.TestCase):
    def run_audit(self, url: str, response: FakeResponse, revision: str = "rev-1") -> dict:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "queue.json"
            registry = {
                "version": 1,
                "sources": [{
                    "id": "test-source", "author": "Test", "project": "Test source",
                    "url": "https://example.test/", "license": "CC-BY-SA", "licenseVersion": "4.0",
                    "licenseEvidenceURL": "https://example.test/license", "scope": "test scope",
                    "attribution": "Test", "modifications": "None", "sourceLanguage": "en",
                    "upstream": [], "revision": "rev-1", "sha256": None,
                    "acquisitionMethod": "test fixture", "retrievedAt": "2026-11-27T00:00:00Z",
                }],
                "references": [{
                    "id": "test-reference", "source": "test-source", "url": url,
                    "externalId": "test", "locator": "exact test locator", "revision": revision,
                    "snapshotHash": hashlib.sha256(response.body).hexdigest(), "retrievedAt": "2026-11-27T00:00:00Z",
                    "supports": ["test citation audit"],
                }],
            }
            (root / "sources").mkdir()
            (root / "sources/registry.yaml").write_text(yaml.safe_dump(registry, sort_keys=False))
            with patch("kanjidb.audit.urllib.request.urlopen", return_value=response):
                audit(root, output, refresh=True, limit=1)
            return json.loads(output.read_text())["items"][0]

    def test_image_response_from_extensionless_endpoint_is_hash_checked(self) -> None:
        image = b"pinned image bytes"
        url = "https://example.test/ShowImage.ashx?character=%E6%97%A5"
        item = self.run_audit(url, FakeResponse(image, "image/png", url))
        self.assertEqual(item["result"], "retrieved-raw-snapshot")
        self.assertTrue(item["hashMatches"])
        self.assertEqual(item["finalURL"], "https://example.test/ShowImage.ashx?character=%E6%97%A5")
        self.assertEqual(item["contentType"], "image/png")

    def test_revision_page_redirect_to_different_revision_preserves_transport_fields_and_requires_review(self) -> None:
        page = b"<html>current page</html>"
        response = FakeResponse(page, "text/html", "https://example.test/wiki?oldid=18")
        item = self.run_audit("https://example.test/wiki?oldid=17", response)
        self.assertEqual(item["result"], "retrieved-revision-page")
        self.assertEqual(item["revisionPinStatus"], "changed")
        self.assertEqual(item["reviewDisposition"], "manual-review-required")
        self.assertEqual(item["finalURL"], "https://example.test/wiki?oldid=18")
        self.assertEqual(item["contentType"], "text/html")
        self.assertIn("manual review required", item["reviewReason"])
        self.assertEqual(item["responseSHA256"], hashlib.sha256(page).hexdigest())
        self.assertFalse(item["hashCompared"])

    def test_revision_pinned_page_accepts_equivalent_permanent_link_and_marks_transport_only(self) -> None:
        page = b"<html>pinned revision</html>"
        response = FakeResponse(page, "text/html", "https://example.test/wiki/Special:PermanentLink/17")
        item = self.run_audit("https://example.test/wiki?oldid=17", response)

        self.assertEqual(item["result"], "retrieved-revision-page")
        self.assertEqual(item["revisionPinStatus"], "matched")
        self.assertEqual(item["requestedRevision"], "17")
        self.assertIn("transport check only", item["reviewReason"])
        self.assertFalse(item["reviewedByHuman"])

    def test_revision_pin_recognizes_title_query_permanent_link_and_numeric_equivalence(self) -> None:
        response = FakeResponse(b"page", "text/html",
                                "https://example.test/w/index.php?title=Special%3APermanentLink%2F17")
        item = self.run_audit("https://example.test/w/index.php?oldid=0017", response)

        self.assertEqual(item["result"], "retrieved-revision-page")
        self.assertEqual(item["revisionPinStatus"], "matched")
        self.assertEqual(item["requestedRevision"], "17")

    def test_revision_pin_recognizes_permalink_shortcut(self) -> None:
        item = self.run_audit("https://example.test/wiki?oldid=17",
                              FakeResponse(b"page", "text/html", "https://example.test/wiki/Special:Permalink/17"))
        self.assertEqual(item["revisionPinStatus"], "matched")

    def test_revision_pin_does_not_match_arbitrary_article_path_text(self) -> None:
        item = self.run_audit("https://example.test/articles/Special:PermanentLink/17-explained",
                              FakeResponse(b"page", "text/html", "https://example.test/articles/Special:PermanentLink/17-explained"))
        self.assertNotIn("revisionPinStatus", item)
        self.assertEqual(item["result"], "retrieved-revision-page")

    def test_revision_pinned_redirect_to_newer_revision_requires_manual_review(self) -> None:
        item = self.run_audit("https://example.test/wiki?oldid=17",
                              FakeResponse(b"page", "text/html", "https://example.test/wiki?oldid=18"))

        self.assertEqual(item["result"], "retrieved-revision-page")
        self.assertEqual(item["revisionPinStatus"], "changed")
        self.assertEqual(item["reviewDisposition"], "manual-review-required")
        self.assertIn("manual review required", item["reviewReason"])
        self.assertFalse(item["reviewedByHuman"])
        self.assertIn("responseSHA256", item)
        self.assertFalse(item["hashCompared"])

    def test_revision_pinned_redirect_that_drops_revision_requires_manual_review(self) -> None:
        item = self.run_audit("https://example.test/wiki?oldid=17",
                              FakeResponse(b"page", "text/html", "https://example.test/wiki/Article"))

        self.assertEqual(item["result"], "retrieved-revision-page")
        self.assertEqual(item["revisionPinStatus"], "lost")
        self.assertEqual(item["reviewDisposition"], "manual-review-required")

    def test_revision_pinned_cross_wiki_redirect_requires_manual_review_even_for_raw_bytes(self) -> None:
        item = self.run_audit("https://example.test/wiki?oldid=17",
                              FakeResponse(b"image", "image/png", "https://other.example/wiki?oldid=17"))

        self.assertEqual(item["result"], "revision-pin-review-required")
        self.assertEqual(item["revisionPinStatus"], "cross-wiki")
        self.assertEqual(item["reviewDisposition"], "manual-review-required")
        self.assertNotIn("hashMatches", item)

    def test_conflicting_revision_identifiers_require_manual_review(self) -> None:
        item = self.run_audit("https://example.test/wiki?oldid=17&oldid=18",
                              FakeResponse(b"page", "text/html", "https://example.test/wiki?oldid=17"))

        self.assertEqual(item["result"], "retrieved-revision-page")
        self.assertEqual(item["revisionPinStatus"], "ambiguous")
        self.assertEqual(item["reviewDisposition"], "manual-review-required")

    def test_noncanonical_revision_selectors_require_manual_review(self) -> None:
        for selector in ("oldid=0", "oldid=１７", "oldid=17&direction=next",
                         "oldid=17&direction=cur", "oldid=17&diff=18"):
            with self.subTest(selector=selector):
                item = self.run_audit("https://example.test/wiki?" + selector,
                                      FakeResponse(b"page", "text/html", "https://example.test/wiki?oldid=17"))
                self.assertEqual(item["result"], "retrieved-revision-page")
                self.assertEqual(item["revisionPinStatus"], "ambiguous")
                self.assertEqual(item["reviewDisposition"], "manual-review-required")

    def test_registry_revision_must_match_the_numeric_url_pin(self) -> None:
        item = self.run_audit("https://example.test/wiki?oldid=17",
                              FakeResponse(b"page", "text/html", "https://example.test/wiki?oldid=17"),
                              revision="18")
        self.assertEqual(item["revisionPinStatus"], "changed")
        self.assertEqual(item["reviewDisposition"], "manual-review-required")

    def test_numeric_registry_revision_missing_from_url_requires_review(self) -> None:
        item = self.run_audit("https://example.test/wiki/Article",
                              FakeResponse(b"page", "text/html", "https://example.test/wiki/Article"),
                              revision="17")
        self.assertEqual(item["revisionPinStatus"], "lost")
        self.assertEqual(item["reviewDisposition"], "manual-review-required")

    def test_numeric_non_wiki_release_revision_keeps_raw_hash_verification(self) -> None:
        url = "https://example.test/releases/2026/data.csv"
        item = self.run_audit(url, FakeResponse(b"pinned release bytes", "application/octet-stream", url),
                              revision="2026")
        self.assertEqual(item["result"], "retrieved-raw-snapshot")
        self.assertTrue(item["hashMatches"])
        self.assertNotIn("revisionPinStatus", item)

    def test_unpinned_url_with_mediawiki_modifiers_keeps_legacy_result(self) -> None:
        url = "https://example.test/wiki/Article?diff=1&direction=next"
        item = self.run_audit(url, FakeResponse(b"page", "text/html", url))
        self.assertEqual(item["result"], "retrieved-revision-page")
        self.assertNotIn("revisionPinStatus", item)

    def test_unpinned_ordinary_page_keeps_legacy_result_shape(self) -> None:
        item = self.run_audit("https://example.test/wiki/Article",
                              FakeResponse(b"page", "text/html", "https://example.test/wiki/Article"))

        self.assertEqual(item["result"], "retrieved-revision-page")
        self.assertNotIn("revisionPinStatus", item)

    def test_dong_dump_is_streamed_past_the_rendered_page_limit(self) -> None:
        url = "https://data.dong-chinese.com/dump/dictionary_char_2025-12-27.jsonl"
        body = b'{"a": 1}\n'
        response = FakeResponse(body, "text/plain", url)
        with (
            patch("kanjidb.audit._PAGE_RESPONSE_LIMIT", 5),
            patch("kanjidb.audit._RAW_RESPONSE_LIMIT", len(body)),
            patch("kanjidb.audit._READ_CHUNK_BYTES", 4),
            patch.object(response, "read", wraps=response.read) as read,
        ):
            item = self.run_audit(url, response)
            page_url = "https://example.test/wiki?oldid=17"
            page_item = self.run_audit(page_url, FakeResponse(body, "text/html", page_url))

        self.assertEqual(read.call_args_list, [call(4), call(4), call(2), call(1)])
        self.assertEqual(item["result"], "retrieved-raw-snapshot")
        self.assertEqual(item["retrievedBytes"], len(body))
        self.assertTrue(item["hashMatches"])
        self.assertEqual(page_item["result"], "retrieved-too-large-to-hash")

    def test_archive_url_is_hash_checked_with_generic_content_type(self) -> None:
        urls = [
            "https://www.edrdg.org/pub/Nihongo/JMdict_e.gz",
            "https://github.com/Doublevil/JmdictFurigana/releases/download/2.3.1%2B2026-10-25/JmdictFurigana.json.zip",
        ]
        final_url = "https://example.test/asset"
        for url in urls:
            with self.subTest(url=url):
                response = FakeResponse(b"pinned archive bytes", "text/plain", final_url)
                item = self.run_audit(url, response)
                self.assertEqual(item["result"], "retrieved-raw-snapshot")
                self.assertTrue(item["hashMatches"])
                self.assertEqual(item["finalURL"], final_url)

    def test_oversized_raw_response_stops_at_one_byte_over_limit(self) -> None:
        url = "https://example.test/dump.jsonl"
        response = FakeResponse(b"a" * 20, "text/plain", url)
        with (
            patch("kanjidb.audit._RAW_RESPONSE_LIMIT", 8),
            patch("kanjidb.audit._READ_CHUNK_BYTES", 4),
            patch.object(response, "read", wraps=response.read) as read,
        ):
            item = self.run_audit(url, response)

        self.assertEqual(read.call_args_list, [call(4), call(4), call(1)])
        self.assertEqual(item["result"], "retrieved-too-large-to-hash")
        self.assertEqual(item["retrievedBytes"], 9)
        self.assertIn("8 bytes", item["reviewReason"])
        self.assertIn("checkedAt", item)
        self.assertNotIn("retrievedHash", item)

    def test_interrupted_stream_records_retrieval_error(self) -> None:
        url = "https://example.test/dump.jsonl"
        response = FakeResponse(b"expected full body", "text/plain", url)
        with patch.object(response, "read", side_effect=[b"first chunk", IncompleteRead(b"partial", 7)]):
            item = self.run_audit(url, response)

        self.assertEqual(item["result"], "retrieval-failed")
        self.assertIn("IncompleteRead", item["error"])
        self.assertEqual(item["httpStatus"], 200)
        self.assertNotIn("retrievedHash", item)


if __name__ == "__main__":
    unittest.main()
