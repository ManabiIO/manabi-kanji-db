"""Bind the independently reviewed mnemonic receipt to generated story claims."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def apply_approved_drafts(
    root: Path, claims: list[dict], manifest: dict, *, receipt_path: Path | None = None,
) -> int:
    receipt_path = receipt_path or root / "data" / "mnemonic-approval-receipt.json"
    if not receipt_path.is_file() or receipt_path.is_symlink():
        return 0
    receipt_bytes = receipt_path.read_bytes()
    receipt = json.loads(receipt_bytes)
    source_info = receipt["newSelectedMeaningSource"]
    ref_id = source_info["id"]
    registry = yaml.safe_load((root / "sources/registry.yaml").read_text(encoding="utf-8"))
    sources = {item["id"]: item for item in registry["sources"]}
    refs = {item["id"]: item for item in registry["references"]}
    ref = refs[ref_id]
    source = sources[ref["source"]]
    if (ref["source"] != source_info["sourceID"]
            or source["sha256"] != source_info["snapshotSHA256"]
            or source["revision"] != source_info["revision"]
            or ref["snapshotHash"] != source_info["snapshotSHA256"]
            or ref["revision"] != source_info["revision"]):
        raise ValueError("mnemonic review receipt does not match its selected-meaning source reference")

    by_id = {claim["id"]: claim for claim in claims}
    for path in sorted((root / "content").rglob("*.yaml")):
        existing = yaml.safe_load(path.read_text(encoding="utf-8"))
        by_id.setdefault(existing["id"], existing)
    structure_by_id = {item["id"]: item for item in
                       yaml.safe_load((root / "data/structures.yaml").read_text(encoding="utf-8"))["items"]}
    revisions_path = root / "data/reviewed-claim-revisions.yaml"
    revisions_doc = yaml.safe_load(revisions_path.read_text(encoding="utf-8"))
    revisions = revisions_doc["revisions"]
    attributions = [item for item in manifest.get("revisionAttributions", [])]
    applied = 0
    for item in receipt["reviews"]:
        if item.get("decision") != "approve":
            continue
        claim = by_id.get(item["claimID"])
        if claim is None or claim.get("kind") != "mnemonic":
            raise ValueError(f"reviewed mnemonic claim is missing: {item['claimID']}")
        literal = item["character"]
        expected_text = item["text"].encode("utf-8")
        if (claim["subject"].get("literal") != literal or claim["claimText"].encode("utf-8") != expected_text
                or _sha(expected_text) != item["textSHA256"]):
            raise ValueError(f"reviewed text or subject differs from generated story: {item['claimID']}")
        cues = item["cues"]
        bindings = claim["story"]["occurrences"]
        if len(cues) != len(bindings):
            raise ValueError(f"reviewed cue count differs from generated story: {item['claimID']}")
        for cue, binding in zip(cues, bindings, strict=True):
            structure = structure_by_id[binding["structure"]]
            occurrence = next(row for row in structure["occurrences"] if row["id"] == binding["occurrence"])
            known_strokes = {stroke for row in structure["occurrences"] for stroke in row["strokeIDs"]}
            if binding["labelClaim"] != cue["labelClaim"]:
                canonical_label = by_id.get(cue["labelClaim"])
                canonical_form = cue.get("canonicalForm")
                if (canonical_label is None or occurrence.get("attributes", {}).get("original") != canonical_form
                        or canonical_label.get("subject", {}).get("id") != f"cmp-u{ord(canonical_form):x}"):
                    raise ValueError(f"reviewed component label has no exact source crosswalk: {item['claimID']}")
                binding["labelClaim"] = cue["labelClaim"]
            if (binding["structure"] != cue["structureID"] or binding["occurrence"] != cue["group"]
                    or binding["labelClaim"] != cue["labelClaim"] or binding.get("authoredForm") != cue["authoredForm"]
                    or occurrence["id"] != cue["group"] or occurrence["form"] != cue["visibleForm"]
                    or occurrence["parent"] != cue["parentGroup"]
                    or not set(occurrence["strokeIDs"]) <= set(cue["strokes"])
                    or not set(cue["strokes"]) <= known_strokes):
                raise ValueError(f"reviewed glyph occurrence differs from generated story: {item['claimID']}")
            label = by_id.get(cue["labelClaim"])
            if label is None or label.get("claimText") != cue["label"]:
                raise ValueError(f"reviewed component label differs from generated claim: {item['claimID']}")

        target = item["target"]
        crosscheck = target["crossCheck"]
        selector = target["selector"]
        if (crosscheck["selector"] != selector or crosscheck["referenceID"] not in refs
                or refs[crosscheck["referenceID"]]["snapshotHash"] != crosscheck["snapshotSHA256"]):
            raise ValueError(f"reviewed target meaning is not bound to the pinned KANJIDIC2 selector: {item['claimID']}")
        claim["author"] = {"name": item["originalAuthor"], "type": "agent", "recordedAt": item["authoredAt"]}
        claim["localizedRevision"] = item["textSHA256"]
        claim["story"]["textRevision"] = item["textSHA256"]
        target_ref = crosscheck["referenceID"]
        if ((not item.get("previousClaimRevision") and target_ref != ref_id)
                or (target_ref != ref_id and target_ref != target["referenceID"])):
            raise ValueError(f"reviewed target reference is not covered by its receipt: {item['claimID']}")
        claim["story"]["targetReference"] = target_ref
        claim["story"]["targetSelector"] = selector
        claim["evidence"][0].update({"reference": target_ref, "selector": selector})
        claim["revision"] = _sha(json.dumps({"id": claim["id"], "text": claim["claimText"],
                                              "targetSelector": selector,
                                              "occurrences": bindings}, ensure_ascii=False,
                                             sort_keys=True).encode("utf-8"))
        snapshots = sorted(f"{refs[row['reference']]['source']}:{refs[row['reference']]['revision']}:{refs[row['reference']]['snapshotHash']}"
                           for row in claim["evidence"])
        source_revision = "|".join(snapshots)
        claim["status"] = "approved"
        rationale = item.get("rationale") or "Independently approved as an original fictional mnemonic bound to the exact selected meaning and glyph occurrences in the review receipt."
        claim["review"] = {"state": "approved", "reviewer": item["reviewer"], "reviewedAt": item["reviewedAt"],
                           "claimRevision": claim["revision"], "sourceRevision": source_revision,
                           "rationale": rationale}
        revisions[claim["id"]] = _sha(json.dumps({"claim": {key: value for key, value in claim.items()
                                                               if key not in {"status", "review"}},
                                                    "references": [refs[row["reference"]] for row in claim["evidence"]],
                                                    "bindings": [
                                                        {"structure": {key: value for key, value in structure_by_id[binding["structure"]].items()
                                                                        if key != "occurrences"},
                                                         "occurrence": next(row for row in structure_by_id[binding["structure"]]["occurrences"]
                                                                            if row["id"] == binding["occurrence"]),
                                                         "label": {"claim": {key: value for key, value in by_id[binding["labelClaim"]].items()
                                                                             if key not in {"status", "review"}},
                                                                   "references": [refs[e["reference"]] for e in by_id[binding["labelClaim"]]["evidence"]]}}
                                                        for binding in bindings]}, ensure_ascii=False,
                                                    sort_keys=True, separators=(",", ":")).encode("utf-8"))
        if item.get("previousClaimRevision"):
            attributions = [row for row in attributions if row.get("claim") != claim["id"]]
            attributions.append({"claim": claim["id"], "previousRevision": item["previousClaimRevision"],
                                 "revision": claim["revision"],
                                 "previousAuthor": item.get("previousAuthor", item["originalAuthor"]),
                                 "revisedBy": item["originalAuthor"], "reviewer": item["reviewer"],
                                 "reviewedAt": item["reviewedAt"], "rationale": item["rationale"]})
        applied += 1

    revisions_path.write_bytes(yaml.safe_dump(revisions_doc, allow_unicode=True, sort_keys=False, width=110,
                                               explicit_start=True).encode("utf-8"))
    manifest.setdefault("sourceInputs", []).append({"batch": receipt_path.name, "sha256": _sha(receipt_bytes)})
    manifest["sourceInputs"] = sorted(manifest["sourceInputs"], key=lambda row: row["batch"])
    manifest["revisionAttributions"] = sorted(attributions, key=lambda row: (row.get("claim", ""), row.get("revision", "")))
    manifest["status"] = "independently-reviewed-candidates"
    manifest["reviewDisposition"] = {
        "reviewers": sorted({claim["review"]["reviewer"] for claim in claims
                              if claim.get("review", {}).get("state") == "approved"}),
        "reviewedAt": sorted({claim["review"]["reviewedAt"] for claim in claims
                               if claim.get("review", {}).get("state") == "approved"}),
        "result": "approved" if all(claim.get("review", {}).get("state") == "approved" for claim in claims) else "partial",
        "approvedStoryCount": sum(claim["kind"] == "mnemonic" and claim.get("review", {}).get("state") == "approved"
                                   for claim in claims),
        "approvedVisualNameCount": sum(claim["kind"] == "visual-name" and claim.get("review", {}).get("state") == "approved"
                                        for claim in claims),
        "excludedUnlistedClaims": True,
        "rationale": "Review binds exact claim and localized revisions; visual labels are fictional mnemonic cues and story targets use independent Japanese sense evidence.",
    }
    return applied
