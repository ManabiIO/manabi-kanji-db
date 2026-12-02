from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from http.client import HTTPException, HTTPResponse
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from .validation import validate_registry
from .yamlio import load


_READ_CHUNK_BYTES = 1024 * 1024
_PAGE_RESPONSE_LIMIT = 16 * 1024 * 1024
# The pinned Dong Chinese dictionary dump is 76,840,045 bytes.
_RAW_RESPONSE_LIMIT = 128 * 1024 * 1024
_REVISION_PATH = re.compile(
    r"/(?:wiki/|w/index\.php/)?special:(?:permanentlink|permalink|redirect/revision)/([0-9]+)/?",
    re.IGNORECASE,
)


def _revision_pin(url: str) -> tuple[str | None, str | None]:
    """Return the single unambiguous MediaWiki revision ID encoded in a URL."""
    parts = urlsplit(url)
    query = parse_qs(parts.query, keep_blank_values=True)
    query_ids = query.get("oldid", [])
    path = unquote(parts.path)
    match = _REVISION_PATH.fullmatch(path)
    title_values = query.get("title", [])
    title_matches = [_REVISION_PATH.fullmatch("/wiki/" + title) for title in title_values]
    title_ids = [title_match.group(1) for title_match in title_matches if title_match]
    path_ids = ([match.group(1)] if match else []) + title_ids
    if len(set(path_ids)) > 1:
        return None, "ambiguous"
    path_id = path_ids[0] if path_ids else None
    if any(not (value.isascii() and value.isdigit()) for value in query_ids):
        return None, "ambiguous"
    candidates = {value.lstrip("0") or "0" for value in query_ids}
    if path_id:
        candidates.add(path_id.lstrip("0") or "0")
    if "0" in candidates:
        return None, "ambiguous"
    if len(candidates) > 1:
        return None, "ambiguous"
    if candidates and (any(value in {"next", "prev", "cur"} for value in query.get("direction", []))
                       or any(value for value in query.get("diff", []))):
        return None, "direction or diff parameter changes the requested MediaWiki representation"
    return (next(iter(candidates)), None) if candidates else (None, None)


def _same_revision_wiki(requested_url: str, final_url: str) -> bool:
    requested, final = urlsplit(requested_url), urlsplit(final_url)
    return ((requested.hostname or "").casefold(), requested.port) == (
        (final.hostname or "").casefold(), final.port
    )


def _is_mediawiki_url(url: str) -> bool:
    parts = urlsplit(url)
    host = (parts.hostname or "").casefold().rstrip(".")
    if any(host == domain or host.endswith("." + domain) for domain in
           ("wikimedia.org", "wikipedia.org", "wiktionary.org", "mediawiki.org")):
        return True
    path = unquote(parts.path).casefold()
    return (path.startswith("/wiki/") or path.endswith("/w/index.php")
            or _REVISION_PATH.fullmatch(path) is not None
            or any(_REVISION_PATH.fullmatch("/wiki/" + title) for title in
                   parse_qs(parts.query, keep_blank_values=True).get("title", [])))


def _revision_pin_result(requested_url: str, final_url: str, registered_revision: str) -> tuple[str, str | None, str | None]:
    """Classify redirects of a revision-pinned URL before treating bytes as retrieved."""
    requested_id, requested_error = _revision_pin(requested_url)
    if requested_error:
        return "ambiguous", None, "requested URL contains conflicting or invalid revision identifiers"
    expected_id = None
    if registered_revision.isascii() and registered_revision.isdigit():
        expected_id = registered_revision.lstrip("0") or "0"
        if expected_id == "0":
            expected_id = None
    if expected_id is not None and requested_id is None and _is_mediawiki_url(requested_url):
        return "lost", expected_id, "registered numeric revision is missing from the source URL; manual review required"
    if requested_id is None:
        return "unrecognized", None, None
    if expected_id is not None and requested_id != expected_id:
        return "changed", requested_id, f"source URL pins revision {requested_id} but registry pins {expected_id}; manual review required"
    if not _same_revision_wiki(requested_url, final_url):
        return "cross-wiki", requested_id, "revision-pinned URL redirected to a different wiki; manual review required"
    final_id, final_error = _revision_pin(final_url)
    if final_error:
        return "ambiguous", requested_id, "redirect destination contains conflicting revision identifiers; manual review required"
    if final_id is None:
        return "lost", requested_id, "redirect destination dropped the pinned revision; manual review required"
    if final_id != requested_id:
        return "changed", requested_id, f"redirect changed pinned revision {requested_id} to {final_id}; manual review required"
    return "matched", requested_id, None


def _is_raw_snapshot(url: str, content_type: str | None) -> bool:
    parts = urlsplit(url.lower())
    return (
        parts.hostname in {"raw.githubusercontent.com", "upload.wikimedia.org"}
        or "raw" in parse_qs(parts.query).get("action", [])
        or parts.path.endswith((".gz", ".zip", ".svg", ".csv", ".tsv", ".jsonl"))
        or (content_type or "").startswith(("image/", "audio/", "video/"))
        or content_type in {"application/pdf", "application/octet-stream", "application/gzip", "application/zip"}
    )


def _hash_response(response: HTTPResponse, limit: int) -> tuple[str | None, int]:
    digest = hashlib.sha256()
    retrieved_bytes = 0
    while chunk := response.read(min(_READ_CHUNK_BYTES, limit + 1 - retrieved_bytes)):
        retrieved_bytes += len(chunk)
        if retrieved_bytes > limit:
            return None, retrieved_bytes
        digest.update(chunk)
    return digest.hexdigest(), retrieved_bytes


def audit(root: Path, output: Path, *, refresh: bool, limit: int = 100, offset: int = 0) -> int:
    if limit < 1 or offset < 0:
        raise ValueError("citation audit limit must be positive and offset must be nonnegative")
    registry_path = root / "sources" / "registry.yaml"
    _, refs = validate_registry(load(registry_path), registry_path)
    queue = []
    ordered = sorted(refs.items())
    stop = offset + limit if refresh else len(ordered)
    selected = set(range(offset, min(stop, len(ordered))))
    for index, (rid, ref) in enumerate(ordered):
        item = {"reference": rid, "url": ref["url"], "revision": ref["revision"], "snapshotHash": ref["snapshotHash"],
                "result": "pinned-not-retrieved", "reviewedByHuman": False}
        if refresh:
            if index not in selected:
                item.update(result="not-in-requested-batch", reviewedByHuman=False)
                queue.append(item)
                continue
            req = urllib.request.Request(ref["url"], headers={"User-Agent": "manabi-kanji-db-citation-audit/1.0"}, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=12) as response:
                    headers = getattr(response, "headers", None)
                    content_type = headers.get_content_type() if headers and hasattr(headers, "get_content_type") else None
                    item.update(httpStatus=response.status, finalURL=response.geturl(), contentType=content_type)
                    pin_status, requested_revision, pin_reason = _revision_pin_result(
                        ref["url"], response.geturl(), ref["revision"]
                    )
                    if pin_status != "unrecognized":
                        item.update(revisionPinStatus=pin_status, requestedRevision=requested_revision,
                                    reviewedByHuman=False)
                    pin_review_required = pin_status not in {"unrecognized", "matched"}
                    if pin_status == "matched":
                        item["reviewDisposition"] = "transport-only"
                    elif pin_review_required:
                        item.update(reviewDisposition="manual-review-required", reviewReason=pin_reason)
                    raw_snapshot = _is_raw_snapshot(ref["url"], content_type)
                    if pin_review_required and raw_snapshot:
                        item.update(result="revision-pin-review-required")
                        item["checkedAt"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
                        queue.append(item)
                        continue
                    size_limit = _RAW_RESPONSE_LIMIT if raw_snapshot else _PAGE_RESPONSE_LIMIT
                    digest, retrieved_bytes = _hash_response(response, size_limit)
                    item["retrievedBytes"] = retrieved_bytes
                    if digest is None:
                        item.update(result="retrieved-too-large-to-hash",
                                    reviewReason=f"retrieved response exceeds the audit size limit of {size_limit} bytes")
                        if pin_review_required:
                            item["reviewReason"] = f"{pin_reason}; {item['reviewReason']}"
                        elif pin_status == "matched":
                            item["reviewReason"] += "; revision identity is a transport check only, not content approval"
                    elif raw_snapshot:
                        item.update(result="retrieved-raw-snapshot", retrievedHash=digest,
                                    hashMatches=(digest == ref["snapshotHash"]), reviewedByHuman=False)
                        if digest != ref["snapshotHash"]:
                            item["reviewReason"] = "retrieved raw bytes differ from the pinned snapshot; human review required"
                            item["reviewDisposition"] = "manual-review-required"
                        elif pin_status == "matched":
                            item["reviewReason"] = "raw bytes match the pinned snapshot and revision ID; this is a transport check only, not claim approval"
                    else:
                        item.update(result="retrieved-revision-page", responseSHA256=digest,
                                    hashCompared=False, reviewedByHuman=False,
                                    reviewReason="page revision retrieved; source snapshot hash is not the rendered HTTP body hash")
                        if pin_status == "matched":
                            item["reviewReason"] += "; requested and redirected revision identifiers match (transport check only, not content approval)"
                        elif pin_review_required:
                            item["reviewReason"] = f"{pin_reason}; rendered page body hash is transport evidence only"
            except (HTTPException, OSError, ValueError) as exc:
                item.update(result="retrieval-failed", error=f"{type(exc).__name__}: {exc}", reviewedByHuman=False)
            item["checkedAt"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        queue.append(item)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"schemaVersion": 1, "refreshPerformed": refresh, "requestedOffset": offset if refresh else None,
                                  "requestedLimit": limit if refresh else None, "humanApprovalGranted": False,
                                  "items": queue}, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return len(queue)
