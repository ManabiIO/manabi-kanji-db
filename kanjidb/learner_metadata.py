"""Prepare the optional metadata used by the Reader kanji dictionary."""
import json
import unicodedata
from collections import defaultdict
from pathlib import Path

from . import yamlio


ASSET_NAME = "learner-metadata.json"


def release_metadata(root: Path, dictionary_characters: set[str]) -> bytes:
    levels = json.loads((root / "data/modern-jlpt-levels.json").read_text())["levels"]
    if any(len(character) != 1 or type(level) is not int or not 1 <= level <= 5
           for character, level in levels.items()):
        raise ValueError("invalid modern JLPT estimate")
    return json.dumps({
        "jlptLevels": {character: level for character, level in levels.items()
                       if character in dictionary_characters},
        "radicalForms": radical_forms(root),
        "compoundReadingUsage": compound_reading_usage(root, dictionary_characters),
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def radical_forms(root: Path) -> dict[str, list[dict[str, str]]]:
    rows = yamlio.load(root / "data/radicals.yaml")["items"]
    base_numbers = {row["id"]: row["kangxiNumber"] for row in rows if row.get("kangxiNumber")}
    forms = defaultdict(list)
    for row in rows:
        base_id = row.get("variantOfId")
        if not base_id or not str(base_id).isdigit():
            continue
        number = base_numbers.get(f"ka-radical-{int(base_id):03d}")
        if not number:
            continue
        glyph = unicodedata.normalize("NFKC", row["literal"])
        # The glyphs for さんずい have distinct Unicode code points.
        # Reader uses the ideograph form in modern kanji occurrences.
        if glyph == "⺡":
            glyph = "氵"
        reading = row.get("readingKana")
        if len(glyph) == 1 and reading and all(item["glyph"] != glyph for item in forms[number]):
            forms[number].append({"glyph": glyph, "reading": reading})
    return dict(forms)


def reading_frequency(matching: int, candidates: int, aligned: int) -> str | None:
    # Non-overlapping wording bands over ranked word types. Count any
    # unresolved candidates in the denominator and require good alignment.
    if candidates < 20 or matching <= 0 or aligned * 100 < candidates * 85:
        return None
    for threshold, qualifier in (
        (98, "almostAlways"),
        (85, "usually"),
        (65, "often"),
        (25, "sometimes"),
    ):
        if matching * 100 >= candidates * threshold:
            return qualifier
    return "rarely"


def sample_frequency(sample, base):
    forms = sample["forms"]
    candidates = sample["candidateCount"]
    aligned = sample["alignedCount"]
    if (type(candidates) is not int or type(aligned) is not int
            or base not in forms or not 1 <= len(forms) <= 2
            or any(type(count) is not int or count <= 0 for count in forms.values())
            or not 0 < sum(forms.values()) <= aligned <= candidates):
        raise ValueError("invalid compound-reading sample counts")
    return reading_frequency(sum(forms.values()), candidates, aligned)


def compound_reading_usage(root: Path, dictionary_characters: set[str]) -> dict:
    evidence = json.loads((root / "data/compound-reading-usage.json").read_text())
    version = evidence["version"]
    if version not in (1, 2):
        raise ValueError("unsupported compound-reading evidence version")
    records = {}
    for character, observations in evidence["characters"].items():
        if character not in dictionary_characters:
            continue
        readings = []
        for sample in observations:
            reading = sample["reading"]
            forms = sample["forms"]
            frequency = sample_frequency(sample, reading)
            if version == 2:
                novel = sample["novelSample"]
                if (not frequency or novel["forms"].keys() != forms.keys()
                        or frequency != sample_frequency(novel, reading)):
                    raise ValueError(f"inconsistent compound-reading cohorts for {character} {reading}")
                examples = sample["examples"]
                if any(example.get("surfaceForm") not in forms for example in examples):
                    raise ValueError(f"example pronunciation outside the sample for {character} {reading}")
            if frequency is not None:
                readings.append({
                    "reading": reading,
                    "forms": [reading] + sorted(set(forms) - {reading}),
                    "frequency": frequency,
                    "examples": [
                        {"word": example["word"], "reading": example["reading"]}
                        for example in sample["examples"]
                    ],
                    **({"exampleSurfaceForms": [example["surfaceForm"] for example in sample["examples"]]}
                       if version == 2 else {}),
                    "sources": evidence["sources"],
                })
        if readings:
            records[character] = readings
    return records
