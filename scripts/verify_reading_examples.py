#!/usr/bin/env python3
"""Verify approved reading-example claims against pinned JMdict and Furigana archives."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kanjidb.validation import load_project, parse_reading_example_evidence  # noqa: E402


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _allowed_pairs(entry: ET.Element) -> set[tuple[str, str]]:
    spellings = {item.text or "" for item in entry.findall("./k_ele/keb")}
    pairs: set[tuple[str, str]] = set()
    for reading in entry.findall("./r_ele"):
        reb = reading.findtext("reb", default="")
        restrictions = {item.text or "" for item in reading.findall("re_restr")}
        if reading.find("re_nokanji") is None and reb:
            pairs.update((keb, reb) for keb in (restrictions or spellings) if keb in spellings)
    return pairs


def _applicable_senses(entry: ET.Element, word: str, reading: str) -> list[int]:
    applicable = []
    for index, sense in enumerate(entry.findall("./sense"), 1):
        written_restrictions = {item.text or "" for item in sense.findall("stagk")}
        reading_restrictions = {item.text or "" for item in sense.findall("stagr")}
        if (not written_restrictions or word in written_restrictions) and (
            not reading_restrictions or reading in reading_restrictions
        ):
            applicable.append(index)
    return applicable


def _verify_archive_pin(label: str, path: Path, reference_ids: set[str], sources: dict, refs: dict) -> None:
    source_ids = {refs[ref_id]["source"] for ref_id in reference_ids}
    if len(source_ids) != 1:
        raise ValueError(f"approved reading examples must use exactly one pinned {label} source")
    source_id = next(iter(source_ids))
    source = sources[source_id]
    digest = source.get("sha256")
    for ref_id in sorted(reference_ids):
        ref = refs[ref_id]
        if ref.get("revision") != source["revision"]:
            raise ValueError(f"{ref_id}: {label} reference revision differs from registered source {source_id}")
        if ref.get("snapshotHash") != digest:
            raise ValueError(f"{ref_id}: {label} reference SHA-256 differs from registered source {source_id}")
    if _sha256(path) != digest:
        raise ValueError(f"{label} archive SHA-256 differs from the registered source pin for {source_id}")


def _furigana_member(ref_id: str, external_id: str) -> str:
    archive_name, _, member = external_id.partition("!")
    parts = [archive_name, *member.split("/")]
    if (
        "/" in archive_name or "\\" in external_id or "!" in member
        or not archive_name.endswith(".zip") or not member.endswith(".json")
        or any(ord(char) < 32 or ord(char) == 127 for char in external_id)
        or any(part in {"", ".", ".."} or part != part.strip() or ":" in part for part in parts)
    ):
        raise ValueError(f"{ref_id}: malformed Furigana externalId {external_id!r}; expected archive.zip!relative/member.json")
    return member


def verify(jmdict_path: Path, furigana_path: Path) -> tuple[int, int]:
    claims, sources, refs = load_project(ROOT)
    jmdict_ref_ids: set[str] = set()
    furigana_ref_ids: set[str] = set()
    wanted: dict[int, list[tuple[str, dict]]] = {}
    alignments: dict[str, dict] = {}
    for claim in claims:
        if claim["kind"] != "reading-example" or claim["status"] != "approved":
            continue
        claim_id = claim["id"]
        alignment = parse_reading_example_evidence(claim, refs, ROOT / "content" / f"{claim_id}.yaml")
        jmdict_ref_ids.add(alignment["jmdict_reference_id"])
        furigana_ref_ids.add(alignment["furigana_reference_id"])
        wanted.setdefault(alignment["jmdict_entry_id"], []).append((claim_id, alignment))
        alignments[claim_id] = alignment

    _verify_archive_pin("JMdict", jmdict_path, jmdict_ref_ids, sources, refs)
    _verify_archive_pin("JmdictFurigana", furigana_path, furigana_ref_ids, sources, refs)
    member_by_ref = {
        ref_id: _furigana_member(ref_id, refs[ref_id]["externalId"])
        for ref_id in sorted(furigana_ref_ids)
    }
    alignments_by_member: dict[str, list[tuple[str, dict]]] = {}
    for claim_id, alignment in alignments.items():
        member = member_by_ref[alignment["furigana_reference_id"]]
        alignments_by_member.setdefault(member, []).append((claim_id, alignment))

    found: dict[int, ET.Element] = {}
    with gzip.open(jmdict_path, "rb") as stream:
        for _, entry in ET.iterparse(stream, events=("end",)):
            if entry.tag == "entry":
                sequence = entry.findtext("ent_seq")
                if sequence and int(sequence) in wanted:
                    entry_id = int(sequence)
                    if entry_id in found:
                        raise ValueError(f"duplicate JMdict entry sequence: {entry_id}")
                    found[entry_id] = entry
                else:
                    entry.clear()
    missing = set(wanted) - found.keys()
    if missing:
        raise ValueError(f"JMdict entry IDs not found: {sorted(missing)}")

    errors = []
    for entry_id, references in wanted.items():
        entry = found[entry_id]
        for claim_id, alignment in references:
            pair = alignment["word"], alignment["word_reading"]
            if pair not in _allowed_pairs(entry):
                errors.append(f"{claim_id}: {pair!r} is not allowed by JMdict entry {entry_id}")
            senses = _applicable_senses(entry, *pair)
            if senses != alignment["applicable_sense_indices"]:
                errors.append(f"{claim_id}: applicable senses {senses} differ from selector {alignment['applicable_sense_indices']}")
        entry.clear()

    with zipfile.ZipFile(furigana_path) as archive:
        member_counts = Counter(archive.namelist())
        for member, selected in alignments_by_member.items():
            ref_ids = ", ".join(sorted({alignment["furigana_reference_id"] for _, alignment in selected}))
            if member_counts[member] == 0:
                raise ValueError(f"{ref_ids}: Furigana ZIP member {member!r} does not exist")
            if member_counts[member] != 1:
                raise ValueError(f"{ref_ids}: Furigana ZIP member {member!r} is ambiguous")
            try:
                rows = json.loads(archive.read(member).decode("utf-8-sig"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError(f"{ref_ids}: Furigana ZIP member {member!r} is not valid UTF-8 JSON") from exc
            if not isinstance(rows, list):
                raise ValueError(f"{ref_ids}: Furigana ZIP member {member!r} must contain a JSON array")
            for claim_id, alignment in selected:
                row_index = alignment["furigana_row"] - 1
                if not 0 <= row_index < len(rows):
                    errors.append(f"{claim_id}: Furigana row {alignment['furigana_row']} does not exist")
                    continue
                row = rows[row_index]
                if (row.get("text"), row.get("reading")) != (alignment["word"], alignment["word_reading"]):
                    errors.append(f"{claim_id}: Furigana row does not match the selected word and reading")
                    continue
                if "".join(segment["ruby"] for segment in row["furigana"]) != alignment["word"]:
                    errors.append(f"{claim_id}: Furigana ruby spans do not reconstruct the spelling")
                    continue
                if "".join(segment.get("rt") or segment["ruby"] for segment in row["furigana"]) != alignment["word_reading"]:
                    errors.append(f"{claim_id}: Furigana ruby readings do not reconstruct the reading")
                    continue
                offset = 0
                matches = []
                for segment in row["furigana"]:
                    if offset == alignment["target_scalar_offset"] and (
                        segment["ruby"], segment.get("rt") or segment["ruby"]
                    ) == (alignment["ruby"], alignment["target_reading"]):
                        matches.append(segment)
                    offset += len(segment["ruby"])
                if len(matches) != 1:
                    errors.append(f"{claim_id}: ruby row does not assign {alignment['target_reading']} to the selected target span")
    if errors:
        raise ValueError("\n".join(errors))
    return len(alignments), len(wanted)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jmdict_gzip", type=Path, help="gzip archive matching the registry pin")
    parser.add_argument("furigana_zip", type=Path, help="JmdictFurigana ZIP matching the registry pin")
    args = parser.parse_args()
    for path in (args.jmdict_gzip, args.furigana_zip):
        if path.is_symlink() or not path.is_file():
            raise SystemExit(f"source archive must be a regular non-symlink file: {path}")
    examples, entries = verify(args.jmdict_gzip, args.furigana_zip)
    print(f"verified: approved_reading_examples={examples}; exact_JMdict_entries={entries}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
