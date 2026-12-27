"""Screen all English kanji stories and their examples, including cards with no draft.

Run after validation and learner qualification. Output describes editorial checks,
not approvals. Keep the per-card dictionary data local to the review.
"""
import argparse
from collections import Counter
from contextlib import closing
import gzip
import hashlib
import json
import re
from pathlib import Path
import sqlite3
from zipfile import ZipFile

from kanjidb import learner_vocabulary
from kanjidb.validation import repeated_fragments
from scripts.audit_mnemonic_cues import audit, contrast_claims, proposed_card
from scripts.build_card_vocabulary import INPUTS, card_records, check_sources, reading_offset
from scripts.build_compound_reading_usage import current_pairs
from scripts.import_story_seed import KANJIDIC_SHA256, kanjidic_senses, source_selector


ROOT = Path(__file__).resolve().parents[1]
EDITION = "kanjidic2-selected-meanings-2026-332"


def word_key(item):
    return item["word"], item["reading"]


def check_sound_example(c, readings, row):
    """Check the target character's own span, even in inherited whole words."""
    spans = [part.get("rt") for part in row["furigana"] if part["ruby"] == c]
    if (len(spans) != 1 or not spans[0]
            or learner_vocabulary.katakana(spans[0]) not in readings):
        raise ValueError(f"example for {c} does not demonstrate {sorted(readings)}")


def priority_word(item):
    return any(item.get(key) for key in (
        "priorityAddition", "tableAddition", "patternAddition", "sceneAddition", "revisitedAddition"))


def lexical_checks(conn, directory, examples, sound_readings):
    """Verify all pairs. Only project character offsets where the asset pins one."""
    check_sources(conn, directory)
    manifest = json.loads(conn.execute("SELECT data FROM asset WHERE name='manifest.json'").fetchone()[0])
    selected = learner_vocabulary.verification_inputs(conn, manifest)
    if not selected or not selected.keys() <= examples.keys():
        raise ValueError("missing card examples")
    pairs = {word_key(item) for item in examples.values()}
    preferred, december = {}, {}
    december_refs = set()
    for c, item in selected.items():
        pair = word_key(item)
        locator = str(item["entryID"]), item["sense"]
        locators = preferred
        if priority_word(item):
            locators = december
            december_refs.add(learner_vocabulary.PRIORITY_JMDICT)
        elif item.get("cohort") == "frequent-non-joyo" or "previous" in item:
            locators = december
            december_refs.add(learner_vocabulary.RECALL_JMDICT if "previous" in item
                              else learner_vocabulary.NONJOYO_JMDICT)
        if word_key(examples[c]) != pair or locators.setdefault(pair, locator) != locator:
            raise ValueError(f"inconsistent example for {c}")
    with gzip.open(directory / INPUTS["compound-jmdict-permitted-pairs"]) as xml:
        allowed = current_pairs(xml, pairs, with_locators=True, preferred_senses=preferred)
    if allowed.keys() != pairs:
        raise ValueError(f"unattested example or sense: {sorted(pairs - allowed.keys())}")
    if december:
        # The October facts establish permitted pairs. Sense numbering belongs to December.
        path = directory / "JMdict_e-2026-12-25.gz"
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        learner_vocabulary.check_sources(conn, {"sources": dict.fromkeys(december_refs, digest)})
        with gzip.open(path) as xml:
            admitted = current_pairs(xml, december, with_locators=True, preferred_senses=december)
        if admitted != december:
            missing = december.keys() - admitted.keys()
            item = next(it for it in selected.values() if word_key(it) in missing)
            kind = "recall" if "previous" in item else "non-Jōyō"
            if priority_word(item):
                kind = "priority"
            raise ValueError(f"unattested {kind} sense: {sorted(missing)}")

    aligned = {}
    with ZipFile(directory / INPUTS["compound-furigana-alignments"]) as archive:
        for index, row in enumerate(json.loads(archive.read("JmdictFurigana.json").decode("utf-8-sig")), 1):
            pair = row["text"], row["reading"]
            if pair not in pairs:
                continue
            check_row(row, pair)
            if pair in aligned:
                raise ValueError(f"ambiguous furigana for {pair}")
            aligned[pair] = (index, row)
    if pairs != aligned.keys():
        raise ValueError(f"missing furigana: {sorted(pairs - aligned.keys())}")
    for c, item in selected.items():
        index, row = aligned[word_key(item)]
        # Selections with a factRow pin normalized rows instead of raw archive offsets.
        if priority_word(item):
            segments = [[part["ruby"], part.get("rt") or part["ruby"]] for part in row["furigana"]]
            if segments != item["segments"]:
                raise ValueError(f"incorrect priority spans for {c}")
        if "previous" in item:
            actual = [(part["ruby"], part.get("rt")) for part in row["furigana"]]
            if actual != list(zip(item["word"], item["wordReadings"], strict=True)):
                raise ValueError(f"incorrect recall spans for {c}")
        if (("factRow" not in item and index != item["furiganaRow"])
                or reading_offset(row, c, item["targetReading"]) != item["readingOffset"]):
            raise ValueError(f"incorrect furigana for {c}")
    for c, readings in sound_readings.items():
        _, row = aligned[word_key(examples[c])]
        check_sound_example(c, readings, row)
    return selected


def check_row(row, pair):
    spans = row["furigana"]
    if ("".join(s["ruby"] for s in spans), "".join(s.get("rt") or s["ruby"] for s in spans)) != pair:
        raise ValueError(f"furigana does not reconstruct {pair}")


def split_count_warnings(story, bindings):
    """Flag explicit multiples of a single split shape for editorial review.

    KanjiVG can interleave one shape with other strokes (犬 in 嗅). Its
    parts share an element and number even across parents. Separate whole
    occurrences, e.g. 木 in 林, remain independent.
    """
    forms = {}
    for attributes, label in bindings:
        forms.setdefault(attributes["element"], []).append((attributes, label))
    warnings = []
    for form, rows in forms.items():
        if (len(rows) < 2 or not all(a.get("part") for a, _ in rows)
                or len({a.get("number") for a, _ in rows}) != 1):
            continue
        for label in sorted({s for _, s in rows}):
            # Exclude modifiers, numbers and the verb “go”. In 齎 it is the chests that
            # are counted in “two chests filled alike”.
            if label in {"alike", "both", "two", "three", "equal", "go"}:
                continue
            cue = re.escape(label)
            counted = r"\b(?:two|three|twin|second|another|pair of)\s+(?:\w+\s+){0,2}" + cue + r"(?:s|es)?\b"
            # A spatial relation between two indefinite copies of the exact
            # cue also introduces separate objects: "an open crate atop an open crate".
            copy = rf"\b(?:a|an|one)\s+{cue}\b"
            relation = r"(?:above|atop|below|beneath|beside|inside|next to|on(?: top of)?|over|under|within)"
            # A pair of explicit positions or distinct indefinite objects can
            # also double a shape without a numeral (e.g. one split 隹 in 雀).
            contrast = (
                rf"\b(?:left|outer|upper|top)\s+{cue}\b[^.!?]*"
                rf"\b(?:right|inner|lower|base)\s+{cue}\b"
            )
            distinct = (
                rf"\b(?:one|a|an)\s+(?:\w+\s+)?{cue}\b"
                rf"[^.!?]*?\b(?:and|opposite|crosses|beside)\s+(?:an?|one)\s+(?:\w+\s+)?{cue}\b"
            )
            sequence = rf"\b{cue}\s+(?:after|meets|to)\s+{cue}\b"
            if any(re.search(pattern, story, re.I) for pattern in (
                    counted, rf"{copy}\s+{relation}\s+{copy}", contrast, distinct, sequence)):
                warnings.append((form, label))
    return warnings


def scene_length(story, groups):
    """Count visible objects for the prose guide, coalescing split parts only."""
    objects = set()
    for group in groups:
        attrs = group["attributes"]
        if attrs.get("part"):
            objects.add((attrs["element"], attrs.get("number")))
        else:
            objects.add(group["id"])
    count = len(objects)
    # The guide gives no target range for scenes with more than four cues.
    limit = 14 if count <= 2 else 18 if count <= 4 else None
    return dict(words=len(story.split()), objects=count, suggestedMaximum=limit)


def check_scene(card, drawing, seen):
    c = card["character"]
    normalized = " ".join(card["story"].casefold().split())
    if not normalized or c in card["story"] or normalized in seen:
        raise ValueError(f"empty, repeated or answer-revealing scene for {c}")
    seen.add(normalized)
    groups = {g["id"]: g for g in drawing["groups"]}
    bound_ids = {cue["group"] for cue in card["cues"]}
    card["splitCountWarnings"] = split_count_warnings(card["story"], (
        (groups[cue["group"]]["attributes"], cue["label"]) for cue in card["cues"]
    ))
    bound = set()
    bound_forms = []
    for cue in card["cues"]:
        g = groups[cue["group"]]
        attrs = g["attributes"]
        if attrs.get("element") != cue["form"] or not g["strokes"]:
            raise ValueError(f"wrong or split group for {c}")
        if attrs.get("part"):
            siblings = [
                other["id"]
                for other in drawing["groups"]
                if other["attributes"].get("element") == attrs.get("element")
                and other["attributes"].get("number") == attrs.get("number")
                and other["attributes"].get("part")
            ]
            if len(siblings) < 2 or not set(siblings) <= bound_ids:
                raise ValueError(f"wrong or split group for {c}")
        if bound.intersection(g["strokes"]):
            raise ValueError(f"overlapping groups for {c}")
        bound.update(g["strokes"])
        bound_forms.append((cue["form"], attrs, len(g["strokes"])))
    fragments = repeated_fragments(bound_forms)
    if fragments:
        raise ValueError(f"partial stroke counted as a repeated component in {c}: {fragments}")
    if not bound or len(bound) != card["boundStrokes"]:
        raise ValueError(f"inconsistent coverage for {c}")
    card["length"] = scene_length(card["story"], (groups[key] for key in bound_ids))


def target_info(c, reference, selector, sources, senses):
    source, digest = sources[reference]
    result = dict(reference=reference, selector=selector, source=source)
    if source == EDITION:
        if digest != KANJIDIC_SHA256:
            raise ValueError(f"wrong dictionary edition for {c}")
        matches = [text for group in senses[c] for g, m, text in group
                   if source_selector(c, g, m) == selector]
        if len(matches) != 1:
            raise ValueError(f"missing or ambiguous meaning for {c}")
        result["meaning"] = matches[0]
    return result


# A visual nickname can differ from a meaning (tree / wood). Flag only
# reviewed sense conflicts on the very same group. An original form in
# KanjiVG alone does not establish the role of a particular occurrence.
def meaning_conflicts(card):
    conflicts = {("王", "king"): "jade", ("頁", "page"): "head"}
    for cue in card["cues"]:
        expected = conflicts.get((cue["form"], cue["label"].casefold()))
        if expected and expected in re.split(r"\s*[,;]\s*", cue.get("meaningLabel", "").casefold()):
            yield dict(character=card["character"], group=cue["group"],
                       cue=cue["label"], meaning=cue["meaningLabel"])


def summarize(cards):
    sparse = [r["character"] for r in cards if 4 * r["boundStrokes"] < r["totalStrokes"]]
    lengths = [r["length"] for r in cards if "length" in r]
    return dict(stories=len(cards), cues=sum(len(r["cues"]) for r in cards),
                aboveSuggestedMaximum=sum(row["suggestedMaximum"] is not None
                                          and row["words"] > row["suggestedMaximum"] for row in lengths),
                over24Words=sorted(r["character"] for r in cards if len(r["story"].split()) > 24),
                withMatchingGroupMeaning=sum("meaningLabel" in i for r in cards for i in r["cues"]),
                meaningConflicts=[item for card in cards for item in meaning_conflicts(card)],
                distinctLabels=len({i["labelClaim"] for r in cards for i in r["cues"]}),
                boundStrokes=sum(r["boundStrokes"] for r in cards),
                totalStrokes=sum(r["totalStrokes"] for r in cards),
                belowQuarter=sorted(sparse),
                splitCountWarnings=sorted(r["character"] for r in cards if r.get("splitCountWarnings")),
                targetSources=dict(sorted(Counter(r["target"]["source"] for r in cards).items())))


def screen(conn, directory):
    before = {r["character"]: r for r in audit(conn)["characters"]}
    try:
        claims, labels = contrast_claims(conn)
    except ValueError as exc:
        if "no contrast candidates" not in str(exc):
            raise
        claims, labels = {}, {}
    if not claims.keys() <= before.keys():
        raise ValueError("candidate lacks an approved counterpart")
    sources = {ref: (source, digest) for ref, source, digest in
               conn.execute("SELECT id,source_id,snapshot_hash FROM reference")}
    targets = {c: (reference, selector) for c, reference, selector in conn.execute("""
        SELECT a.subject_literal,s.target_reference_id,s.target_selector
        FROM story s JOIN approved_claim a ON a.id=s.claim_id
        WHERE a.subject_type='character' AND a.locale='en' AND a.target_language='ja'
    """)}
    path = ROOT / "sources/kanjidic2-2026-332.xml.gz"
    if hashlib.sha256(path.read_bytes()).hexdigest() != KANJIDIC_SHA256:
        raise ValueError("unexpected KANJIDIC2 archive")
    senses = kanjidic_senses(path)
    after, examples, sound_readings = {}, {}, {}
    seen_before, seen_after = set(), set()
    for c, drawing in card_records(conn, set()):
        if drawing.get("example"):
            examples[c] = drawing["example"]
            defaults = learner_vocabulary.default_sounds(drawing)
            if defaults:
                sound_readings[c] = defaults
        if c not in before:
            continue
        current = before[c]
        current["target"] = target_info(c, *targets[c], sources, senses)
        check_scene(current, drawing, seen_before)
        if c in claims:
            story = claims[c]["story"]
            draft = proposed_card(drawing, claims[c], labels)
            draft["target"] = target_info(c, story["targetReference"], story["targetSelector"], sources, senses)
            after[c] = draft
        else:
            after[c] = current
        check_scene(after[c], drawing, seen_after)

    if after.keys() != before.keys() or not examples.keys() <= before.keys():
        raise ValueError("story and example populations do not match")
    selected = lexical_checks(conn, directory, examples, sound_readings)
    contexts = {}
    if conn.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='word_context'").fetchone():
        contexts = {chr(k): dict(kind=kind, word=w, reading=r, gloss=g, usage=json.loads(tags))
                    for k, kind, w, r, g, tags in conn.execute(
                        "SELECT scalar,kind,word,reading,gloss,usage_json FROM word_context")}
        if not contexts.keys() <= before.keys() - examples.keys():
            raise ValueError("recognition context overlaps an example or has no story")
    records = []
    for c in sorted(before):
        record = dict(character=c, approved=before[c], example=examples.get(c))
        if c in contexts:
            record["wordContext"] = contexts[c]
        if c in claims:
            record["pending"] = after[c]
        if c in selected:
            record["evidence"] = selected[c]
        records.append(record)
    return dict(approved=summarize(before.values()), withCandidates=summarize(after.values()),
                recognitionContexts=dict(sorted(Counter(x["kind"] for x in contexts.values()).items())),
                replacements=len(claims), examples=len(examples), pinnedSenses=len(selected),
                wholeWordOnly=len(examples) - len(selected), soundExamples=len(sound_readings),
                distinctPairs=len({word_key(e) for e in examples.values()}), characters=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("directory", type=Path, help="pinned lexical archives")
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as conn:
        result = screen(conn, args.directory)
    if args.summary_only:
        result.pop("characters")
    print(json.dumps(result, ensure_ascii=False, indent=2))
