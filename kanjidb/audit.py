from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from http.client import HTTPException, HTTPResponse
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .validation import validate_registry
from .yamlio import load


_READ_CHUNK_BYTES = 1024 * 1024
_PAGE_RESPONSE_LIMIT = 16 * 1024 * 1024
# The pinned Dong Chinese dictionary dump is 76,840,045 bytes.
_RAW_RESPONSE_LIMIT = 128 * 1024 * 1024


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
                    raw_snapshot = _is_raw_snapshot(ref["url"], content_type)
                    size_limit = _RAW_RESPONSE_LIMIT if raw_snapshot else _PAGE_RESPONSE_LIMIT
                    digest, retrieved_bytes = _hash_response(response, size_limit)
                    item["retrievedBytes"] = retrieved_bytes
                    if digest is None:
                        item.update(result="retrieved-too-large-to-hash",
                                    reviewReason=f"retrieved response exceeds the audit size limit of {size_limit} bytes")
                    elif raw_snapshot:
                        item.update(result="retrieved-raw-snapshot", retrievedHash=digest,
                                    hashMatches=(digest == ref["snapshotHash"]), reviewedByHuman=False)
                        if digest != ref["snapshotHash"]:
                            item["reviewReason"] = "retrieved raw bytes differ from the pinned snapshot; human review required"
                    else:
                        item.update(result="retrieved-revision-page", responseSHA256=digest,
                                    hashCompared=False, reviewedByHuman=False,
                                    reviewReason="page revision retrieved; source snapshot hash is not the rendered HTTP body hash")
            except (HTTPException, OSError, ValueError) as exc:
                item.update(result="retrieval-failed", error=f"{type(exc).__name__}: {exc}", reviewedByHuman=False)
            item["checkedAt"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        queue.append(item)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"schemaVersion": 1, "refreshPerformed": refresh, "requestedOffset": offset if refresh else None,
                                  "requestedLimit": limit if refresh else None, "humanApprovalGranted": False,
                                  "items": queue}, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return len(queue)
