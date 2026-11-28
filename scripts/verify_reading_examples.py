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


def verify(jmdict_path: Path, furigana_path: Path) -> tuple[int, int]:
    claims, sources, refs = load_project(ROOT)
    jmdict_source_ids = set()
    furigana_source_ids = set()
    wanted: dict[int, list[tuple[str, dict]]] = {}
    alignments = {}
    for claim in claims:
        if claim["kind"] != "reading-example" or claim["status"] != "approved":
            continue
        alignment = parse_reading_example_evidence(claim, refs, ROOT / "content" / f"{claim['id']}.yaml")
        jmdict_source_id = refs[alignment["jmdict_reference_id"]]["source"]
        furigana_source_id = refs[alignment["furigana_reference_id"]]["source"]
        jmdict_source_ids.add(jmdict_source_id)
        furigana_source_ids.add(furigana_source_id)
        wanted.setdefault(alignment["jmdict_entry_id"], []).append((claim["id"], alignment))
        alignments[claim["id"]] = (claim, alignment)

    if len(jmdict_source_ids) != 1 or len(furigana_source_ids) != 1:
        raise ValueError("approved reading examples must use exactly one pinned JMdict source and one Furigana source")
    jmdict_source = sources[next(iter(jmdict_source_ids))]
    furigana_source = sources[next(iter(furigana_source_ids))]
    if _sha256(jmdict_path) != jmdict_source.get("sha256"):
        raise ValueError("JMdict archive SHA-256 differs from the registered source pin")
    if _sha256(furigana_path) != furigana_source.get("sha256"):
        raise ValueError("JmdictFurigana archive SHA-256 differs from the registered source pin")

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
        furigana_ref = next(
            ref for ref in refs.values()
            if ref["source"] == next(iter(furigana_source_ids))
        )
        member = furigana_ref["externalId"].split("!", 1)[1]
        rows = json.loads(archive.read(member).decode("utf-8-sig"))
    for claim_id, (claim, alignment) in alignments.items():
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
        del claim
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
