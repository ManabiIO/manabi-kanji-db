"""Prepare the optional metadata used by the Reader kanji dictionary."""
import json
import hashlib
import gzip
import unicodedata
import re
from decimal import Decimal, InvalidOperation
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from . import yamlio
from .validation import exact_keys, is_scalar, need, nonempty


ASSET_NAME = "learner-metadata.json"
COMPOUND_EVIDENCE_ASSET = "compound-reading-evidence.json"
COMPOUND_SOURCE_REFERENCES = {
    "globalRank": "compound-jiten-global-ranks",
    "novelRank": "compound-jiten-novel-ranks",
    "permittedPair": "compound-jmdict-permitted-pairs",
    "qualifiedSense": "compound-jmdict-qualified-pairs",
    "alignedReading": "compound-furigana-alignments",
}
CJK_RADICALS_SHA256 = "826f83be25cd18fb8a5015a514704504e1982e840ea14d058bf583e1cc620c83"
KANJIDIC_SHA256 = "65f1fd6bac364ceab956b4b3716a9951edf89308e4ec43afdd91d7984e9034b4"


def katakana(text):
    return "".join(chr(ord(char) + 96) if "ぁ" <= char <= "ゖ" else char for char in text)


def _normalize_svg_path(data: str) -> str:
    token_pattern = re.compile(r"[A-Za-z]|[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")
    tokens = []
    cursor = 0
    for match in token_pattern.finditer(data):
        if not re.fullmatch(r"[,\s]*", data[cursor:match.start()]):
            raise ValueError("historical form path contains unsupported SVG syntax")
        tokens.append(match.group())
        cursor = match.end()
    if not tokens or not re.fullmatch(r"[,\s]*", data[cursor:]):
        raise ValueError("historical form path contains unsupported SVG syntax")

    current = [Decimal(0), Decimal(0)]
    start = [Decimal(0), Decimal(0)]
    command = None
    output = []
    index = 0

    def fmt(value: Decimal) -> str:
        value = value.normalize()
        text = format(value, "f")
        return text.rstrip("0").rstrip(".") if "." in text else text

    while index < len(tokens):
        if tokens[index].isalpha():
            command = tokens[index]
            index += 1
            if command not in "MmLlCcZz":
                raise ValueError("historical form path contains unsupported SVG commands")
            if command in "Zz":
                if not output:
                    raise ValueError("historical form path closes before its first point")
                output.append("Z")
                current = start[:]
                command = None
                continue
        if command is None:
            raise ValueError("historical form path is missing a command")
        arity = 6 if command in "Cc" else 2
        if index + arity > len(tokens) or any(token.isalpha() for token in tokens[index:index + arity]):
            raise ValueError("historical form path has an incomplete coordinate group")
        group = []
        try:
            group = [Decimal(token) for token in tokens[index:index + arity]]
        except InvalidOperation as error:
            raise ValueError("historical form path has an invalid coordinate") from error
        if any(not value.is_finite() or abs(value) > 4096 for value in group):
            raise ValueError("historical form path coordinate is outside the supported range")
        relative = command.islower()
        absolute_command = command.upper()
        if absolute_command == "M":
            point = group[:2]
            if relative:
                point = [current[0] + point[0], current[1] + point[1]]
            if any(abs(value) > 4096 for value in point):
                raise ValueError("historical form path coordinate is outside the supported range")
            current = point
            start = point[:]
            output.append("M " + " ".join(fmt(value) for value in point))
            command = "l" if relative else "L"
        elif absolute_command == "L":
            point = group[:2]
            if relative:
                point = [current[0] + point[0], current[1] + point[1]]
            if any(abs(value) > 4096 for value in point):
                raise ValueError("historical form path coordinate is outside the supported range")
            current = point
            output.append("L " + " ".join(fmt(value) for value in point))
        else:
            points = [group[offset:offset + 2] for offset in (0, 2, 4)]
            if relative:
                points = [[current[0] + point[0], current[1] + point[1]] for point in points]
            if any(abs(value) > 4096 for point in points for value in point):
                raise ValueError("historical form path coordinate is outside the supported range")
            current = points[-1]
            output.append("C " + " ".join(fmt(value) for point in points for value in point))
        index += arity
        if index < len(tokens) and tokens[index].isalpha():
            continue
        if index < len(tokens) and command in "Zz":
            raise ValueError("historical form path has coordinates after close")
    if not output or output[0][0] != "M":
        raise ValueError("historical form path must begin with a move")
    return " ".join(output)


def release_metadata(root: Path, dictionary_characters: set[str]) -> bytes:
    levels = json.loads((root / "data/modern-jlpt-levels.json").read_text())["levels"]
    if any(len(character) != 1 or type(level) is not int or not 1 <= level <= 5
           for character, level in levels.items()):
        raise ValueError("invalid modern JLPT estimate")
    families = radical_forms(root, dictionary_characters=dictionary_characters)
    detail_fields = {
        "glyph", "canonicalGlyph", "reading", "meaning", "meaningReferences",
        "displayName", "displayNameReferences", "positionKind", "positionExample",
        "positionReferences", "searchAliases", "readingAliases",
    }
    return json.dumps({
        "jlptLevels": {character: level for character, level in levels.items()
                       if character in dictionary_characters},
        "radicalForms": families,
        "radicalDetails": {
            number: [{key: value for key, value in form.items() if key in detail_fields} for form in forms]
            for number, forms in families.items()
        },
        "compoundReadingUsage": compound_reading_usage(root, dictionary_characters),
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


RADICAL_POSITIONS = {
    "へん": "left",
    "つくり": "right",
    "かんむり": "top",
    "あし": "bottom",
    "たれ": "upperLeft",
    "にょう": "lowerLeft",
    "かまえ": "enclosure",
}


def radical_display_overrides(
    root: Path, *, references: set[str] | None = None,
) -> dict[tuple[str, str], dict]:
    path = root / "data/learner/radical-display.yaml"
    document = yamlio.load(path)
    exact_keys(document, {"version", "forms"}, path)
    need(type(document.get("version")) is int and document["version"] == 1, path, "version", "expected version 1")
    need(isinstance(document.get("forms"), list), path, "forms", "expected a list of radical forms")
    if references is None:
        references = {item["id"] for item in yamlio.load(root / "sources/registry.yaml")["references"]}
    fields = {
        "radicalNumber", "glyph", "displayName", "displayNameReferences",
        "positionKind", "positionExample", "positionReferences",
    }
    overrides = {}
    for index, item in enumerate(document["forms"]):
        location = f"forms[{index}]"
        exact_keys(item, fields, path, location)
        number = item.get("radicalNumber")
        glyph = item.get("glyph")
        need(type(number) is int and 1 <= number <= 214, path, f"{location}.radicalNumber",
             "expected an integer from 1 to 214")
        need(is_scalar(glyph), path, f"{location}.glyph", "expected one Unicode scalar")
        nonempty(item.get("displayName"), path, f"{location}.displayName")

        citation_fields = ["displayNameReferences"]
        if "positionKind" in item:
            need(item["positionKind"] in RADICAL_POSITIONS.values(), path, f"{location}.positionKind",
                 "unknown radical position")
            citation_fields.append("positionReferences")
            if "positionExample" in item:
                need(is_scalar(item["positionExample"]), path, f"{location}.positionExample",
                     "expected one Unicode scalar")
        else:
            need(not {"positionExample", "positionReferences"} & item.keys(), path, location,
                 "position example and references require positionKind")
        for key in citation_fields:
            citations = item.get(key)
            need(isinstance(citations, list) and citations
                 and all(isinstance(ref, str) and ref in references for ref in citations)
                 and len(citations) == len(set(citations)), path, f"{location}.{key}",
                 "expected unique IDs from the source registry")
        identity = (str(number), glyph)
        need(identity not in overrides, path, location, "duplicate radical display form")
        overrides[identity] = {key: value for key, value in item.items()
                               if key not in {"radicalNumber", "glyph"}}
    return overrides


def _unicode_radical_crosswalk(root: Path) -> dict[int, str]:
    path = root / "sources/CJKRadicals-17.0.0.txt"
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != CJK_RADICALS_SHA256:
            raise ValueError("unexpected Unicode CJKRadicals source; use the pinned 17.0.0 snapshot")
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        fields = [field.strip() for field in line.split(";")]
        if len(fields) != 3:
            raise ValueError("invalid Unicode CJKRadicals row")
        radical_number = fields[0]
        # Apostrophe suffixes identify alternate forms. Use only the exact
        # canonical family row here; character membership comes from KANJIDIC2.
        if not radical_number.isdigit():
            continue
        number = int(radical_number)
        try:
            ideograph = chr(int(fields[2], 16))
        except (ValueError, OverflowError) as error:
            raise ValueError("invalid Unicode CJKRadicals ideograph") from error
        if len(ideograph) != 1 or number in result:
            raise ValueError("duplicate or invalid Unicode CJKRadicals family row")
        result[number] = ideograph
    if set(result) != set(range(1, 215)):
        raise ValueError("Unicode CJKRadicals source must contain all 214 canonical families")
    return result


def _radical_family_examples(root: Path, dictionary_characters: set[str]) -> dict[str, list[dict[str, int | str]]]:
    path = root / "sources/kanjidic2-2026-332.xml.gz"
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != KANJIDIC_SHA256:
            raise ValueError("unexpected KANJIDIC2 archive; use the pinned 2026-332 snapshot")
    with gzip.open(path, "rb") as source:
        document = ET.parse(source).getroot()
    if document.tag != "kanjidic2" or document.findtext("header/database_version") != "2026-332":
        raise ValueError("unexpected KANJIDIC2 edition for radical family examples")

    candidates = defaultdict(list)
    seen = set()
    for entry in document.findall("character"):
        literal = entry.findtext("literal")
        if not literal or literal not in dictionary_characters:
            continue
        if literal in seen:
            raise ValueError(f"duplicate KANJIDIC2 character for radical example {literal}")
        seen.add(literal)
        misc = entry.find("misc")
        grade_text = misc.findtext("grade") if misc is not None else None
        frequency_text = misc.findtext("freq") if misc is not None else None
        grade = int(grade_text) if grade_text else None
        frequency = int(frequency_text) if frequency_text else None
        for radical in entry.findall("radical/rad_value"):
            if radical.get("rad_type") != "classical":
                continue
            number = int(radical.text)
            if not 1 <= number <= 214:
                continue
            rank = (frequency is None, frequency or 0, grade is None, grade or 0, ord(literal))
            example = {"glyph": literal}
            if grade is not None:
                example["grade"] = grade
            if frequency is not None:
                example["frequency"] = frequency
            candidates[str(number)].append((rank, example))

    return {
        number: [example for _, example in sorted(items, key=lambda item: item[0])[:3]]
        for number, items in candidates.items()
    }


def radical_forms(root: Path, dictionary_characters: set[str] | None = None) -> dict[str, list[dict]]:
    rows = yamlio.load(root / "data/radicals.yaml")["items"]
    radical_context = yamlio.load(root / "data/learner/radical-47.yaml")["radicals"]
    references = {item["id"]: item for item in yamlio.load(root / "sources/registry.yaml")["references"]}
    overrides = radical_display_overrides(root, references=set(references))
    canonical_glyphs = _unicode_radical_crosswalk(root)
    base_rows = {int(row["kangxiNumber"]): row for row in rows
                 if row.get("kangxiNumber") and not row.get("variantOfId")}
    if set(base_rows) != set(canonical_glyphs):
        raise ValueError("Kanji Alive radical heads do not cover the Unicode 214-family crosswalk")
    base_numbers = {row["id"]: row["kangxiNumber"] for row in rows if row.get("kangxiNumber")}
    forms = defaultdict(list)
    for number, row in base_rows.items():
        # Some compatibility radical glyphs (and Kanji Alive's private-use
        # placeholders) do not normalize to their ideographic display form.
        # Use Unicode's explicit family crosswalk rather than codepoint math or
        # compatibility normalization for the family head identity.
        forms[str(number)].append({
            "glyph": canonical_glyphs[number],
            "reading": row["readingKana"],
            "meaning": row["englishMeaning"],
            "meaningReferences": [row["reference"]],
        })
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
            form = {"glyph": glyph, "reading": reading}
            position = (row.get("positionJapanese") or "").split(",", 1)[0]
            if kind := RADICAL_POSITIONS.get(position):
                form["positionKind"] = kind
                form["positionReferences"] = [row["reference"]]
            forms[number].append(form)
    result = dict(forms)
    examples_by_number = _radical_family_examples(root, dictionary_characters or set())
    for number, context in radical_context.items():
        number = str(number)
        canonical = context["literal"]
        matches = [item for item in result.get(number, []) if item["glyph"] == canonical]
        entry = matches[0] if matches else {"glyph": canonical}
        if matches:
            result[number].remove(entry)
        entry.update({key: value for key, value in context.items()
                      if key not in {"literal", "historicalForms"}})
        # A verified modern Japanese name replaces the imported candidate reading
        # for this one display form; other radical forms remain unchanged.
        entry["reading"] = context["displayName"]
        if context.get("historicalForms"):
            entry["historicalForms"] = [_historical_form(root, item, "candidate") for item in context["historicalForms"]]
        result[number].insert(0, entry)

    # Use the Japanese display glyph for family 174 and keep the traditional
    # glyph available as a separate form. Unicode family identity stays explicit.
    traditional = result["174"][0]
    modern = next((form for form in result["174"] if form["glyph"] == "青"), {"glyph": "青"})
    if modern in result["174"]:
        result["174"].remove(modern)
    result["174"].insert(0, traditional | modern | {"searchAliases": [traditional["glyph"]]})
    for number, entries in result.items():
        canonical = canonical_glyphs[int(number)]
        if entries[0]["glyph"] != canonical:
            entries[0]["canonicalGlyph"] = canonical
        for entry in entries:
            entry.update(overrides.pop((number, entry["glyph"]), {}))
    if overrides:
        raise ValueError(f"radical display overrides have no exported form: {sorted(overrides)}")

    for number, items in _reviewed_radical_art(root, references).items():
        for item in items:
            entry = next((candidate for candidate in result.get(number, [])
                          if candidate["glyph"] == item["subject"]), None)
            if entry is None:
                raise ValueError(f"reviewed art subject is not a form of radical family {number}")
            history = entry.setdefault("historicalForms", [])
            existing = next((form for form in history if form["assetID"] == item["assetID"]), None)
            if existing is None:
                history.append(_historical_form(root, item, item["decision"]))
            else:
                history[history.index(existing)] = _historical_form(root, item, item["decision"])

    # Candidates and rejected/unsupported forms remain in the DB provenance
    # manifests; the Reader payload only contains fully rendered approved art.
    for entries in result.values():
        for entry in entries:
            history = entry.get("historicalForms")
            if history is not None:
                approved = [form for form in history if form.get("status") == "approved"]
                if approved:
                    entry["historicalForms"] = approved
                else:
                    entry.pop("historicalForms")

    # Attach examples after canonical head promotion so 川 (and any other
    # curated head) retains them when the imported radical row is replaced.
    for number, examples in examples_by_number.items():
        result[number][0]["examples"] = examples
    return result


def _historical_form(root: Path, item: dict, status: str = "candidate") -> dict:
    path = root / item["asset"]
    if path.is_symlink() or not path.is_file() or not path.resolve(strict=True).is_relative_to(root.resolve(strict=True)):
        raise ValueError("historical form asset must be a regular file inside the repository")
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != item["sourceSHA256"]:
        raise ValueError("historical form asset bytes do not match the pinned source hash")
    svg = ET.fromstring(data)
    if svg.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("unsupported pinned historical form SVG geometry")
    metadata = {
        key: item[key] for key in ("kind", "assetID", "title", "caption", "sourceURL", "sourceRevision",
                                   "sourceSHA256", "attribution", "license", "licenseURL")
    } | {"status": "approved" if status in {"include", "approved"} else "candidate"}
    if status not in {"include", "approved"}:
        return metadata
    box = svg.get("viewBox")
    if box is None:
        bounds = [0.0, 0.0, 300.0, 300.0]
    else:
        parts = box.split()
        if len(parts) != 4:
            raise ValueError("unsupported pinned historical form viewBox")
        try:
            bounds = [float(value) for value in parts]
        except ValueError as error:
            raise ValueError("unsupported pinned historical form viewBox") from error
        if any(not value.is_integer() and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", text)
               for value, text in zip(bounds, parts)):
            raise ValueError("unsupported pinned historical form viewBox")
    if (any(not 0 <= value <= 300 for value in bounds)
            or bounds[0] != 0 or bounds[1] != 0
            or bounds[2] <= 0 or bounds[3] <= 0
            or abs(bounds[2] - bounds[3]) > 0.001):
        raise ValueError("unsupported pinned historical form viewBox")
    paths = svg.findall(".//{http://www.w3.org/2000/svg}path")
    if len(paths) != 1 or paths[0].get("transform") or not paths[0].get("d"):
        raise ValueError("historical form must contain one untransformed vector path")
    path_data = _normalize_svg_path(paths[0].get("d"))
    result = metadata | {"viewBox": bounds, "paths": [path_data], "assetReferences": item["assetReferences"]}
    return result


def _reviewed_radical_art(root: Path, references: dict[str, dict]) -> dict[str, list[dict]]:
    manifest = yamlio.load(root / "assets/assets.yaml")
    assets = {item["id"]: item for item in manifest["items"]}
    path = root / "data/learner/radical-art-review.yaml"
    review = yamlio.load(path)
    exact_keys(review, {"version", "reviewer", "reviewedAt", "items"}, path)
    need(type(review.get("version")) is int and review["version"] == 2, path, "version", "expected version 2")
    nonempty(review.get("reviewer"), path, "reviewer")
    nonempty(review.get("reviewedAt"), path, "reviewedAt")
    need(isinstance(review.get("items"), list), path, "items", "expected a list of art decisions")
    result = defaultdict(list)
    seen = set()
    for index, item in enumerate(review["items"]):
        location = f"items[{index}]"
        exact_keys(item, {"radicalNumber", "assetID", "decision", "title", "caption", "evidence", "rationale",
                          "reviewedSource"}, path, location)
        number = str(item["radicalNumber"])
        asset_id = item.get("assetID")
        need(isinstance(asset_id, str) and asset_id in assets and asset_id not in seen, path, f"{location}.assetID",
             "duplicate or unknown asset")
        seen.add(asset_id)
        asset = assets[asset_id]
        decision = item.get("decision")
        need(decision in ("include", "candidate"), path, f"{location}.decision", "expected include or candidate")
        if decision == "include":
            nonempty(item.get("rationale"), path, f"{location}.rationale")
            evidence = item.get("evidence")
            expected = {asset["descriptionReference"], asset["mediaReference"]}
            need(isinstance(evidence, list) and len(evidence) == len(expected)
                 and all(isinstance(ref, str) and ref in expected and ref in references for ref in evidence)
                 and set(evidence) == expected, path, f"{location}.evidence",
                 "included art requires its exact description and media references")
            reviewed_source = {
                "assetRevision": asset["revision"],
                "assetSHA256": asset["sha256"],
                "references": {
                    ref: {key: references[ref][key] for key in ("revision", "snapshotHash")}
                    for ref in evidence
                },
            }
            need(item.get("reviewedSource") == reviewed_source, path, f"{location}.reviewedSource",
                 f"review for {asset_id} does not match the current asset and reference snapshots")
        result[number].append({
            "subject": asset["subject"],
            "kind": asset["kind"],
            "assetID": asset_id,
            "title": item["title"],
            "caption": item["caption"],
            "asset": asset["path"],
            "sourceURL": asset["licenseEvidenceURL"],
            "sourceRevision": asset["revision"],
            "assetReferences": [asset["descriptionReference"], asset["mediaReference"]],
            "sourceSHA256": asset["sha256"],
            "attribution": asset["attribution"],
            "license": asset["license"],
            "licenseURL": asset["licenseEvidenceURL"],
            "decision": decision,
        })
    return dict(result)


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


def validate_compound_rows(character, sample):
    rows = sample["cohortRows"]
    pairs = {}
    fact_rows = set()
    for row in rows:
        word, reading = row["word"], row["reading"]
        pair = word, reading
        ranks = [row[key] for key in ("globalRank", "novelRank") if row[key] is not None]
        if (word.count(character) != 1 or not reading or pair in pairs
                or type(row["factRow"]) is not int or row["factRow"] < 1 or row["factRow"] in fact_rows
                or not ranks or any(type(rank) is not int or not 1 <= rank <= 50_000 for rank in ranks)
                or not re.fullmatch(r"[1-9][0-9]*", row["entryID"])
                or type(row["qualifiedSense"]) is not int or row["qualifiedSense"] < 1
                or (row["alignedReading"] is not None and not (isinstance(row["alignedReading"], str) and row["alignedReading"]))
                or (row["matchingForm"] is not None and
                    (row["matchingForm"] != row["alignedReading"] or row["matchingForm"] not in sample["forms"]))):
            raise ValueError(f"invalid compound-reading row for {character} {sample['reading']}: {pair}")
        pairs[pair] = row
        fact_rows.add(row["factRow"])
    for key, cohort in (("globalRank", sample), ("novelRank", sample["novelSample"])):
        ranked = [row for row in rows if row[key] is not None]
        matches = Counter(row["matchingForm"] for row in ranked)
        if (len(ranked) != cohort["candidateCount"]
                or sum(bool(row["alignedReading"]) for row in ranked) != cohort["alignedCount"]
                or any(matches[form] != count for form, count in cohort["forms"].items())):
            raise ValueError(f"compound-reading rows disagree with {key} counts for {character} {sample['reading']}")
    for example in sample["examples"]:
        row = pairs.get((example["word"], example["reading"]))
        if not row or row["globalRank"] is None or row["matchingForm"] != example["surfaceForm"]:
            raise ValueError(f"compound-reading example missing from global cohort for {character}")


def compound_reading_usage(root: Path, dictionary_characters: set[str]) -> dict:
    evidence = json.loads((root / "data/compound-reading-usage.json").read_text())
    return project_compound_readings(evidence, dictionary_characters)


def project_compound_readings(evidence, dictionary_characters):
    version = evidence["version"]
    if version not in (1, 2, 3):
        raise ValueError("unsupported compound-reading evidence version")
    if version == 3 and evidence["sourceReferences"] != COMPOUND_SOURCE_REFERENCES:
        raise ValueError("unregistered compound-reading source references")
    records = {}
    for character, observations in evidence["characters"].items():
        if character not in dictionary_characters:
            continue
        readings = []
        for sample in observations:
            reading = sample["reading"]
            forms = sample["forms"]
            frequency = sample_frequency(sample, reading)
            if version == 3:
                validate_compound_rows(character, sample)
            if version >= 2:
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
                       if version >= 2 else {}),
                    **({"evidenceAsset": COMPOUND_EVIDENCE_ASSET,
                        "evidenceID": f"{character}/{reading}",
                        "compoundReadingReferences": list(COMPOUND_SOURCE_REFERENCES.values()),
                        "globalSample": {key: sample[key] for key in ("candidateCount", "alignedCount", "forms")},
                        "novelSample": sample["novelSample"]} if version == 3 else {}),
                    "sources": evidence["sources"],
                })
        if readings:
            records[character] = readings
    return records
