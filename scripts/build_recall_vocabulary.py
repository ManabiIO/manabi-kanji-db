"""Reproduce the reviewed substitutions using the same archives as non-Jōyō words."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from kanjidb import learner_vocabulary as vocabulary
from scripts.build_compound_reading_usage import FACTS_SHA256, RANK_LIMIT, current_pairs
from scripts.build_nonjoyo_vocabulary import load_inputs

# Prior card, replacement, December JMdict entry and sense, optional sound occurrence.
CHOICES = {
    "採": (("採用", "さいよう"), ("採取", "さいしゅ"), 1294800, 1, ("kvg:063a1-g2", "采")),
    "果": (("果たす", "はたす"), ("果実", "かじつ"), 1192940, 1, None),
    "極": (("積極的", "せっきょくてき"), ("極端", "きょくたん"), 1240380, 1, ("kvg:06975-g2", "亟")),
    "沢": (("光沢", "こうたく"), ("沢", "さわ"), 1415850, 2, None),
    "福": (("幸福", "こうふく"), ("祝福", "しゅくふく"), 1337520, 1, ("kvg:0798f-g2", "畐")),
    "薄": (("軽薄", "けいはく"), ("希薄", "きはく"), 1591380, 1, ("kvg:08584-g2", "溥")),
    "魔": (("邪魔", "じゃま"), ("悪魔", "あくま"), 1152510, 1, ("kvg:09b54-g1", "麻")),
}


def select(conn, facts, xml, choices):
    requested = {pair: c for c, (_, pair, *_) in choices.items()}
    preferred = {pair: (str(entry), sense) for _, pair, entry, sense, _ in choices.values()}
    if current_pairs(xml, preferred, with_locators=True, preferred_senses=preferred) != preferred:
        raise ValueError("unavailable recall spelling, reading or sense")
    result = {}
    for i, row in enumerate(facts, 1):
        pair = row["surface"], row["reading"]
        if pair not in requested:
            continue
        c = requested[pair]
        old, (word, reading), entry, sense, sound = choices[c]
        if c in result or not 0 < (row["globalRank"] or 0) <= RANK_LIMIT:
            raise ValueError(f"expected one ranked fact for {word}")
        if (row["alignmentStatus"] != "unique" or word.count(c) != 1
                or [ch for ch, _ in row["segments"]] != list(word)):
            raise ValueError(f"expected separate ruby on each character of {word}")
        spans = [rt for _, rt in row["segments"]]
        index = word.index(c)
        ref, selector, revision = vocabulary.mnemonic_target(conn, c)
        item = dict(previous=list(old), word=word, reading=reading, wordReadings=spans,
                    targetReading=spans[index], readingOffset=len("".join(spans[:index])),
                    entryID=entry, sense=sense, globalRank=row["globalRank"], factRow=i,
                    reference=ref, selector=selector, textRevision=revision)
        if sound:
            item["soundGroup"], item["soundShape"] = sound
        vocabulary.check_reading_spans(conn, c, item)
        result[c] = item
    if result.keys() != choices.keys():
        raise ValueError(f"missing recall facts for {sorted(choices.keys() - result.keys())}")
    return dict(sorted(result.items()))


def generate(conn, facts, audit):
    refs, pairs, xml = load_inputs(facts, audit, vocabulary.RECALL_JMDICT)
    return {
        "sources": {ref: refs[ref]["snapshotHash"] for ref in vocabulary.RECALL_SOURCES},
        "normalizedFactsSHA256": FACTS_SHA256,
        "characters": select(conn, pairs, xml, CHOICES),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("learner", type=Path)
    parser.add_argument("facts", type=Path)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    uri = args.learner.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        print(json.dumps(generate(connection, args.facts, args.audit), ensure_ascii=False, indent=2))
