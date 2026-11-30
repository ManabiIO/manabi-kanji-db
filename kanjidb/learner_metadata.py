"""Prepare the optional metadata used by the Reader kanji dictionary."""
import json
import hashlib
import unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from . import yamlio


ASSET_NAME = "learner-metadata.json"


def release_metadata(root: Path, dictionary_characters: set[str]) -> bytes:
    levels = json.loads((root / "data/modern-jlpt-levels.json").read_text())["levels"]
    if any(len(character) != 1 or type(level) is not int or not 1 <= level <= 5
           for character, level in levels.items()):
        raise ValueError("invalid modern JLPT estimate")
    radical_context = yamlio.load(root / "data/learner/radical-47.yaml")["radicals"]
    return json.dumps({
        "jlptLevels": {character: level for character, level in levels.items()
                       if character in dictionary_characters},
        "radicalForms": radical_forms(root, radical_context),
        "compoundReadingUsage": compound_reading_usage(root, dictionary_characters),
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def radical_forms(root: Path, radical_context: dict | None = None) -> dict[str, list[dict[str, str]]]:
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
    result = dict(forms)
    for number, context in (radical_context or {}).items():
        number = str(number)
        canonical = context["literal"]
        matches = [item for item in result.get(number, []) if item["glyph"] == canonical]
        entry = matches[0] if matches else {"glyph": canonical}
        if matches:
            result[number].remove(entry)
        entry.update({key: context[key] for key in
                      ("displayName", "meaning", "searchAliases", "readingEvidence", "relatedCharacters")})
        # A verified modern Japanese name replaces the imported candidate reading
        # for this one display form; other radical forms remain unchanged.
        entry["reading"] = context["displayName"]
        if context.get("historicalForms"):
            entry["historicalForms"] = [_historical_form(root, item) for item in context["historicalForms"]]
        result.setdefault(number, []).insert(0, entry)
    return result


def _historical_form(root: Path, item: dict) -> dict:
    path = root / item["asset"]
    if path.is_symlink() or not path.is_file() or not path.resolve(strict=True).is_relative_to(root.resolve(strict=True)):
        raise ValueError("historical form asset must be a regular file inside the repository")
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != item["sourceSHA256"]:
        raise ValueError("historical form asset bytes do not match the pinned source hash")
    svg = ET.fromstring(data)
    if svg.tag != "{http://www.w3.org/2000/svg}svg" or svg.get("viewBox") != "0 0 300 300":
        raise ValueError("unsupported pinned historical form SVG geometry")
    paths = svg.findall(".//{http://www.w3.org/2000/svg}path")
    if len(paths) != 1 or paths[0].get("transform") or not paths[0].get("d"):
        raise ValueError("historical form must contain one untransformed vector path")
    return {
        key: item[key] for key in ("kind", "assetID", "title", "caption", "sourceURL", "sourceRevision",
                                   "sourceSHA256", "attribution", "license", "licenseURL")
    } | {"viewBox": [0, 0, 300, 300], "paths": [paths[0].get("d")]}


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
