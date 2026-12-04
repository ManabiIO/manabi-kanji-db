#!/usr/bin/env python3
"""Import approved, independently reviewed historical-origin lessons.

The staged approval JSON is retained byte-for-byte as the public review
receipt. This adapter creates claim YAML, exact source references, and learner
history selections without importing private research captures.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from stat import S_IMODE
from urllib.parse import quote

import yaml


SOURCE_IDS = {
    "kanjipedia-citation-only": "kanjipedia-origin-u{scalar:x}",
    "cuhk-lexis-kanji-history": "cuhk-origin-u{scalar:x}",
    "zdic-classical-citation-only": "zdic-origin-u{scalar:x}",
}
SUPPORT_TYPES = {
    "kanjipedia-citation-only": "japanese-dictionary-formation",
    "cuhk-lexis-kanji-history": "formation-account",
    "zdic-classical-citation-only": "historical-source-citation",
}
SOURCE_ROOTS = {
    "kanjipedia-citation-only": "https://www.kanjipedia.jp/",
    "cuhk-lexis-kanji-history": "https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/",
    "zdic-classical-citation-only": "https://zdic.net/",
}
COHORTS = {"joyo", "frequent-non-joyo"}
REVIEWED_VARIANTS = dict(zip("気変悪様叱龍噛掴剥頬", "氣變惡樣𠮟竜嚙摑剝頰", strict=True))


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def yaml_bytes(value: object) -> bytes:
    return yaml.safe_dump(
        value, allow_unicode=True, sort_keys=False, width=100, explicit_start=True
    ).encode("utf-8")


def editorial_identity(name: str) -> str:
    normalized = " ".join(name.casefold().split())
    agent = re.search(r"(?<![a-z0-9_/-])(/root(?:/[a-z0-9_-]+)*)(?![a-z0-9_/-])", normalized)
    return agent[1] if agent else normalized


def validate_reference(character: str, ref: dict) -> None:
    if not isinstance(ref, dict) or ref.get("source") not in SOURCE_IDS:
        raise ValueError(f"{character}: unsupported reference source")
    for key in ("url", "externalId", "locator", "revision", "snapshotHash", "retrievedAt"):
        if not isinstance(ref.get(key), str) or not ref[key].strip():
            raise ValueError(f"{character}: reference lacks {key}")
    source = ref["source"]
    headword = ref["externalId"]
    if headword not in (character, REVIEWED_VARIANTS.get(character)) or headword not in ref["locator"]:
        raise ValueError(f"{character}: reference headword is not anchored to the reviewed character")
    encoded_headword = quote(headword, safe="")
    source_root = SOURCE_ROOTS[source]
    if source == "kanjipedia-citation-only":
        page_id = ref.get("externalPageId")
        if not isinstance(page_id, str) or not re.fullmatch(r"[0-9]{10}", page_id):
            raise ValueError(f"{character}: missing Kanjipedia page ID")
        expected_url = f"{source_root}kanji/{page_id}"
    elif source == "cuhk-lexis-kanji-history":
        expected_url = f"{source_root}search.php?word={encoded_headword}"
        if "形義通解" not in ref["locator"]:
            raise ValueError(f"{character}: missing CUHK formation passage")
    else:
        expected_url = f"{source_root}hant/{encoded_headword}"
    if ref["url"] != expected_url:
        raise ValueError(f"{character}: reference URL does not match its source and page ID")

    if not re.fullmatch(r"[0-9a-f]{64}", ref["snapshotHash"]):
        raise ValueError(f"{character}: malformed reference snapshot SHA-256")
    if ref.get("rawResponseSha256") != ref["snapshotHash"]:
        raise ValueError(f"{character}: response SHA-256 does not match the approved snapshot")
    section_hash = ref.get("sectionSha256")
    if section_hash is not None or source == "cuhk-lexis-kanji-history":
        if not isinstance(section_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", section_hash):
            raise ValueError(f"{character}: malformed reference section SHA-256")
    retrieved_at = ref["retrievedAt"]
    if not retrieved_at.endswith("Z") or "T" not in retrieved_at:
        raise ValueError(f"{character}: reference retrieval timestamp must be in UTC")
    try:
        datetime.fromisoformat(retrieved_at)
    except ValueError as exc:
        raise ValueError(f"{character}: malformed reference retrieval timestamp") from exc
    supports = ref.get("supports")
    if not isinstance(supports, list) or not supports or any(
        not isinstance(item, str) or not item.strip() for item in supports
    ):
        raise ValueError(f"{character}: reference lacks specific source support")


def validate_review_record(record: dict, expected_cohort: str) -> None:
    character = record.get("character")
    if not isinstance(character, str) or len(character) != 1 or 0xD800 <= ord(character) <= 0xDFFF:
        raise ValueError("review record must identify one Unicode scalar")
    if record.get("cohort") != expected_cohort or expected_cohort not in COHORTS:
        raise ValueError(f"{character}: unexpected cohort")
    if type(record.get("rank")) is not int or record["rank"] < 1:
        raise ValueError(f"{character}: invalid cohort rank")
    text = record.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{character}: empty approved text")
    wording_hash = sha256(text.encode("utf-8"))
    if wording_hash != record.get("reviewedTextSha256") or wording_hash != record.get("wordingSHA256"):
        raise ValueError(f"{character}: approved wording hash mismatch")
    for key in ("author", "reviewer", "reviewRationale"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"{character}: missing {key}")
    if editorial_identity(record["author"]) == editorial_identity(record["reviewer"]):
        raise ValueError(f"{character}: author and reviewer must be independent")

    refs = record.get("references")
    if not isinstance(refs, list) or not refs:
        raise ValueError(f"{character}: missing exact references")
    for ref in refs:
        validate_reference(character, ref)
    sources = {ref["source"] for ref in refs}
    if len(sources) != len(refs) or "kanjipedia-citation-only" not in sources:
        raise ValueError(f"{character}: expected one Japanese reference and no repeated source")
    reviewed = record.get("reviewedReferences")
    if not isinstance(reviewed, list) or not all(isinstance(item, str) for item in reviewed) or (
        sorted(reviewed) != sorted(ref["snapshotHash"] for ref in refs)
    ):
        raise ValueError(f"{character}: reviewed reference hashes differ from supplied references")


def make_reference(record: dict, ref: dict) -> dict:
    scalar = ord(record["character"])
    rid = SOURCE_IDS[ref["source"]].format(scalar=scalar)
    revision = ref["revision"]
    raw_hash = ref.get("rawResponseSha256")
    section_hash = ref.get("sectionSha256")
    details = []
    if raw_hash:
        details.append(f"raw-sha256={raw_hash}")
    if section_hash:
        details.append(f"section-sha256={section_hash}")
    if details:
        revision += "; " + "; ".join(details)
    return {
        "id": rid,
        "source": ref["source"],
        "url": ref["url"],
        "externalId": ref["externalId"],
        "locator": ref["locator"],
        "revision": revision,
        "snapshotHash": ref["snapshotHash"],
        "retrievedAt": ref["retrievedAt"],
        "supports": ref["supports"],
    }


def read_output(path: Path) -> bytes | None:
    if path.is_symlink() or path.parent.resolve(strict=True) != path.parent:
        raise SystemExit(f"refusing symlink output target or parent: {path}")
    if not path.exists():
        return None
    if not path.is_file():
        raise SystemExit(f"output target is not a regular file: {path}")
    return path.read_bytes()


def plan_output(path: Path, data: bytes, writes: dict[Path, tuple[bytes | None, bytes]]) -> None:
    current = read_output(path)
    if current == data:
        return
    if current is not None or path in writes:
        raise SystemExit(f"conflicting existing output: {path}")
    writes[path] = (current, data)


def atomic_replace(path: Path, data: bytes) -> None:
    mode = S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    with tempfile.TemporaryDirectory(prefix=f".{path.name}.", dir=path.parent) as directory:
        staged = Path(directory) / path.name
        staged.write_bytes(data)
        staged.chmod(mode)
        os.replace(staged, path)


def append_registry_references(data: bytes, references: list[dict]) -> bytes:
    anchors = list(re.finditer(rb"^references:[ \t]*\n", data, re.MULTILINE))
    if len(anchors) != 1:
        raise SystemExit("source registry references sequence is not uniquely anchored")
    start = anchors[0].end()
    next_key = re.search(rb"^[A-Za-z][A-Za-z0-9_-]*:", data[start:], re.MULTILINE)
    end = start + next_key.start() if next_key else len(data)
    block = yaml.safe_dump(references, allow_unicode=True, sort_keys=False, width=100).encode("utf-8")
    return data[:end] + b"\n" + block + data[end:]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--joyo", type=Path, required=True)
    parser.add_argument("--nonjoyo", type=Path, required=True)
    parser.add_argument("--reviewed-at", default="2026-12-04")
    args = parser.parse_args()

    root = args.root.resolve(strict=True)
    if root != args.root.absolute():
        raise SystemExit("repository root must not cross a symlink")
    inputs = {"joyo": args.joyo, "frequent-non-joyo": args.nonjoyo}
    for path in inputs.values():
        if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
            raise SystemExit(f"missing or symlink approval input: {path}")

    registry_path = root / "sources/registry.yaml"
    base_manifest_path = root / "data/learner/history-selections.json"
    addendum_path = root / "data/learner/history-selections-addendum-2026-12-04-batch.yaml"
    for path in (registry_path, base_manifest_path):
        if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
            raise SystemExit(f"missing or symlink source manifest: {path}")
    output_parents = [root / "content/teaching", root / "data/coverage", root / "data/learner"]
    for path in output_parents:
        if path.is_symlink() or not path.is_dir() or path.resolve(strict=True) != path.absolute():
            raise SystemExit(f"missing or symlink output directory: {path}")

    original_registry_bytes = registry_path.read_bytes()
    original_manifest_bytes = base_manifest_path.read_bytes()
    registry = yaml.load(original_registry_bytes, Loader=yaml.CSafeLoader)
    existing_sources = {row["id"]: row for row in registry["sources"]}
    if len(existing_sources) != len(registry["sources"]):
        raise SystemExit("source registry contains duplicate source IDs")
    for source, url in SOURCE_ROOTS.items():
        entry = existing_sources.get(source, {})
        if entry.get("url") != url or entry.get("license") != "LicenseRef-Citation-Only":
            raise SystemExit(f"source registry lacks the expected citation-only source: {source}")

    existing_references = {row["id"]: row for row in registry["references"]}
    if len(existing_references) != len(registry["references"]):
        raise SystemExit("source registry contains duplicate reference IDs")
    existing_characters = {row["character"] for row in json.loads(original_manifest_bytes)}
    for path in sorted((root / "data/learner").glob("history-selections-addendum-*.yaml")):
        if path == addendum_path:
            continue
        raw = read_output(path)
        doc = yaml.load(raw, Loader=yaml.CSafeLoader)
        existing_characters.update(row["character"] for row in doc["selections"])

    writes: dict[Path, tuple[bytes | None, bytes]] = {}
    missing_refs: dict[str, dict] = {}
    planned_refs: dict[str, dict] = {}
    planned_selections: list[dict] = []
    receipts: dict[Path, bytes] = {}
    for cohort, input_path in inputs.items():
        receipt_bytes = input_path.read_bytes()
        batch = json.loads(receipt_bytes)
        records = batch.get("records") if isinstance(batch, dict) else None
        if not isinstance(records, list) or len(records) != 40 or any(
            not isinstance(row, dict) for row in records
        ):
            raise SystemExit(f"{input_path}: expected exactly 40 approved records")
        if batch.get("withheld") != []:
            raise SystemExit(f"{input_path}: withheld records require separate handling")
        receipt_name = f"history-origin-approved-2026-12-04-{cohort}.json"
        receipts[root / "data/coverage" / receipt_name] = receipt_bytes

        for row in records:
            validate_review_record(row, cohort)
            character = row["character"]
            if character in existing_characters:
                raise SystemExit(f"{character}: duplicate history or selected by another manifest")
            existing_characters.add(character)
            scalar = ord(character)
            claim_id = f"historical-origin-u{scalar:x}"
            claim_path = root / "content/teaching" / f"{claim_id}.yaml"

            references = [make_reference(row, ref) for ref in row["references"]]
            evidence = []
            for ref, registered in zip(row["references"], references, strict=True):
                rid = registered["id"]
                if rid in planned_refs:
                    raise SystemExit(f"duplicate reference in the frozen batch: {rid}")
                planned_refs[rid] = registered
                if rid not in existing_references:
                    missing_refs[rid] = registered
                elif existing_references[rid] != registered:
                    raise SystemExit(f"conflicting registered reference: {rid}")
                evidence.append({
                    "reference": rid,
                    "claimField": "claimText",
                    "supportType": SUPPORT_TYPES[ref["source"]],
                    "selector": ref["locator"],
                })

            source_revision = "|".join(sorted(
                f"{ref['source']}:{registered['revision']}:{registered['snapshotHash']}"
                for ref, registered in zip(row["references"], references, strict=True)
            ))
            revision_payload = {
                "id": claim_id,
                "kind": "historical-origin",
                "character": character,
                "text": row["text"],
                "evidence": evidence,
                "sourceRevision": source_revision,
            }
            revision = sha256(json.dumps(
                revision_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8"))
            reference = next((ref["id"] for ref in references
                              if ref["source"] == "kanjipedia-citation-only"), references[0]["id"])
            claim = {
                "id": claim_id,
                "kind": "historical-origin",
                "subject": {"type": "character", "literal": character, "codepoint": f"U+{scalar:04X}"},
                "revision": revision,
                "localizedRevision": row["reviewedTextSha256"],
                "status": "approved",
                "claimText": row["text"],
                "targetLanguage": "ja",
                "locale": "en",
                "author": {"name": row["author"], "type": "agent", "recordedAt": args.reviewed_at},
                "license": "CC-BY-SA-4.0",
                "evidence": evidence,
                "review": {
                    "state": "approved",
                    "reviewer": row["reviewer"],
                    "reviewedAt": args.reviewed_at,
                    "claimRevision": revision,
                    "sourceRevision": source_revision,
                    "rationale": row["reviewRationale"],
                },
            }
            plan_output(claim_path, yaml_bytes(claim), writes)
            planned_selections.append({
                "character": character,
                "claim": claim_id,
                "revision": revision,
                "textRevision": row["reviewedTextSha256"],
                "reference": reference,
                "revisionReview": {"reviewer": row["reviewer"], "reviewedAt": args.reviewed_at},
            })

    # Extend the citation-only scopes by the exact headwords in this batch.
    zdic_headwords = {
        rid: ref["externalId"] for rid, ref in planned_refs.items()
        if ref["source"] == "zdic-classical-citation-only"
    }
    expected_zdic = {
        SOURCE_IDS["zdic-classical-citation-only"].format(scalar=ord(character)): headword
        for character, headword in zip("覗叱噛頷罠呟讐", "覗叱嚙頷罠呟讐", strict=True)
    }
    if zdic_headwords != expected_zdic:
        raise SystemExit("unexpected ZDIC passage set")

    zdic_source = existing_sources["zdic-classical-citation-only"]
    old_scope_text = (
        "Factual citations to the named traditional lexicographic and historical passages on 噂, 揃, and 濡 "
        "only. Excludes redistribution of wording, images, and database content."
    )
    required_scope = (
        "Factual citations to the named traditional lexicographic and historical passages on 噂, 揃, 濡, 覗, 叱, 嚙, 頷, 罠, 呟, and 讐 "
        "only. Excludes redistribution of wording, images, and database content."
    )
    old_scope = (
        "  scope: >-\n"
        "    Factual citations to the named traditional lexicographic and historical passages on 噂, 揃, and 濡\n"
        "    only. Excludes redistribution of wording, images, and database content.\n"
    ).encode("utf-8")
    new_scope = (
        "  scope: >-\n"
        "    Factual citations to the named traditional lexicographic and historical passages on 噂, 揃, 濡, 覗, 叱, 嚙, 頷, 罠, 呟, and 讐\n"
        "    only. Excludes redistribution of wording, images, and database content.\n"
    ).encode("utf-8")
    updated_registry_bytes = original_registry_bytes
    if zdic_source["scope"] == old_scope_text and original_registry_bytes.count(old_scope) == 1:
        updated_registry_bytes = updated_registry_bytes.replace(old_scope, new_scope, 1)
        zdic_source["scope"] = required_scope
    elif zdic_source["scope"] != required_scope or original_registry_bytes.count(new_scope) != 1:
        raise SystemExit("ZDIC citation-only source scope changed unexpectedly")

    cuhk_source = existing_sources["cuhk-lexis-kanji-history"]
    current_scope = cuhk_source["scope"]
    scope_prefix = "Factual citations to the "
    scope_suffix = " formation pages only; no passage wording, images, or other database content redistributed"
    if not current_scope.startswith(scope_prefix) or not current_scope.endswith(scope_suffix):
        raise SystemExit("CUHK citation-only source scope changed unexpectedly")
    current_headwords = current_scope[len(scope_prefix):-len(scope_suffix)].split(", ")
    cuhk_headwords = {
        ref["externalId"] for ref in planned_refs.values() if ref["source"] == "cuhk-lexis-kanji-history"
    }
    new_headwords = sorted(cuhk_headwords.difference(current_headwords))
    if new_headwords:
        old_line = f'  scope: "{current_scope}"\n'.encode("utf-8")
        if updated_registry_bytes.count(old_line) != 1:
            raise SystemExit("CUHK citation-only source scope is not uniquely anchored")
        cuhk_source["scope"] = scope_prefix + ", ".join(current_headwords + new_headwords) + scope_suffix
        new_line = f'  scope: "{cuhk_source["scope"]}"\n'.encode("utf-8")
        updated_registry_bytes = updated_registry_bytes.replace(old_line, new_line, 1)

    if missing_refs:
        new_refs = [missing_refs[rid] for rid in sorted(missing_refs)]
        updated_registry_bytes = append_registry_references(updated_registry_bytes, new_refs)
        registry["references"].extend(new_refs)
    if updated_registry_bytes != original_registry_bytes:
        if yaml.load(updated_registry_bytes, Loader=yaml.CSafeLoader) != registry:
            raise SystemExit("source registry edit does not match the planned scoped additions")

    addendum = {
        "version": 1,
        "reviewer": "OpenAI Codex independent editorial reviewer (/root)",
        "reviewedAt": args.reviewed_at,
        "baseManifest": "data/learner/history-selections.json",
        "baseFingerprint": sha256(original_manifest_bytes),
        "selections": planned_selections,
    }

    # The receipts and selection addendum participate in the same preflight
    # as the claims. Write the selection addendum last so partial runs resume
    # without selecting unpublished claims or unregistered references.
    new_claim_count = len(writes)
    for path, data in receipts.items():
        plan_output(path, data, writes)
    new_receipt_count = len(writes) - new_claim_count
    if updated_registry_bytes != original_registry_bytes:
        writes[registry_path] = (original_registry_bytes, updated_registry_bytes)
    plan_output(addendum_path, yaml_bytes(addendum), writes)

    for path, (previous, _) in writes.items():
        if read_output(path) != previous:
            raise SystemExit(f"output changed during preflight: {path}")
    for path, (_, data) in writes.items():
        atomic_replace(path, data)

    print(f"Imported approved historical-origin claims: {new_claim_count}")
    print(f"Added exact source references: {len(missing_refs)}")
    print(f"Preserved approved public receipts: {new_receipt_count}")
    if addendum_path in writes:
        print(f"Wrote learner selection addendum: {addendum_path.relative_to(root)}")
    else:
        print(f"Learner selection addendum unchanged: {addendum_path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
