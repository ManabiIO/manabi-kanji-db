"""Explain missing aligned examples. Report independent whole-word coverage separately."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sqlite3

from kanjidb import learner_vocabulary as v
from scripts.build_card_vocabulary import card_records
from scripts.build_compound_reading_usage import FACTS_SHA256, RANK_LIMIT, RANKS, current_pairs, current_senses
from scripts.build_nonjoyo_vocabulary import load_inputs


STAGES = ("noPair", "noUniqueSpan", "noDictionaryMatch", "lessonConflict",
          "noModernPair", "outsideRankLimit", "needsReview")


def gaps(conn):
    """Use the actual displayed examples, including all inherited slots."""
    priority = {chr(scalar): cohort for scalar, cohort in conn.execute("""
        SELECT scalar,cohort FROM learner_priority_character
        WHERE (cohort='joyo' AND cohort_position BETWEEN 1 AND 2136)
           OR (cohort='frequent-non-joyo' AND cohort_position BETWEEN 1 AND 1000)
    """)}
    if Counter(priority.values()) != {"joyo": 2136, "frequent-non-joyo": 1000}:
        raise ValueError("incomplete learner priority cohorts")
    empty = {}
    for c, card in card_records(conn, set()):
        cohort = priority.pop(c, None)
        if cohort is not None and card.get("example") is None:
            empty[c] = cohort, card
    if priority:
        raise ValueError(f"missing priority cards: {sorted(priority)}")
    return empty


def aligned_candidates(conn, empty, pairs):
    """Keep all eligible alignments until the dictionary has checked each sense."""
    readings = defaultdict(set)
    for scalar, kind, reading in conn.execute("""
        SELECT scalar,kind,reading FROM kanjidic_reading WHERE kind IN ('ja_on','ja_kun')
    """):
        if chr(scalar) in empty:
            readings[chr(scalar)].add((kind, reading))
    progress = dict.fromkeys(empty, 0)
    candidates = defaultdict(list)
    targets = set(progress)
    for number, row in enumerate(pairs, 1):
        word, kana = row["surface"], row["reading"]
        for c in sorted(targets.intersection(word)):
            progress[c] = max(progress[c], 1)
            segments = row["segments"]
            if word.count(c) != 1 or row["alignmentStatus"] != "unique" or not segments:
                continue
            spans = [rt for form, rt in segments if form == c]
            if (len(spans) != 1 or not spans[0] or not re.fullmatch("[ぁ-ゖ]+", kana)
                    or "".join(form for form, _ in segments) != word
                    or "".join(part for _, part in segments) != kana
                    or any(not form or not part or (re.search("[ぁ-ゖ]", form) and form != part)
                           for form, part in segments)):
                continue
            rt = spans[0]
            progress[c] = max(progress[c], 2)
            suffix = word.partition(c)[2]
            possible = [("ja_on", v.katakana(rt)), ("ja_kun", rt)]
            if suffix and all("ぁ" <= ch <= "ゖ" for ch in suffix):
                possible.append(("ja_kun", rt + "." + suffix))
            indexed = next((value for key, value in possible if (key, value) in readings[c]), None)
            if indexed is None:
                continue
            progress[c] = max(progress[c], 3)
            _, card = empty[c]
            sound = not (v.available_for_general_example(card) or v.meaning_only(card))
            item = dict(word=word, reading=kana, targetReading=rt, soundLesson=sound)
            try:
                v.example(card, item)
            except ValueError:
                continue
            progress[c] = max(progress[c], 4)
            ranks = [row[k] for k in RANKS if row[k] and row[k] > 0]
            item.update(dictionaryReading=indexed, factRow=number, bestRank=min(ranks, default=None))
            candidates[word, kana].append((c, item))

    return progress, candidates


def sense_locators(conn, empty, pairs, xml):
    """Keep exact alternative senses, including lower-ranked words and later entries."""
    _, candidates = aligned_candidates(conn, empty, pairs)
    by_character = defaultdict(list)
    for pair, (entry, sense) in current_senses(xml, candidates):
        for c, item in candidates[pair]:
            rank = item["bestRank"]
            if rank is not None and rank <= RANK_LIMIT:
                by_character[c].append((rank, item["factRow"], int(entry), sense))
    return {c: [list(row[1:]) for row in sorted(rows)] for c, rows in sorted(by_character.items())}


def pattern_locators(conn, empty, pairs, xml):
    """Screen alternatives on disposable copies. Leave the approved examples untouched."""
    alternatives = {}
    cards = {}
    for c, (cohort, original) in empty.items():
        if len(v.default_sounds(original)) != 1:
            continue
        card = deepcopy(original)
        for relationship in v.sound_relationships(card):
            default = relationship.get("defaultReading")
            useful = relationship.get("usefulExamples") or []
            if not default or not useful:
                continue
            for example in (relationship.get("readingPattern") or {}).get("examples") or []:
                word, reading = example["surface"], example["reading"]
                rt, rank, pos = example["alignedReading"], example["rank"], example["position"]
                if (example["character"] != c or type(pos) is not int or not 0 <= pos < len(word)
                        or word[pos] != c or type(rank) is not int or not 0 < rank <= RANK_LIMIT
                        or v.katakana(rt) != default
                        or any((r["word"], r["reading"]) == (word, reading) for r in useful)):
                    continue
                alternatives[c, word, reading] = rank
                useful.append(dict(word=word, reading=reading, kanjiReading=rt))
                cards[c] = cohort, card
    _, candidates = aligned_candidates(conn, cards, pairs)
    matched = defaultdict(list)
    for pair, rows in candidates.items():
        for c, item in rows:
            rank = alternatives.get((c, *pair))
            if (rank and pairs[item["factRow"] - 1]["globalRank"] == rank
                    and item["dictionaryReading"] == v.katakana(item["targetReading"])):
                matched[pair].append((c, item["factRow"]))
    locators = defaultdict(list)
    for pair, (entry, sense) in current_senses(xml, matched):
        for c, number in matched[pair]:
            locators[c].append([number, int(entry), sense])
    return {c: sorted(rows) for c, rows in sorted(locators.items())}


def screen(conn, empty, pairs, xml):
    """Assign each character the furthest stage reached by any of its pairs."""
    progress, candidates = aligned_candidates(conn, empty, pairs)
    matched = defaultdict(list)
    for pair, (entry, sense) in current_pairs(xml, candidates, with_locators=True).items():
        for c, item in candidates[pair]:
            ranked = item["bestRank"] is not None and item["bestRank"] <= RANK_LIMIT
            progress[c] = max(progress[c], 6 if ranked else 5)
            matched[c].append(item | {"entryID": int(entry), "firstApplicableSense": sense})

    result = {}
    for c, stage in sorted(progress.items()):
        row = {"cohort": empty[c][0], "reason": STAGES[stage]}
        if matched[c]:
            row["matches"] = len(matched[c])
            row["firstByRank"] = min(matched[c], key=lambda x: (
                x["bestRank"] or float("inf"), x["word"], x["reading"], x["factRow"]))
        result[c] = row
    return result


def generate(database, facts, audit, *, senses=False, patterns=False):
    refs, pairs, xml = load_inputs(facts, audit, v.PRIORITY_JMDICT)
    uri = database.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.execute("PRAGMA trusted_schema=OFF")
        sources = {key: refs[key]["snapshotHash"] for key in v.PRIORITY_SOURCES}
        v.check_sources(conn, {"sources": sources})
        if patterns:
            return pattern_locators(conn, gaps(conn), pairs, xml)
        if senses:
            return sense_locators(conn, gaps(conn), pairs, xml)
        rows = screen(conn, gaps(conn), pairs, xml)
        contexts = {}
        if conn.execute("SELECT 1 FROM sqlite_schema WHERE name='word_context' AND type='table'").fetchone():
            contexts = {chr(scalar): kind for scalar, kind in conn.execute("SELECT scalar,kind FROM word_context")}
            if contexts.keys() - rows.keys():
                raise ValueError("word context overlaps an aligned example or exceeds priority scope")
        for c, row in rows.items():
            if c in contexts:
                row["contextKind"] = contexts[c]
            if row["reason"] == "needsReview":
                row["binding"] = v.scene_binding(conn, c)
    with database.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return dict(status="intake", learnerSHA256=digest, normalizedFactsSHA256=FACTS_SHA256,
                sources=sources, rankLimit=RANK_LIMIT, gaps=len(rows),
                contextCounts=dict(sorted(Counter(contexts.values()).items())), withoutEither=len(rows) - len(contexts),
                counts={group: dict(Counter(r["reason"] for r in rows.values() if r["cohort"] == group))
                        for group in ("joyo", "frequent-non-joyo")}, characters=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("learner", "facts", "audit"):
        parser.add_argument(name, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--patterns", action="store_true", help="screen alternate sound examples for editorial review")
    mode.add_argument("--senses", action="store_true",
                        help="output all ranked [fact row, entry ID, one-based sense] choices")
    args = parser.parse_args()
    print(json.dumps(generate(args.learner, args.facts, args.audit, senses=args.senses, patterns=args.patterns),
                     ensure_ascii=False, indent=2))
