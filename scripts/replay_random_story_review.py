#!/usr/bin/env python3
"""Validate and replay frozen mnemonic-review corrections and bindings."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
from pathlib import Path

import yaml

from import_history_approvals import atomic_replace, read_output


BASE_COMMIT = "159ddbf0ebcfd9618f2aea95b6cec56321719b43"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def editorial_identity(name: str) -> str:
    normalized = " ".join(name.casefold().split())
    agent = re.search(r"(?<![a-z0-9_/-])(/root(?:/[a-z0-9_-]+)*)(?![a-z0-9_/-])", normalized)
    return agent[1] if agent else normalized


def yaml_bytes(value: object) -> bytes:
    return yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=100, explicit_start=True).encode()


def load_yaml(path: Path):
    return yaml.load(path.read_bytes(), Loader=yaml.CSafeLoader)


def evidence_strokes(structure: dict, chosen: dict) -> list[str]:
    descendants = {chosen["id"]}
    changed = True
    while changed:
        changed = False
        for item in structure["occurrences"]:
            if item["parent"] in descendants and item["id"] not in descendants:
                descendants.add(item["id"])
                changed = True
    strokes = {stroke for item in structure["occurrences"] if item["id"] in descendants
               for stroke in item["strokeIDs"]}
    return sorted(strokes, key=lambda value: int(value[1:]) if value[1:].isdigit() else value)


def story_revision(claim: dict) -> str:
    return sha256(json.dumps({
        "id": claim["id"],
        "text": claim["claimText"],
        "targetSelector": claim["story"]["targetSelector"],
        "occurrences": claim["story"]["occurrences"],
    }, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def reference_revision(evidence: list[dict], references: dict[str, dict]) -> str:
    return "|".join(sorted(
        f"{references[item['reference']]['source']}:{references[item['reference']]['revision']}:{references[item['reference']]['snapshotHash']}"
        for item in evidence
    ))


def make_target_reference(character: str, target: dict) -> dict:
    path = target["url"].rsplit("/", 1)[-1]
    if not re.fullmatch(r"[0-9]+", path):
        raise ValueError(f"{character}: unsupported target citation URL")
    kind = "kotoba" if "/kotoba/" in target["url"] else "kanji"
    reference_id = f"kanjipedia-priority-{path}-u{ord(character):x}"
    return {
        "id": reference_id,
        "source": target["source"],
        "url": target["url"],
        "externalId": f"{kind}/{path}",
        "locator": target["locator"],
        "revision": f"retrieved-{target['retrievedAt'][:10]}",
        "snapshotHash": target["snapshotHash"],
        "retrievedAt": target["retrievedAt"],
        "supports": [f"The independently worded Japanese target sense selected for {character} is {target['gloss']} ."],
    }


def make_reviewed_label(label: dict, structures: dict, references: dict, reviewed_at: str) -> dict:
    label_id = label["id"]
    if not re.fullmatch(r"visual-u[0-9a-f]{4,6}-[a-z0-9-]+", label_id):
        raise ValueError("invalid reviewed visual label ID")
    if "review" in label:
        decision = label["review"]
        reviewer = decision["reviewer"]
        rationale = decision["rationale"]
        text_hash = decision["textSha256"]
        if not decision.get("approved"):
            raise ValueError(f"{label_id}: label approval missing")
        form_structures = [structures[label["form"]]]
        authored_evidence = [{
            "structure": form_structures[0],
            "selector": decision["locator"],
            "supportType": "editorial-visual-name",
        }]
    else:
        reviewer = label["reviewer"]
        rationale = label["reviewRationale"]
        text_hash = label["textSha256"]
        form_structures = []
        authored_evidence = []
        for item in label["evidence"]:
            structure = structures[item["character"]]
            registered = references.get(structure["reference"])
            if (registered is None or registered["url"] != item["url"]
                    or registered["snapshotHash"] != item["snapshotHash"]):
                raise ValueError(f"{label_id}: exact KanjiVG source reference mismatch")
            form_structures.append(structure)
            authored_evidence.append({
                "structure": structure,
                "selector": item["locator"],
                "supportType": "editorial-visual-name",
            })
    if editorial_identity(label["author"]) == editorial_identity(reviewer):
        raise ValueError(f"{label_id}: independent label review required")
    if sha256(label["text"].encode("utf-8")) != text_hash:
        raise ValueError(f"{label_id}: reviewed label text hash mismatch")

    evidence = []
    selector_parts = []
    for item in authored_evidence:
        structure = item["structure"]
        reference_id = structure["reference"]
        if reference_id not in references:
            raise ValueError(f"{label_id}: missing structure reference {reference_id}")
        selector_parts.append(item["selector"])
        evidence.extend([
            {"reference": reference_id, "claimField": "claimText",
             "supportType": item["supportType"], "selector": item["selector"]},
            {"reference": reference_id, "claimField": "subject",
             "supportType": "visible-japanese-form", "selector": item["selector"]},
        ])
    revision_payload = {"id": label_id, "text": label["text"], "selectors": selector_parts}
    revision = sha256(json.dumps(revision_payload, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    subject_component = label.get("component") or f"cmp-u{ord(label['form']):x}"
    return {
        "id": label_id,
        "kind": "visual-name",
        "subject": {"type": "component", "id": subject_component},
        "revision": revision,
        "localizedRevision": text_hash,
        "status": "approved",
        "claimText": label["text"],
        "targetLanguage": "ja",
        "locale": "en",
        "author": {"name": label["author"], "type": "agent", "recordedAt": reviewed_at},
        "license": "CC-BY-SA-4.0",
        "evidence": evidence,
        "review": {
            "state": "approved",
            "reviewer": reviewer,
            "reviewedAt": reviewed_at,
            "claimRevision": revision,
            "sourceRevision": reference_revision(evidence, references),
            "rationale": rationale,
        },
    }


def cohort_inventory(database: Path) -> dict[str, set[str]]:
    result = {"joyo": set(), "frequent-non-joyo": set()}
    with sqlite3.connect(f"file:{database}?mode=ro&immutable=1", uri=True) as con:
        for scalar, cohort in con.execute("SELECT scalar, cohort FROM learner_priority_character"):
            result[cohort].add(chr(scalar))
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--base-sqlite", type=Path, required=True,
                        help="published SQLite for the receipt's exact base commit")
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--correction-batch", type=Path, action="append", required=True,
                        help="approved JSON batch; repeat for each independently reviewed tranche")
    parser.add_argument("--reviewed-at", default="2026-12-04")
    args = parser.parse_args()

    root = args.root.resolve(strict=True)
    if args.root.is_symlink() or root.is_symlink():
        raise SystemExit("repository root must not be a symlink")
    inputs = (args.base_sqlite, args.receipt, *args.correction_batch)
    for path in inputs:
        if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
            raise SystemExit(f"missing or symlink review input: {path}")

    stories_root = root / "content/stories/en"
    labels_root = root / "content/labels"
    coverage_root = root / "data/coverage"
    structures_path = root / "data/structures.yaml"
    registry_path = root / "sources/registry.yaml"
    for path in (stories_root, labels_root, coverage_root):
        if path.is_symlink() or not path.is_dir() or path.resolve(strict=True) != path.absolute():
            raise SystemExit(f"missing or symlink project directory: {path}")
    for path in (structures_path, registry_path):
        if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
            raise SystemExit(f"missing or symlink project file: {path}")

    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    if receipt.get("version") != 1 or receipt.get("baseCommit") != BASE_COMMIT:
        raise SystemExit("receipt is not pinned to the selected main commit")
    sqlite_hash = sha256(args.base_sqlite.read_bytes())
    if sqlite_hash != receipt.get("baseLearnerDatabaseSha256"):
        raise SystemExit("base SQLite does not match the receipt's published database hash")
    sample = receipt.get("sample")
    if not isinstance(sample, list) or len(sample) != 64:
        raise SystemExit("public receipt must contain all 64 sample records")
    if len({row.get("character") for row in sample}) != 64:
        raise SystemExit("public receipt contains duplicate or missing sample records")
    counts = {cohort: sum(row.get("cohort") == cohort for row in sample)
              for cohort in ("joyo", "frequent-non-joyo")}
    if counts != {"joyo": 32, "frequent-non-joyo": 32}:
        raise SystemExit(f"incorrect sample cohort counts: {counts}")
    inventory = cohort_inventory(args.base_sqlite)
    if {key: len(value) for key, value in inventory.items()} != receipt["selection"]["cohorts"]:
        raise SystemExit("receipt cohort totals differ from its base learner database")
    seed = receipt["selection"]["seed"]
    ranked: dict[str, list[tuple[str, str]]] = {}
    for cohort, characters in inventory.items():
        ranked[cohort] = sorted(
            (hashlib.sha256(f"{seed}|{cohort}|{ord(c):x}".encode("utf-8")).hexdigest(), c)
            for c in characters
        )[:32]
    expected = {c for rows in ranked.values() for _, c in rows}
    actual = {row["character"] for row in sample}
    if actual != expected:
        raise SystemExit("receipt is not the ranked SHA-256 selection from the base SQLite")
    for row in sample:
        expected_order = hashlib.sha256(
            f"{seed}|{row['cohort']}|{ord(row['character']):x}".encode("utf-8")
        ).hexdigest()
        if row["character"] not in inventory[row["cohort"]] or row.get("drawOrder") != expected_order:
            raise SystemExit(f"{row['character']}: sample rank digest mismatch")

    correction_rows = []
    approved_labels = []
    for batch_path in args.correction_batch:
        batch = json.loads(batch_path.read_text(encoding="utf-8"))
        records = batch.get("records")
        if not isinstance(records, list):
            raise SystemExit(f"{batch_path}: missing approved story records")
        correction_rows.extend(records)
        approved_labels.extend(batch.get("labels", []))
    if len(correction_rows) != 43 or len({row.get("character") for row in correction_rows}) != 43:
        raise SystemExit("expected exactly 43 unique approved story revisions")
    revised_sample = {row["character"] for row in sample if row["outcome"] == "revise"}
    approved_sample = {row["character"] for row in correction_rows if row["character"] in {x["character"] for x in sample}}
    if approved_sample != revised_sample or len(revised_sample) != 26:
        raise SystemExit("the 26 sampled revise outcomes do not match approved story fixes")

    structures_doc = load_yaml(structures_path)
    structures = {item["literal"]: item for item in structures_doc["items"]}
    registry = load_yaml(registry_path)
    references = {item["id"]: item for item in registry["references"]}

    # A resumed replay can contain either reviewed endpoint for each story.
    # Regenerate from the immutable source and compare both endpoints before writing.
    approved = {row["character"]: row for row in correction_rows}
    base_stories = {}
    population = set.union(*inventory.values())
    for character in sorted(actual | set(approved)):
        if character not in population:
            raise SystemExit(f"{character}: outside the frozen population")
        relative = Path(f"content/stories/en/story-en-u{ord(character):x}.yaml")
        base_stories[root / relative] = subprocess.check_output(
            ["git", "show", f"{BASE_COMMIT}:{relative.as_posix()}"], cwd=root
        )
    sample_by_character = {row["character"]: row for row in sample}
    label_docs = {}
    for path in labels_root.glob("*.yaml"):
        doc = load_yaml(path)
        label_docs[doc["id"]] = doc

    new_references: dict[str, dict] = {}
    for row in correction_rows:
        target = row.get("target")
        if isinstance(target, dict) and target.get("source") and target.get("url") and target.get("snapshotHash"):
            candidate = make_target_reference(row["character"], target)
            existing_by_hash = next((ref for ref in references.values()
                                     if ref["url"] == candidate["url"]
                                     and ref["snapshotHash"] == candidate["snapshotHash"]), None)
            if existing_by_hash:
                candidate["id"] = existing_by_hash["id"]
            elif candidate["id"] in references:
                if references[candidate["id"]] != candidate:
                    raise SystemExit(f"target reference ID collision: {candidate['id']}")
            elif candidate["id"] in new_references and new_references[candidate["id"]] != candidate:
                raise SystemExit(f"conflicting target reference: {candidate['id']}")
            else:
                new_references[candidate["id"]] = candidate
            references[candidate["id"]] = candidate

    planned_label_docs: dict[Path, dict] = {}
    for label in approved_labels:
        doc = make_reviewed_label(label, structures, references, args.reviewed_at)
        label_path = labels_root / f"{doc['id']}.yaml"
        if label_path.is_symlink():
            raise SystemExit(f"refusing symlink reviewed label: {label_path}")
        if label_path.exists():
            existing = load_yaml(label_path)
            if existing != doc:
                raise SystemExit(f"refusing to overwrite a different visual label: {label_path}")
        planned_label_docs[label_path] = doc
        label_docs[doc["id"]] = doc

    planned_story_docs = {}
    for row in sample:
        character = row["character"]
        path = stories_root / f"story-en-u{ord(character):x}.yaml"
        if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
            raise SystemExit(f"missing or symlink sampled story: {path}")
        if character not in approved and path.read_bytes() != base_stories[path]:
            raise SystemExit(f"{character}: retained story differs from its sampled revision")
        claim = yaml.load(base_stories[path], Loader=yaml.CSafeLoader)
        structure = structures[character]
        structure_ref = references.get(structure["reference"])
        if (claim["revision"] != row["reviewedClaimRevision"]
                or claim["localizedRevision"] != row["reviewedTextHash"]
                or claim["story"]["targetReference"] != row["targetReference"]
                or claim["story"]["targetSelector"] != row["targetSelector"]
                or structure_ref is None or structure_ref["url"] != row["kanjiVG"]["url"]
                or structure_ref["snapshotHash"] != row["kanjiVG"]["sha256"]):
            raise SystemExit(f"{character}: base story, target, or drawing differs from frozen receipt")
        if len(claim["story"]["occurrences"]) != len(row["kanjiVG"]["occurrences"]):
            raise SystemExit(f"{character}: receipt occurrence count mismatch")
        for binding, projected in zip(claim["story"]["occurrences"], row["kanjiVG"]["occurrences"], strict=True):
            occurrence = next(item for item in structure["occurrences"] if item["id"] == binding["occurrence"])
            selector = f"{occurrence['sourceID']}; strokes={','.join(evidence_strokes(structure, occurrence))}"
            label = label_docs.get(binding["labelClaim"])
            if (binding["occurrence"] != projected["group"] or binding["labelClaim"] != projected["label"]
                    or selector != projected["selector"] or label is None or label["status"] != "approved"):
                raise SystemExit(f"{character}: receipt does not match approved canonical bindings")
        planned_story_docs[path] = claim

    for row in correction_rows:
        character = row["character"]
        path = stories_root / f"story-en-u{ord(character):x}.yaml"
        if path not in planned_story_docs:
            if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
                raise SystemExit(f"missing or symlink related-family story: {path}")
            planned_story_docs[path] = yaml.load(base_stories[path], Loader=yaml.CSafeLoader)
        claim = planned_story_docs[path]
        if claim["id"] != row["id"] or claim["revision"] != row["baseRevision"]:
            raise SystemExit(f"{character}: approved story revision does not match the base claim")
        old_hash = sha256(claim["claimText"].encode("utf-8"))
        if old_hash != row["oldTextSha256"]:
            raise SystemExit(f"{character}: approved story old-text hash mismatch")
        text = row["text"]
        new_hash = sha256(text.encode("utf-8"))
        if new_hash != row["newTextSha256"]:
            raise SystemExit(f"{character}: approved new-text hash mismatch")
        sampled = sample_by_character.get(character)
        if sampled and (sampled.get("replacementTextHash") != new_hash
                        or sampled.get("reviewer") != row.get("reviewer")):
            raise SystemExit(f"{character}: published sample and approved correction differ")
        reviewer = row.get("reviewer")
        rationale = row.get("reviewRationale")
        author = row.get("author")
        if not reviewer or not rationale or not author:
            raise SystemExit(f"{character}: missing author or independent review decision")
        if editorial_identity(author) == editorial_identity(reviewer):
            raise SystemExit(f"{character}: author and reviewer must be independent")

        structure = structures[character]
        occurrence_by_id = {item["id"]: item for item in structure["occurrences"]}
        previous_bindings = {item["occurrence"]: item for item in claim["story"]["occurrences"]}
        pairs = row.get("occurrences")
        if not isinstance(pairs, list) or not pairs:
            raise SystemExit(f"{character}: approved binding set must be nonempty")
        bindings = []
        for pair in pairs:
            if not isinstance(pair, list) or len(pair) != 2:
                raise SystemExit(f"{character}: malformed reviewed occurrence pair")
            occurrence_id, label_id = pair
            occurrence = occurrence_by_id.get(occurrence_id)
            label = label_docs.get(label_id)
            if occurrence is None or label is None or label.get("status") != "approved":
                raise SystemExit(f"{character}: reviewed group or approved label is missing")
            previous = previous_bindings.get(occurrence_id)
            bindings.append({
                "structure": structure["id"],
                "occurrence": occurrence_id,
                "labelClaim": label_id,
                "authoredForm": previous["authoredForm"] if previous else occurrence["form"],
                "crosswalk": previous["crosswalk"] if previous else None,
            })

        target = row.get("target")
        if isinstance(target, dict) and isinstance(target.get("source"), str):
            reference_id = next((key for key, ref in references.items()
                                 if ref["url"] == target["url"] and ref["snapshotHash"] == target["snapshotHash"]), None)
            if reference_id is None:
                reference_id = next((key for key, ref in new_references.items()
                                     if ref["url"] == target["url"] and ref["snapshotHash"] == target["snapshotHash"]), None)
            if reference_id is None:
                raise SystemExit(f"{character}: approved target citation was not registered")
            claim["story"]["targetReference"] = reference_id
            claim["story"]["targetSelector"] = target.get("selector") or target.get("locator")
        elif isinstance(target, dict):
            target_reference = target.get("reference")
            target_selector = target.get("selector")
            if target_reference and target_selector:
                if target_reference not in references:
                    raise SystemExit(f"{character}: reviewed target reference is missing: {target_reference}")
                claim["story"]["targetReference"] = target_reference
                claim["story"]["targetSelector"] = target_selector
        elif row.get("targetSelector"):
            claim["story"]["targetSelector"] = row["targetSelector"]

        if claim["story"]["targetReference"] not in references or not claim["story"]["targetSelector"]:
            raise SystemExit(f"{character}: reviewed target mapping is incomplete")
        claim["claimText"] = text
        claim["localizedRevision"] = new_hash
        claim["story"]["occurrences"] = bindings
        claim["story"]["textRevision"] = new_hash
        target_ref = claim["story"]["targetReference"]
        evidence = [{
            "reference": target_ref,
            "claimField": "story.targetReference",
            "supportType": "exact-source-meaning-selector",
            "selector": claim["story"]["targetSelector"],
        }]
        for index, binding in enumerate(bindings):
            occurrence = occurrence_by_id[binding["occurrence"]]
            evidence.append({
                "reference": structure["reference"],
                "claimField": f"story.occurrences[{index}]",
                "supportType": "exact-component-occurrence",
                "selector": f"{occurrence['sourceID']}; strokes={','.join(evidence_strokes(structure, occurrence))}",
            })
        claim["evidence"] = evidence
        claim["author"] = {
            "name": author,
            "type": "agent",
            "recordedAt": args.reviewed_at,
        }
        revision = story_revision(claim)
        claim["revision"] = revision
        claim["review"] = {
            "state": "approved",
            "reviewer": reviewer,
            "reviewedAt": args.reviewed_at,
            "claimRevision": revision,
            "sourceRevision": reference_revision(evidence, references),
            "rationale": rationale,
        }

    receipt_out = coverage_root / "mnemonic-random-sample-review-2026-12-04.json"
    outputs = {path: yaml_bytes(doc) for path, doc in planned_label_docs.items()}
    outputs[receipt_out] = args.receipt.read_bytes()
    for index, input_path in enumerate(args.correction_batch, start=1):
        path = coverage_root / f"mnemonic-reviewed-corrections-{index}-2026-12-04.json"
        outputs[path] = input_path.read_bytes()
    for character in approved:
        path = stories_root / f"story-en-u{ord(character):x}.yaml"
        outputs[path] = yaml_bytes(planned_story_docs[path])

    writes = {}
    for path, data in outputs.items():
        current = read_output(path)
        if current == data:
            continue
        if current is not None and current != base_stories.get(path):
            raise SystemExit(f"conflicting existing review output: {path}")
        writes[path] = (current, data)
    if new_references:
        current = read_output(registry_path)
        block = yaml.safe_dump(list(new_references.values()), allow_unicode=True, sort_keys=False, width=100)
        writes[registry_path] = (current, current + ("\n" + block).encode("utf-8"))
    for path, (previous, _) in writes.items():
        if read_output(path) != previous:
            raise SystemExit(f"output changed during preflight: {path}")
    for path, (_, data) in writes.items():
        atomic_replace(path, data)

    print(f"Validated ranked sample: {len(sample)} stories, cohorts {counts}")
    print(f"Verified independently approved story revisions: {len(correction_rows)}")
    print(f"Files updated: {len(writes)}")
    print(f"Preserved release-ready public receipt: {receipt_out.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
