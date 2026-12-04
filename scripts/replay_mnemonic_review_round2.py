#!/usr/bin/env python3
"""Validate and apply the frozen post-release mnemonic review batch."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from kanjidb.validation import claim_review_fingerprint
from mnemonic_reviews import apply_approved_drafts
from replay_random_story_review import evidence_strokes


SELECTION = "data/coverage/mnemonic-review-selection-2026-12-04-round2.json"
RECEIPT = "data/coverage/mnemonic-review-round2-2026-12-04.json"
REVIEWED_AT = "2026-12-04"
BASE_COMMIT = "7471b59e86076a0b02ca81413455cf01c8ca235e"
BASE_DB_SHA256 = "6dbd0383dbe9fc11631b8d49bade15c4a26e84a9f4571b3c1db25d3c3aed69df"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def text_sha(text: str) -> str:
    return sha(text.encode("utf-8"))


def revision(claim: dict) -> str:
    payload = {
        "id": claim["id"],
        "text": claim["claimText"],
        "targetSelector": claim["story"]["targetSelector"],
        "occurrences": claim["story"]["occurrences"],
    }
    return sha(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def editorial_identity(name: str) -> str:
    normalized = " ".join(name.casefold().split())
    agent = re.search(r"(?<![a-z0-9_/-])(/root(?:/[a-z0-9_-]+)*)(?![a-z0-9_/-])", normalized)
    return agent[1] if agent else normalized


def read_json(path: Path) -> dict | list:
    if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
        raise ValueError(f"review input is missing or symlinked: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_yaml(path: Path):
    if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
        raise ValueError(f"project input is missing or symlinked: {path}")
    return yaml.load(path.read_bytes(), Loader=yaml.CSafeLoader)


def record_character(record: dict) -> str:
    return record.get("character", record.get("c"))


def pair_rows(record: dict) -> list[tuple[str, str]]:
    return [(row[0], row[1]) for row in record.get("occurrences", [])]


def approval_bindings(approval: dict | None) -> list[dict]:
    if not approval:
        return []
    if isinstance(approval.get("verifiedBindings"), list):
        return approval["verifiedBindings"]
    bindings = approval.get("bindings")
    if isinstance(bindings, dict) and isinstance(bindings.get("approved"), list):
        return bindings["approved"]
    drawing = approval.get("drawing")
    if isinstance(drawing, dict):
        if isinstance(drawing.get("newOccurrences"), list):
            return drawing["newOccurrences"]
        if isinstance(drawing.get("strokes"), list):
            return [drawing]
    return []


def approval_is_positive(approval: dict | None) -> bool:
    if not approval:
        return False
    return approval.get("approved") is True or approval.get("verdict") == "approve"


def approval_is_rejection(approval: dict | None) -> bool:
    if not approval:
        return False
    return (approval.get("approved") is False or approval.get("verdict") == "reject"
            or approval.get("state") in {"rejected", "held"})


def approval_is_retain(approval: dict | None) -> bool:
    return bool(approval and approval.get("verdict") == "approve-retain")


def sanitize_comparison(value):
    if isinstance(value, list):
        return [sanitize_comparison(item) for item in value]
    if not isinstance(value, dict):
        return None
    allowed = {"url", "status", "snapshotHash", "retrievedAt", "kind", "site", "source", "available"}
    cleaned = {}
    for key, item in value.items():
        if key in allowed and not isinstance(item, (dict, list)):
            cleaned[key] = item
        elif isinstance(item, (dict, list)):
            nested = sanitize_comparison(item)
            if nested:
                cleaned[key] = nested
    return cleaned or None


def build_inputs(root: Path, input_map: dict, selection: dict) -> tuple[list[dict], dict[str, str]]:
    paths = {key: Path(value) for key, value in input_map.items()}
    loaded = {key: read_json(path) for key, path in paths.items()}
    input_hashes = {key: sha(paths[key].read_bytes()) for key in sorted(paths)}
    for key in ("uniformNonJoyo", "rootNonJoyo"):
        batch = loaded[key]
        if (batch.get("baseCommit") != BASE_COMMIT or batch.get("releaseSha256") != BASE_DB_SHA256
                or batch.get("selectionRevision") != selection["selectionRevision"]):
            raise ValueError(f"{key}: review batch is not pinned to the frozen release and selection")
    selection_path = root / SELECTION
    input_hashes["selection"] = sha(selection_path.read_bytes())
    structures = {item["id"]: item for item in load_yaml(root / "data/structures.yaml")["items"]}
    labels = {}
    for label_path in sorted((root / "content/labels").glob("*.yaml")):
        label = load_yaml(label_path)
        labels[label["id"]] = label
    registry = load_yaml(root / "sources/registry.yaml")
    refs = {item["id"]: item for item in registry["references"]}

    def canonical_cues(claim: dict) -> list[dict]:
        result = []
        for binding in claim["story"]["occurrences"]:
            structure = structures[binding["structure"]]
            occurrence = next(item for item in structure["occurrences"]
                              if item["id"] == binding["occurrence"])
            strokes = evidence_strokes(structure, occurrence)
            label = labels[binding["labelClaim"]]
            result.append({
                "group": binding["occurrence"],
                "label": binding["labelClaim"],
                "labelText": label["claimText"],
                "visibleForm": occurrence["form"],
                "strokes": strokes,
                "selector": f"{occurrence['sourceID']}; strokes={','.join(strokes)}",
            })
        return result

    def preserved_evidence(claim: dict) -> list[dict]:
        output = []
        for item in claim["evidence"]:
            if item.get("claimField") == "story.targetReference" or re.fullmatch(
                r"story\.occurrences\[\d+\]", item.get("claimField", "")
            ):
                continue
            ref = refs[item["reference"]]
            output.append({**item, "url": ref["url"], "snapshotHash": ref["snapshotHash"]})
        return output

    uniform_joyo = {record_character(row): row for row in loaded["uniformJoyo"]}
    uniform_joyo_approvals = loaded["uniformJoyoApprovals"]
    uniform_nonjoyo = {row["character"]: row for row in loaded["uniformNonJoyo"]["records"]}
    nonjoyo_approvals = {row["c"]: row for row in loaded["nonJoyoApprovals"]["records"]}
    root_nonjoyo = {row["character"]: row for row in loaded["rootNonJoyo"]["records"]}
    root_joyo = {row["character"]: row for row in loaded["rootJoyo"]}
    root_joyo_approvals = loaded["rootJoyoAndRepairApprovals"]
    related = {row["character"]: row for row in loaded["related"]}
    related_approvals = loaded["relatedApprovals"]
    comparison_joyo = {row["c"]: row for row in loaded["rootJoyoComparisons"]["records"]}

    selected = {row["character"]: row for row in selection["selected"]}
    sample_chars = set(selected)
    expected_uniform_joyo = {char for char, row in selected.items()
                             if row["cohort"] == "joyo" and row["draw"] == "uniform"}
    expected_uniform_nonjoyo = {char for char, row in selected.items()
                                if row["cohort"] == "frequent-non-joyo" and row["draw"] == "uniform"}
    expected_root_joyo = {char for char, row in selected.items()
                          if row["cohort"] == "joyo" and row["draw"] == "wholeRootOnly"}
    expected_root_nonjoyo = {char for char, row in selected.items()
                             if row["cohort"] == "frequent-non-joyo" and row["draw"] == "wholeRootOnly"}
    if (set(uniform_joyo) != expected_uniform_joyo or set(uniform_nonjoyo) != expected_uniform_nonjoyo
            or set(root_joyo) - {"慰", "説"} != expected_root_joyo
            or set(root_nonjoyo) != expected_root_nonjoyo):
        raise ValueError("review batches do not match the frozen sample selection")
    if set(related) != {"乙", "士", "斤"} or set(related) & sample_chars:
        raise ValueError("the three related reviews must be separate from the frozen random sample")

    records: list[dict] = []

    related_comparisons = loaded["relatedComparisons"]
    def make_review(character: str, cohort: str, draw: str, source: str, draft: dict,
                    approval: dict | None, sample_review: dict | None = None,
                    override: str | None = None, comparison_data=None) -> dict:
        canonical_path = root / f"content/stories/en/story-en-u{ord(character):x}.yaml"
        canonical = load_yaml(canonical_path)
        expected_id = draft.get("id", draft.get("claimId", f"story-en-u{ord(character):x}"))
        base_revision = draft.get("baseRevision", draft.get("previousRevision"))
        old_hash = draft.get("oldHash", draft.get("oldTextSha256", (approval or {}).get("oldTextSha256")))
        if canonical["id"] != expected_id or canonical["subject"]["literal"] != character:
            raise ValueError(f"{character}: draft identifies the wrong canonical claim")
        if canonical["revision"] != base_revision:
            raise ValueError(f"{character}: canonical base revision differs from the review batch")
        current_hash = text_sha(canonical["claimText"])
        if current_hash != old_hash:
            raise ValueError(f"{character}: canonical old text hash differs from the review batch")

        initial_outcome = draft.get("outcome", "revise")
        text = draft.get("proposedText", draft.get("text", draft.get("newText")))
        target = draft.get("newTarget", draft.get("target"))
        if isinstance(target, dict) and "value" in target:
            target_ref = target.get("reference")
            target_selector = target.get("selector")
        else:
            target_ref = (target or {}).get("reference")
            target_selector = (target or {}).get("selector")
        if not target_ref or not target_selector:
            target_ref = canonical["story"]["targetReference"]
            target_selector = canonical["story"]["targetSelector"]

        should_revise = initial_outcome in {"replace", "revise"}
        # The two uniform drafts are superseded by the specifically reviewed
        # whole-root replacements, as frozen in the integration request.
        if override:
            replacement = root_joyo[character]
            if replacement.get("outcome") != "revise":
                raise ValueError(f"{character}: expected a superseding revision draft")
            draft = replacement
            source = "rootJoyo"
            text = draft["text"]
            target = draft["target"]
            target_ref = target["reference"]
            target_selector = target["selector"]
            approval = root_joyo_approvals.get(character)
            should_revise = True
        if not should_revise:
            target_ref = canonical["story"]["targetReference"]
            target_selector = canonical["story"]["targetSelector"]

        if should_revise:
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"{character}: changed draft has no text")
            new_hash = text_sha(text)
            declared_hash = draft.get("newHash", draft.get("newTextSha256"))
            if declared_hash != new_hash:
                raise ValueError(f"{character}: changed text hash differs from its draft")
            approval_hash = (approval or {}).get(
                "newTextSha256", (approval or {}).get("reviewedTextSha256", (approval or {}).get("hash"))
            )
            if approval_is_positive(approval) and approval_hash != new_hash:
                raise ValueError(f"{character}: independent approval covers a different text hash")
            if not approval_is_positive(approval):
                if approval_is_rejection(approval):
                    raise ValueError(f"independent approval rejected the changed story {character}")
                pending_record = {
                    "character": character, "cohort": cohort, "draw": draw,
                    "claimID": canonical["id"], "baseRevision": base_revision,
                    "oldTextSHA256": current_hash, "decision": "pending-approval",
                    "reason": draft.get("rationale", draft.get("reason", "Revision awaits independent approval.")),
                    "draftSource": source, "draftTextSHA256": new_hash,
                    "approvalState": approval.get("state", approval.get("verdict", "pending")) if approval else "pending",
                    "comparisons": sanitize_comparison(comparison_data),
                }
                return {"canonical": canonical, "candidate": None,
                        "review": {"decision": "pending"}, "receipt": pending_record,
                        "sample": sample_review, "approval": approval}
            approval_base = approval.get("baseRevision")
            if approval_base and approval_base != base_revision:
                raise ValueError(f"{character}: independent approval covers a different base revision")
            approval_old = approval.get("oldTextSha256", approval.get("oldTextHash"))
            if approval_old and approval_old != current_hash:
                raise ValueError(f"{character}: independent approval covers a different old text")
            author = approval.get("author", draft.get("author", canonical["author"]["name"]))
            reviewer = approval.get("reviewer")
            if not reviewer or editorial_identity(author) == editorial_identity(reviewer):
                raise ValueError(f"{character}: missing independent reviewer or author/reviewer conflict")
            approval_target = approval.get("target") or {}
            approved_ref = approval_target.get("reference", approval_target.get("referenceID"))
            approved_selector = approval_target.get("selector")
            if approved_ref and approved_ref != target_ref:
                raise ValueError(f"{character}: independent approval targets a different source")
            if approved_selector and approved_selector != target_selector:
                raise ValueError(f"{character}: independent approval targets a different Japanese meaning")
            cues_source = draft.get("exactBindings") or draft.get("newOccurrences") or draft.get("occurrences")
            if cues_source and cues_source and isinstance(cues_source[0], list):
                pair_list = [(item[0], item[1]) for item in cues_source]
            else:
                pair_list = [(item.get("group"), item.get("label", item.get("labelClaim")))
                             for item in (cues_source or [])]
            verified = approval_bindings(approval)
            if not verified:
                raise ValueError(f"{character}: independent approval lacks exact drawing bindings")
            verified_by_group = {item.get("group"): item for item in verified}
            if set(verified_by_group) != {group for group, _ in pair_list}:
                raise ValueError(f"{character}: independent binding set differs from approved draft")

            structure_id = canonical["story"]["occurrences"][0]["structure"]
            structure = structures[structure_id]
            occurrence_by_id = {item["id"]: item for item in structure["occurrences"]}
            existing_bindings = {item["occurrence"]: item for item in canonical["story"]["occurrences"]}
            cues = []
            bindings = []
            approved_rows = []
            for group, label_id in pair_list:
                occurrence = occurrence_by_id.get(group)
                detail = verified_by_group[group]
                label = labels.get(label_id)
                if occurrence is None or label is None:
                    raise ValueError(f"{character}: approved binding or label is missing")
                actual_strokes = set(evidence_strokes(structure, occurrence))
                approved_strokes = set(detail.get("strokes", []))
                if (detail.get("label", detail.get("labelClaim", label_id)) != label_id
                        or actual_strokes != approved_strokes):
                    raise ValueError(f"{character}: independent stroke/label verification differs from KanjiVG")
                visible_form = occurrence["form"]
                detail_form = detail.get("visibleForm", detail.get("form"))
                if detail_form and detail_form != visible_form:
                    raise ValueError(f"{character}: independent visible form differs from KanjiVG")
                label_text = label["claimText"]
                declared_label = detail.get("labelText", detail.get("description"))
                if declared_label and declared_label != label_text:
                    raise ValueError(f"{character}: cue label text differs from the canonical approved label")
                prior_binding = existing_bindings.get(group)
                authored_form = (prior_binding or {}).get("authoredForm", visible_form)
                bindings.append({
                    "structure": structure_id,
                    "occurrence": group,
                    "labelClaim": label_id,
                    "authoredForm": authored_form,
                    "crosswalk": (prior_binding or {}).get("crosswalk"),
                })
                cues.append({
                    "structureID": structure_id,
                    "group": group,
                    "labelClaim": label_id,
                    "authoredForm": authored_form,
                    "visibleForm": visible_form,
                    "parentGroup": occurrence["parent"],
                    "strokes": sorted(actual_strokes),
                    "label": label_text,
                    "canonicalForm": occurrence.get("attributes", {}).get("original"),
                })
                approved_rows.append({"group": group, "label": label_id,
                                      "labelText": label_text, "visibleForm": visible_form,
                                      "strokes": sorted(actual_strokes),
                                      "selector": f"{occurrence['sourceID']}; strokes={','.join(evidence_strokes(structure, occurrence))}"})

            target_reference = refs.get(target_ref)
            if target_reference is None:
                raise ValueError(f"{character}: approved target reference is not in the source registry")
            if approval_target.get("snapshotHash") and approval_target["snapshotHash"] != target_reference["snapshotHash"]:
                raise ValueError(f"{character}: approved target snapshot differs from the registry")
            if approval_target.get("sourceHash") and approval_target["sourceHash"] != target_reference["snapshotHash"]:
                raise ValueError(f"{character}: approved target source hash differs from the registry")

            target_entry = next((item.copy() for item in canonical["evidence"]
                                 if item.get("claimField") == "story.targetReference"), None)
            if target_entry is None:
                target_entry = {"reference": target_ref, "claimField": "story.targetReference",
                                "supportType": "exact-source-meaning-selector", "selector": target_selector}
            else:
                target_entry["reference"] = target_ref
                target_entry["selector"] = target_selector
            preserved = [item for item in canonical["evidence"]
                         if item.get("claimField") != "story.targetReference"
                         and not re.fullmatch(r"story\.occurrences\[\d+\]", item.get("claimField", ""))]
            occurrence_evidence = []
            for index, binding in enumerate(bindings):
                occurrence = occurrence_by_id[binding["occurrence"]]
                strokes = evidence_strokes(structure, occurrence)
                occurrence_evidence.append({
                    "reference": structure["reference"],
                    "claimField": f"story.occurrences[{index}]",
                    "supportType": "exact-component-occurrence",
                    "selector": f"{occurrence['sourceID']}; strokes={','.join(strokes)}",
                })
            candidate = json.loads(json.dumps(canonical, ensure_ascii=False))
            candidate["claimText"] = text
            candidate["story"]["occurrences"] = bindings
            candidate["story"]["targetReference"] = target_ref
            candidate["story"]["targetSelector"] = target_selector
            candidate["evidence"] = [target_entry, *preserved, *occurrence_evidence]
            if character == "斤":
                before_context = [row for row in canonical["evidence"]
                                  if row.get("supportType") == "japanese-lexical-context"]
                after_context = [row for row in candidate["evidence"]
                                 if row.get("supportType") == "japanese-lexical-context"]
                if before_context != after_context or not before_context:
                    raise ValueError("斤: Japanese lexical-context evidence must remain byte-for-byte unchanged")
            candidate["localizedRevision"] = new_hash
            candidate["story"]["textRevision"] = new_hash
            candidate["revision"] = revision(candidate)
            rationale = approval.get("rationale") or approval.get("reason") or draft.get("rationale") or draft.get("reason") or "Independent approval of the frozen mnemonic revision."
            normalized_review = {
                "decision": "approve",
                "character": character,
                "claimID": canonical["id"],
                "text": text,
                "textSHA256": new_hash,
                "cues": cues,
                "target": {"selector": target_selector,
                           "crossCheck": {"selector": target_selector,
                                          "referenceID": target_ref,
                                          "snapshotSHA256": target_reference["snapshotHash"]}},
                "originalAuthor": author,
                "authoredAt": REVIEWED_AT,
                "reviewer": reviewer,
                "reviewedAt": REVIEWED_AT,
                "rationale": rationale,
                "previousClaimRevision": base_revision,
                "previousAuthor": canonical["author"]["name"],
                "claimRevision": candidate["revision"],
            }
            decision = "revise"
            receipt_record = {
                "character": character,
                "cohort": cohort,
                "draw": draw,
                "claimID": canonical["id"],
                "baseRevision": base_revision,
                "oldTextSHA256": current_hash,
                "oldText": canonical["claimText"],
                "decision": decision,
                "reason": draft.get("rationale", draft.get("reason", rationale)),
                "author": author,
                "reviewer": reviewer,
                "reviewedAt": REVIEWED_AT,
                "text": text,
                "textSHA256": new_hash,
                "claimRevision": candidate["revision"],
                "target": {"reference": target_ref, "selector": target_selector,
                           "url": target_reference["url"], "snapshotHash": target_reference["snapshotHash"]},
                "previousTarget": {"reference": canonical["story"]["targetReference"],
                                   "selector": canonical["story"]["targetSelector"],
                                   "url": refs[canonical["story"]["targetReference"]]["url"]},
                "previousCues": canonical_cues(canonical),
                "preservedEvidence": preserved_evidence(canonical),
                "cues": approved_rows,
                "draftSource": source,
                "approvalState": "approved",
                "comparisons": sanitize_comparison(comparison_data),
            }
            return {"canonical": canonical, "candidate": candidate, "review": normalized_review,
                    "receipt": receipt_record, "sample": sample_review, "approval": approval}

        # A retain disposition is recorded against the exact unchanged claim.
        reviewer = ((approval or {}).get("reviewer") or draft.get("reviewer")
                    or (sample_review or {}).get("reviewer"))
        if approval_is_retain(approval):
            if (approval.get("baseRevision") != base_revision
                    or approval.get("oldTextSha256") != current_hash):
                raise ValueError(f"{character}: retain approval covers a different base story")
        reference = refs.get(target_ref)
        structure_id = canonical["story"]["occurrences"][0]["structure"]
        structure = structures[structure_id]
        occurrence_by_id = {item["id"]: item for item in structure["occurrences"]}
        labels_by_id = labels
        retain_cues = []
        for binding in canonical["story"]["occurrences"]:
            occurrence = occurrence_by_id[binding["occurrence"]]
            strokes = evidence_strokes(structure, occurrence)
            label = labels_by_id[binding["labelClaim"]]
            retain_cues.append({
                "structureID": structure_id,
                "group": occurrence["id"],
                "labelClaim": binding["labelClaim"],
                "label": label["claimText"],
                "visibleForm": occurrence["form"],
                "authoredForm": binding["authoredForm"],
                "parentGroup": occurrence["parent"],
                "strokes": strokes,
                "selector": f"{occurrence['sourceID']}; strokes={','.join(strokes)}",
            })
        receipt_record = {
            "character": character,
            "cohort": cohort,
            "draw": draw,
            "claimID": canonical["id"],
            "baseRevision": base_revision,
            "oldTextSHA256": current_hash,
            "oldText": canonical["claimText"],
            "decision": "retain",
            "reason": draft.get("reason", draft.get("rationale", "Reviewed; retained.")),
            "reviewer": reviewer,
            "target": {"reference": target_ref, "selector": target_selector,
                       "url": reference["url"] if reference else None,
                       "snapshotHash": reference["snapshotHash"] if reference else None},
            "previousTarget": {"reference": canonical["story"]["targetReference"],
                               "selector": canonical["story"]["targetSelector"],
                               "url": refs[canonical["story"]["targetReference"]]["url"]},
            "previousCues": canonical_cues(canonical),
            "preservedEvidence": preserved_evidence(canonical),
            "cues": retain_cues,
            "draftSource": source,
            "approvalState": "approved-retain" if approval_is_retain(approval) else "no-change",
            "comparisons": sanitize_comparison(comparison_data),
        }
        return {"canonical": canonical, "candidate": None, "review": {"decision": "retain"},
                "receipt": receipt_record, "sample": sample_review, "approval": approval}

    for character in sorted(expected_uniform_joyo):
        row = uniform_joyo[character]
        override = character if character in {"慰", "説"} else None
        approval = (root_joyo_approvals.get(character) if override
                    else uniform_joyo_approvals.get(character))
        review_meta = dict(selected[character], reviewer="OpenAI Codex independent mnemonic reviewer (/root/random_sample)")
        records.append(make_review(character, "joyo", "uniform", "uniformJoyo", row, approval,
                                   review_meta, override,
                                   comparison_joyo.get(character) if override else row.get("references")))
    for character in sorted(expected_uniform_nonjoyo):
        row = uniform_nonjoyo[character]
        review_meta = dict(selected[character], reviewer=loaded["uniformNonJoyo"].get("reviewer"))
        records.append(make_review(character, "frequent-non-joyo", "uniform", "uniformNonJoyo", row,
                                   nonjoyo_approvals.get(character), review_meta,
                                   comparison_data=row.get("checks")))
    for character in sorted(expected_root_joyo):
        row = root_joyo[character]
        records.append(make_review(character, "joyo", "wholeRootOnly", "rootJoyo", row,
                                   root_joyo_approvals.get(character), selected[character],
                                   comparison_data=comparison_joyo.get(character)))
    for character in sorted(expected_root_nonjoyo):
        row = root_nonjoyo[character]
        review_meta = dict(selected[character], reviewer=loaded["rootNonJoyo"].get("reviewer"))
        records.append(make_review(character, "frequent-non-joyo", "wholeRootOnly", "rootNonJoyo", row,
                                   nonjoyo_approvals.get(character), review_meta,
                                   comparison_data=row.get("checks")))

    for character in sorted(related):
        row = related[character]
        approval = related_approvals.get(character)
        records.append(make_review(character, "related-family", "targeted", "related", row,
                                   approval, None, comparison_data=related_comparisons.get(character)))

    return records, input_hashes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--release-sqlite", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="write the approved review batch")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if args.root.is_symlink() or root.is_symlink():
        raise SystemExit("repository root must not be a symlink")
    input_map = read_json(args.inputs)
    if not isinstance(input_map, dict):
        raise SystemExit("integration input map must be an object")
    release_sqlite = args.release_sqlite
    if release_sqlite.is_symlink() or not release_sqlite.is_file() or release_sqlite.resolve(strict=True) != release_sqlite.absolute():
        raise SystemExit("verified base learner SQLite is missing or symlinked")
    if sha(release_sqlite.read_bytes()) != BASE_DB_SHA256:
        raise SystemExit("base learner SQLite does not match the frozen release checksum")
    selection = read_json(root / SELECTION)
    if (selection.get("baseCommit") != BASE_COMMIT or selection.get("learnerDatabaseSha256") != BASE_DB_SHA256
            or selection.get("selectionRevision") != 2):
        raise SystemExit("frozen selection does not identify the verified main release")
    records, input_hashes = build_inputs(root, input_map, selection)
    revisions = [row for row in records if row["receipt"]["decision"] == "revise"]
    pending = [row["receipt"]["character"] for row in records
               if row["receipt"]["decision"] == "pending-approval"]
    if len(records) != 51 or len({row["receipt"]["character"] for row in records}) != 51:
        raise SystemExit(f"expected 48 sampled stories plus 3 targeted reviews, got {len(records)}")
    if any(row["receipt"]["decision"] == "revise" and row["candidate"] is None for row in records):
        raise SystemExit("one or more changed drafts lack an independent approval")
    print(f"Validated frozen review dispositions: {len(records)} total, {len(revisions)} approved story changes")
    if pending:
        print("Pending independent approvals: " + ", ".join(pending))
        if args.apply:
            raise SystemExit("cannot apply while independent approvals remain pending")
        return 0
    if not args.apply:
        print("Dry run only; no files changed.")
        return 0

    receipt_path = root / RECEIPT
    if receipt_path.is_symlink():
        raise SystemExit(f"refusing symlink review receipt: {receipt_path}")
    if any(row["receipt"]["decision"] == "revise" and not row["review"].get("decision") == "approve"
           for row in records):
        raise SystemExit("a changed story lacks an approved normalized review")

    registry = load_yaml(root / "sources/registry.yaml")
    refs = {item["id"]: item for item in registry["references"]}
    sources = {item["id"]: item for item in registry["sources"]}
    source_info = None
    for row in revisions:
        item = row["review"]
        ref = refs[item["target"]["crossCheck"]["referenceID"]]
        info = {"id": ref["id"], "sourceID": ref["source"],
                "snapshotSHA256": ref["snapshotHash"], "revision": ref["revision"]}
        if source_info and source_info != info:
            raise SystemExit("approved revisions select different Japanese meaning source revisions")
        source_info = info
    if source_info is None:
        raise SystemExit("no approved changes to apply")
    source = sources[source_info["sourceID"]]
    if source["sha256"] != source_info["snapshotSHA256"] or source["revision"] != source_info["revision"]:
        raise SystemExit("selected Japanese meaning source does not match its registry record")

    receipt = {
        "version": 1,
        "reviewedAt": REVIEWED_AT,
        "baseCommit": BASE_COMMIT,
        "release": {
            "tag": selection["releaseTag"],
            "learnerDatabaseSha256": BASE_DB_SHA256,
            "selection": SELECTION,
            "selectionSha256": sha((root / SELECTION).read_bytes()),
            "selectionRevision": selection["selectionRevision"],
            "seed": selection["seed"],
            "algorithm": selection["algorithm"],
            "populationSizes": selection["populationSizes"],
            "previousSampleOverlap": selection["previousSample"]["overlap"],
        },
        "newSelectedMeaningSource": source_info,
        "reviewInputs": input_hashes,
        "reviews": [row["review"] for row in records],
        "decisions": [row["receipt"] for row in records],
        "summary": {
            "sampled": sum(row["receipt"]["draw"] != "targeted" for row in records),
            "targeted": sum(row["receipt"]["draw"] == "targeted" for row in records),
            "changed": len(revisions),
            "retained": len(records) - len(revisions),
            "byCohort": {
                cohort: sum(row["receipt"]["cohort"] == cohort for row in records)
                for cohort in ("joyo", "frequent-non-joyo", "related-family")
            },
        },
    }
    receipt_bytes = (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    changed_docs = {row["candidate"]["id"]: row["candidate"] for row in revisions}
    review_items = [row["review"] for row in revisions]

    manifest_path = root / "data/story-seed-manifest.yaml"
    manifest = load_yaml(manifest_path)
    old_disposition = json.loads(json.dumps(manifest.get("reviewDisposition")))
    manifest_claims = {item["id"]: item for item in manifest.get("claims", [])}
    helper_claims = []
    for claim_id in sorted(set(manifest_claims) | set(changed_docs)):
        candidate = changed_docs.get(claim_id)
        if candidate is None:
            paths = list((root / "content").rglob(f"{claim_id}.yaml"))
            if len(paths) != 1:
                raise SystemExit(f"manifest claim is missing or ambiguous: {claim_id}")
            candidate = load_yaml(paths[0])
        helper_claims.append(candidate)

    # Keep exactly the project's existing recipe for claim revisions and
    # reviewed fingerprints.
    old_ledger = (root / "data/reviewed-claim-revisions.yaml").read_bytes()
    old_manifest_bytes = manifest_path.read_bytes()
    old_document_bytes = {root / f"content/stories/en/{claim_id}.yaml":
                          (root / f"content/stories/en/{claim_id}.yaml").read_bytes()
                          for claim_id in changed_docs}
    if receipt_path.exists() and receipt_path.read_bytes() != receipt_bytes:
        raise SystemExit(f"refusing to overwrite a different review receipt: {receipt_path}")
    if not receipt_path.exists():
        receipt_path.write_bytes(receipt_bytes)
    try:
        applied = apply_approved_drafts(root, helper_claims, manifest, receipt_path=receipt_path)
        if applied != len(revisions):
            raise RuntimeError(f"project receipt applier changed {applied} of {len(revisions)} approved stories")
        manifest["reviewDisposition"] = old_disposition
        for claim_id, claim in changed_docs.items():
            if claim_id in manifest_claims:
                manifest_claims[claim_id].update({"revision": claim["revision"],
                                                  "localizedRevision": claim["localizedRevision"],
                                                  "review": claim["review"]})
        for claim in helper_claims:
            if claim["id"] in changed_docs:
                changed_docs[claim["id"]] = claim

        all_claims = {}
        claim_paths = {}
        for path in sorted((root / "content").rglob("*.yaml")):
            claim = load_yaml(path)
            if claim["id"] in changed_docs:
                claim = changed_docs[claim["id"]]
                claim_paths[claim["id"]] = path
            all_claims[claim["id"]] = claim
        structures = {item["id"]: item for item in load_yaml(root / "data/structures.yaml")["items"]}
        fingerprints = load_yaml(root / "data/reviewed-claim-revisions.yaml")["revisions"]
        for claim_id, claim in changed_docs.items():
            fingerprint = claim_review_fingerprint(claim, all_claims, refs, structures)
            if fingerprints.get(claim_id) != fingerprint:
                raise RuntimeError(f"project fingerprint does not match applied review: {claim_id}")
        for claim_id, claim in changed_docs.items():
            claim_path = claim_paths[claim_id]
            claim_path.write_bytes(yaml.safe_dump(claim, allow_unicode=True, sort_keys=False,
                                                  width=100, explicit_start=True).encode("utf-8"))
        receipt_path.write_bytes(receipt_bytes)
        manifest_path.write_bytes(yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False,
                                                width=110, explicit_start=True).encode("utf-8"))
    except Exception:
        (root / "data/reviewed-claim-revisions.yaml").write_bytes(old_ledger)
        manifest_path.write_bytes(old_manifest_bytes)
        for path, content in old_document_bytes.items():
            path.write_bytes(content)
        raise

    print(f"Applied approved story changes: {len(changed_docs)}")
    print(f"Wrote consolidated review receipt: {RECEIPT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
