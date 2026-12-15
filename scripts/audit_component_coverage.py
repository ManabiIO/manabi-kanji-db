"""Compare dictionary lookup availability with reviewed English labels on Japanese glyphs."""

import argparse
import collections
from contextlib import closing
import gzip
import hashlib
import itertools
import json
import os
import sqlite3
import tempfile
import zlib
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path


def reviewed_label_disposition(database, decisions):
    if decisions.get("version") != 1:
        raise ValueError("unsupported component-label review manifest")
    withheld = decisions.get("withheld")
    if not isinstance(withheld, list):
        raise ValueError("component-label review manifest requires a withheld list")
    for item in withheld:
        if item.get("decision") != "withhold":
            raise ValueError("coverage report may include only withheld label decisions")
        reference = database.execute(
            "SELECT source_id, revision, snapshot_hash FROM reference WHERE id=?",
            (item["reference"],),
        ).fetchone()
        if reference != (item["source"], item["sourceRevision"], item["sourceSHA256"]):
            raise ValueError(f"{item['form']}: withheld decision source pin differs from the database")
        groups = database.execute("""
            SELECT s.literal, o.occurrence_id, o.visible_form
            FROM occurrence o JOIN structure s ON s.id=o.structure_id
            WHERE o.structure_id=? AND o.occurrence_id IN (?, ?)
            ORDER BY o.occurrence_id
        """, (item["structure"], *item["sourceGroups"])).fetchall()
        expected = [(item["character"], group, item["form"]) for group in sorted(item["sourceGroups"])]
        if groups != expected:
            raise ValueError(f"{item['form']}: withheld decision no longer resolves to the recorded subject-local groups")
    return {
        "reviewer": decisions["reviewer"],
        "reviewedAt": decisions["reviewedAt"],
        "approvedLabels": decisions["approvedLabels"],
        "withheld": withheld,
    }


def inventory(database, baseline, decisions):
    data = baseline.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    pin = database.execute(
        "SELECT sha256 FROM source WHERE id IN (SELECT baseline_source_id FROM character)"
    ).fetchone()
    if pin is None or digest != pin[0]:
        raise ValueError("KANJIDIC2 archive differs from the database baseline")
    dictionary = ET.fromstring(gzip.decompress(data))
    joyo = set()
    glossed = set()
    for entry in dictionary.findall("character"):
        literal = entry.findtext("literal")
        if entry.findtext("misc/grade") in {"1", "2", "3", "4", "5", "6", "8"}:
            joyo.add(literal)
        if any(m.text and m.get("m_lang", "en") == "en"
               for m in entry.findall("reading_meaning/rmgroup/meaning")):
            glossed.add(literal)
    radicals = {r[0] for r in database.execute("SELECT literal FROM radical_name WHERE english_meaning != ''")}
    # Unify Kangxi radical code points only for the lookup test. Retain every displayed key.
    radicals.update(unicodedata.normalize("NFKC", c) for c in tuple(radicals) if len(c) == 1 and
                    0x2F00 <= ord(c) <= 0x2FD5)
    labels = {r[0] for r in database.execute("""
        SELECT DISTINCT subject_id FROM current_approved_claim
        WHERE kind='visual-name' AND subject_type='component' AND locale='en' AND target_language='ja'
    """)}
    named = collections.defaultdict(set)
    originals = collections.defaultdict(set)
    components = collections.defaultdict(set)
    unnamed = []
    named_occurrences = 0
    occurrences_with_labels = 0
    characters_with_labels = set()
    rows = database.execute("""
        SELECT s.literal, o.occurrence_id, o.component_id, o.parent_id, o.visible_form,
               json_extract(o.source_attributes_json,'$.original'), json_array_length(o.stroke_ids_json)
        FROM occurrence o JOIN structure s ON s.id=o.structure_id ORDER BY s.literal, o.occurrence_id
    """)
    for literal, occurrences in itertools.groupby(rows, key=lambda row: row[0]):
        if literal not in joyo:
            continue
        occurrences = list(occurrences)
        parent_ids = {row[3] for row in occurrences}
        for _, group, component, parent, form, original, strokes in occurrences:
            if parent is None:
                continue
            if form:
                named_occurrences += 1
                if component in labels:
                    occurrences_with_labels += 1
                    characters_with_labels.add(literal)
                named[form].add(literal)
                components[form].add(component)
                if original:
                    originals[form].add(original)
            elif group not in parent_ids:
                unnamed.append({"character": literal, "group": group, "strokes": strokes})
    uncovered = sorted(form for form in named if not ({form} | originals[form]) & (glossed | radicals))
    reviewed = sorted(form for form in named if components[form] & labels)
    return {
        "scope": "KANJIDIC2 grades 1–6 and 8; KanjiVG descendant groups; exact displayed keys",
        "baselineArchiveSHA256": digest,
        "componentLabelReview": reviewed_label_disposition(database, decisions),
        "joyo": len(joyo),
        "namedForms": len(named),
        "namedOccurrences": named_occurrences,
        "namedOccurrencesWithReviewedEnglishVisualLabel": occurrences_with_labels,
        "joyoCharactersWithReviewedEnglishVisualLabel": len(characters_with_labels),
        "formsWithReviewedEnglishVisualLabel": len(reviewed),
        "lookupGaps": uncovered,
        "formsWithoutReviewedEnglishVisualLabel": sorted(set(named) - set(reviewed)),
        "unnamedLeaves": len(unnamed),
        "unnamedMultistrokeLeaves": sum(row["strokes"] > 1 for row in unnamed),
        "unnamedLeafSelectors": unnamed,
    }


def learner_card_evidence(record):
    parts = record.get("components", [])
    meanings = []
    sounds = []
    changed_forms = []
    for part in parts:
        roles = part["roles"]
        meaning = (part.get("roleContent") or {}).get("Meaning") or {}
        label = (meaning.get("label") or "").strip()
        if "Meaning" in roles and label:
            meanings.append({"form": part["shape"], "group": part["id"], "label": label})
        if "Changed form" in roles and part.get("label"):
            changed_forms.append({"form": part["shape"], "group": part["id"], "label": part["label"]})
        sound = part.get("readingRelationship") or {}
        readings = sound.get("usefulReadings")
        if readings is None:
            readings = [sound["defaultReading"]] if sound.get("defaultReading") else []
        if "Sound" in roles and readings:
            sounds.append({"form": part["shape"], "group": part["id"], "readings": readings})
    lessons = [lesson for lesson in record.get("wholeCharacterLessons") or []
               if lesson["kind"] in {"picture", "formation"} and lesson.get("text")]
    takeaway = record.get("takeaway") or {}
    whole_lesson = bool(lessons or (takeaway.get("kind") in {"picture", "formation"} and takeaway.get("text")))
    history = record.get("reviewedHistory") or {}
    return {
        "meaningParts": meanings,
        "usefulSoundParts": sounds,
        "wholeCharacterLesson": whole_lesson,
        "fictionalMemoryAid": bool(record.get("memoryAid")),
        "reviewedHistory": history if history.get("text") else None,
        "historyLessons": [lesson["text"] for lesson in record.get("wholeCharacterLessons") or []
                           if lesson["kind"] == "history" and lesson.get("text")],
        "familyPreviews": [{"role": use["role"], "character": use["previewCharacter"], "clue": use["previewClue"]}
                           for use in record.get("usedAsComponent") or []
                           if use.get("previewCharacter") and use.get("previewClue")],
        "changedFormLabels": changed_forms,
        "formationReviewReasons": sorted({reason for item in record.get("formationEvidence") or []
                                          for reason in item.get("reasons") or []}),
    }


def displayed_origin_claims(record, claims):
    """Find this character's approved origin claims whose English text appears on the card."""
    lessons = [*(record.get("wholeCharacterLessons") or []), record.get("takeaway") or {}]
    origin_texts = {lesson["text"] for lesson in lessons
                    if lesson.get("kind") in {"picture", "formation", "history"} and lesson.get("text")}
    history = record.get("reviewedHistory") or {}
    return [claim_id for claim_id, text in claims if text in origin_texts or
            (history.get("claimID") == claim_id and history.get("text") == text)]


CARD_FEATURES = (
    "meaningParts", "usefulSoundParts", "wholeCharacterLesson", "fictionalMemoryAid",
    "reviewedHistory", "historyLessons", "familyPreviews", "changedFormLabels",
)
PRIORITY_DICTIONARY_GAPS = (
    "baselineJapaneseReading", "baselineEnglishGloss", "japaneseStructureDescription",
    "japaneseStructureIndexedComponent", "historicalPrintReference", "approvedReadingExample",
)
PRIORITY_CARD_GAPS = (
    "drawing", "drawnComponents", "componentLabel", "reviewedRadicalVisualName",
    "meaningParts", "usefulSoundParts", "displayedOriginClaims",
    "approvedFictionalMnemonicClaims", "cardVocabularyExample", "historicalFormOnCard",
)


def learner_inventory(database, *, all_entries=False, priority=False):
    """Count exact dictionary scalars, keeping explainer-only glyphs outside the denominator."""
    if priority and all_entries:
        raise ValueError("choose either the priority cohort or all dictionary characters")
    joyo_grades = {1, 2, 3, 4, 5, 6, 8}
    expanded = all_entries or priority
    priority_rows = {}
    if priority:
        if database.execute(
            "SELECT 1 FROM sqlite_schema WHERE name='learner_priority_character' AND type='table'"
        ).fetchone() is None:
            raise ValueError("this learner snapshot has no frozen priority cohort")
        priority_rows = {row[0]: row[1:] for row in database.execute("""
            SELECT scalar,cohort,cohort_position,kanjidic_grade,kanjidic_frequency_rank,
                   jiten_rank,jiten_source_line,jiten_reference_id FROM learner_priority_character
        """)}
        if not priority_rows:
            raise ValueError("learner priority cohort is empty")
    if expanded:
        example_characters = {row[0] for row in database.execute(
            "SELECT DISTINCT character_literal FROM approved_reading_example"
        )}
        objects = {row[0] for row in database.execute("""
            SELECT name FROM sqlite_schema WHERE name IN (
                'official_joyo_main_table_reading', 'historical_form_reference', 'approved_claim',
                'historical_catalogue_assignment', 'japanese_structure', 'japanese_ids_component', 'story'
            )
        """)}
        origins = collections.defaultdict(list)
        if "approved_claim" in objects:
            for literal, claim_id, text in database.execute("""
                SELECT subject_literal, id, text FROM approved_claim
                WHERE kind='historical-origin' AND subject_type='character'
                  AND target_language='ja' AND locale='en' ORDER BY subject_literal, id
            """):
                origins[literal].append((claim_id, text))
        official_example_scalars = set()
        if "official_joyo_main_table_reading" in objects:
            official_example_scalars = {row[0] for row in database.execute("""
                SELECT DISTINCT d.scalar
                FROM official_joyo_main_table_reading r
                JOIN kanjidic_glyph d ON d.scalar = unicode(r.character_literal)
                WHERE r.example_text IS NOT NULL
            """)}
        codh_reference_scalars = set()
        if "historical_form_reference" in objects:
            codh_reference_scalars = {row[0] for row in database.execute("""
                SELECT DISTINCT d.scalar
                FROM historical_form_reference r
                JOIN kanjidic_glyph d USING (scalar)
                WHERE r.work_id = 'TE00039'
            """)}
        catalogue_reference_scalars = set()
        if "historical_catalogue_assignment" in objects:
            catalogue_reference_scalars = {row[0] for row in database.execute("""
                SELECT DISTINCT a.scalar FROM historical_catalogue_assignment a
                JOIN kanjidic_glyph d USING (scalar)
            """)}
        historical_print_scalars = codh_reference_scalars | catalogue_reference_scalars
        structure_status = {}
        if "japanese_structure" in objects:
            structure_status = dict(database.execute("SELECT scalar,status FROM japanese_structure"))
        indexed_components = set()
        if "japanese_ids_component" in objects:
            indexed_components = {scalar for scalar, in database.execute(
                "SELECT DISTINCT scalar FROM japanese_ids_component"
            )}
        approved_stories = collections.defaultdict(list)
        if {"approved_claim", "story"} <= objects:
            for literal, claim_id, text in database.execute("""
                SELECT c.subject_literal,c.id,c.text FROM approved_claim c JOIN story s ON s.claim_id=c.id
                WHERE c.kind='mnemonic' AND c.subject_type='character'
                  AND c.target_language='ja' AND c.locale='en' AND s.fictional=1
                ORDER BY c.subject_literal,c.id
            """):
                approved_stories[literal].append((claim_id, text))
    cohort_totals = {}
    drawings_outside_dictionary = 0
    entries = {}
    for scalar, payload in database.execute("SELECT scalar,payload FROM kanjidic_glyph"):
        glyph = json.loads(zlib.decompress(payload, -15))
        misc = glyph["misc"]
        if all_entries or (scalar in priority_rows if priority else misc.get("grade") in joyo_grades):
            entries[scalar] = {"character": glyph["literal"], "grade": misc.get("grade"),
                               "frequencyRank": misc.get("frequency"), "explainer": None}
            if priority:
                cohort, position, grade, frequency, rank, line, reference = priority_rows[scalar]
                if (grade, frequency) != (misc.get("grade"), misc.get("frequency")):
                    raise ValueError(f"learner priority grade or KANJIDIC2 rank differs at U+{scalar:04X}")
                entries[scalar]["priority"] = {
                    "cohort": cohort, "position": position, "jitenRank": rank,
                    "jitenSourceLine": line, "jitenReferenceID": reference,
                }
            if expanded:
                rm = glyph.get("readingMeaning") or {}
                groups = rm.get("groups", [])
                features = {
                    "baselineJapaneseReading": bool(rm.get("nanori") or any(
                        r["type"] in {"ja_on", "ja_kun"} and r["value"]
                        for group in groups for r in group["readings"])),
                    "baselineEnglishGloss": any(m["lang"] == "en" and m["value"]
                                                for group in groups for m in group["meanings"]),
                    "classicalRadical": any(r["type"] == "classical" for r in glyph.get("radicals", [])),
                    "approvedReadingExample": glyph["literal"] in example_characters,
                    "officialJoyoMainTableExample": scalar in official_example_scalars,
                    "codhSealScriptReference": scalar in codh_reference_scalars,
                    "codhAdditionalSealScriptReference": scalar in catalogue_reference_scalars,
                    "historicalPrintReference": scalar in historical_print_scalars,
                }
                if "japanese_structure" in objects or priority:
                    status = structure_status.get(scalar, "unavailable")
                    features.update({
                        "japaneseStructureDescription": status in {"complete", "partial"},
                        "japaneseStructureComplete": status == "complete",
                        "japaneseStructurePartial": status == "partial",
                        "japaneseStructureIndexedComponent": scalar in indexed_components,
                    })
                    entries[scalar]["japaneseStructureStatus"] = status
                entries[scalar]["dictionaryFeatures"] = features
    if priority and entries.keys() != priority_rows.keys():
        raise ValueError("learner priority cohort contains characters outside KANJIDIC2")
    locations = database.execute("""
        SELECT block_id,scalar,byte_offset,byte_length FROM explainer_glyph ORDER BY block_id,byte_offset
    """)
    for block_id, group in itertools.groupby(locations, key=lambda row: row[0]):
        rows = list(group)
        selected = [row for row in rows if row[1] in entries]
        if all_entries:
            drawings_outside_dictionary += len(rows) - len(selected)
        if selected:
            compressed, = database.execute("SELECT payload FROM explainer_block WHERE id=?", (block_id,)).fetchone()
            block = zlib.decompress(compressed, -15)
            for _, scalar, offset, length in selected:
                record = json.loads(block[offset:offset + length])
                if record["character"] != entries[scalar]["character"]:
                    raise ValueError(f"learner glyph mismatch at U+{scalar:04X}")
                evidence = learner_card_evidence(record)
                entries[scalar]["explainer"] = evidence
                if expanded:
                    parts = record.get("components", [])
                    example = record.get("example") or {}
                    evidence.update({
                        "drawing": bool(record.get("strokes")),
                        "drawnComponents": bool(parts),
                        "componentLabel": any(part.get("label") for part in parts),
                        "reviewedRadicalVisualName": any(part.get("visualNameClaim") for part in parts),
                        "cardVocabularyExample": bool(example.get("word") and example.get("reading")),
                        "historicalFormOnCard": bool(record.get("historicalForms")),
                        "displayedOriginClaims": displayed_origin_claims(record, origins.get(record["character"], ())),
                    })
                    if priority:
                        evidence["approvedFictionalMnemonicClaims"] = [
                            claim_id for claim_id, text in approved_stories.get(record["character"], ())
                            if record.get("memoryAid") == text
                        ]
    if priority:
        ordered = sorted(entries.values(), key=lambda entry: (
            entry["priority"]["cohort"] != "joyo", entry["priority"]["position"]
        ))
    else:
        ordered = sorted(entries.values(), key=lambda entry: (
            entry["frequencyRank"] is None, entry["frequencyRank"] or 0, ord(entry["character"])
        ))
    if expanded:
        card_features = (*CARD_FEATURES, "drawing", "drawnComponents", "componentLabel",
                         "reviewedRadicalVisualName", "cardVocabularyExample", "historicalFormOnCard",
                         "displayedOriginClaims")
        if priority:
            card_features += ("approvedFictionalMnemonicClaims",)
        for entry in ordered:
            dictionary = entry["dictionaryFeatures"]
            evidence = entry["explainer"] or {}
            if priority:
                cohorts = ("priority", entry["priority"]["cohort"])
                gaps = [key for key in PRIORITY_DICTIONARY_GAPS if not dictionary.get(key)]
                gaps.extend(key for key in PRIORITY_CARD_GAPS if not evidence.get(key))
                entry["gaps"] = gaps
            else:
                grade = entry["grade"]
                grade_cohort = f"grade-{grade}" if grade is not None else "ungraded"
                frequency = entry["frequencyRank"]
                cohorts = ["all", "joyo" if grade in joyo_grades else "outside-joyo", grade_cohort]
                if frequency is not None:
                    cohorts.extend(f"frequency-top-{limit}" for limit in (100, 500) if 1 <= frequency <= limit)
            for key in cohorts:
                summary = cohort_totals.setdefault(key, collections.Counter())
                summary["characters"] += 1
                for field, value in dictionary.items():
                    summary[field] += int(bool(value))
                for field in card_features:
                    summary[field] += int(bool(evidence.get(field)))
                summary["withoutLegacyCardFeatures"] += int(not any(evidence.get(f) for f in CARD_FEATURES))
        if priority:
            freq_count = cohort_totals.get("frequent-non-joyo", {}).get("characters", 0)
            return {"scope": f"Packaged Jōyō and {freq_count:,} frequent non-Jōyō KANJIDIC2 scalars",
                    "cohorts": cohort_totals, "characters": ordered}
        return {"scope": "All exact scalars in the packaged KANJIDIC2 baseline",
                "cohorts": cohort_totals, "explainerGlyphsOutsideDictionary": drawings_outside_dictionary,
                "characters": ordered}
    counts = dict.fromkeys(CARD_FEATURES, 0)
    without_features = 0
    for entry in ordered:
        evidence = entry["explainer"] or {}
        present = [field for field in CARD_FEATURES if evidence.get(field)]
        if not present:
            without_features += 1
        for field in present:
            counts[field] += 1
    return {"scope": "Packaged Jōyō evidence, ordered by KANJIDIC2 frequency rank when present",
            "characterCount": len(ordered), "charactersWithFeature": counts,
            "charactersWithoutReportedFeatures": without_features, "characters": ordered}


def inventory_database(database_path, baseline, decisions):
    with closing(sqlite3.connect(database_path.as_uri() + "?mode=ro", uri=True)) as database:
        return inventory(database, baseline, decisions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("kanjidic2_gz", type=Path, nargs="?")
    parser.add_argument("--learner", action="store_true",
                        help="audit a packaged learner SQLite and print JSON to stdout")
    parser.add_argument("--review-decisions", type=Path, default=Path("data/coverage/component-label-review.json"))
    parser.add_argument("--output", type=Path, default=Path("data/coverage/component-inventory.json"))
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--all-dictionary", action="store_true",
                       help="with --learner, include all KANJIDIC2 grades and ungraded characters")
    scope.add_argument("--priority-cohort", action="store_true",
                       help="with --learner, audit the frozen Jōyō and frequent non-Jōyō priority characters")
    parser.add_argument("--summary-only", action="store_true",
                        help="with --learner, omit individual character records")
    args = parser.parse_args()
    if (args.all_dictionary or args.priority_cohort or args.summary_only) and not args.learner:
        parser.error("--all-dictionary, --priority-cohort and --summary-only require --learner")
    if args.learner:
        if args.kanjidic2_gz is not None:
            parser.error("--learner uses the baseline inside the packaged SQLite")
        path = args.database.resolve(strict=True)
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
            try:
                report = learner_inventory(connection, all_entries=args.all_dictionary, priority=args.priority_cohort)
            except ValueError as exc:
                parser.error(str(exc))
            if args.summary_only:
                report.pop("characters")
            print(json.dumps(report, ensure_ascii=False, indent=2))
        raise SystemExit(0)
    if args.kanjidic2_gz is None:
        parser.error("the research-database audit requires kanjidic2_gz")
    root = Path(__file__).resolve(strict=True).parents[1]
    review_path = args.review_decisions if args.review_decisions.is_absolute() else root / args.review_decisions
    for path in (args.database, args.kanjidic2_gz, review_path):
        if path.is_symlink() or not path.is_file():
            raise SystemExit(f"database and pinned baseline must be regular non-symlink files: {path}")
    database = args.database.resolve(strict=True)
    baseline = args.kanjidic2_gz.resolve(strict=True)
    output = args.output if args.output.is_absolute() else root / args.output
    if output.is_symlink() or output.parent.resolve(strict=True) != (root / "data/coverage").resolve(strict=True):
        raise SystemExit("inventory output must be a non-symlink file directly under data/coverage")
    decisions = json.loads(review_path.resolve(strict=True).read_text())
    result = inventory_database(database, baseline, decisions)
    encoded = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, temporary = tempfile.mkstemp(prefix=".component-inventory-", dir=output.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, output)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise
    print(f"wrote {output.relative_to(root)} sha256={hashlib.sha256(encoded).hexdigest()}")
