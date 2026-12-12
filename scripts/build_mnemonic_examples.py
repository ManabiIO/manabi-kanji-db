"""Reconstruct the word choices for existing mnemonic targets using pinned lexical evidence."""
import argparse
from collections import defaultdict
from contextlib import closing
import csv
import gzip
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile

from kanjidb import joyo_main_table, learner_vocabulary
from scripts.build_card_vocabulary import (INPUTS, check_sources, compound_candidates, kun_candidates,
                                           reading_offset)
from scripts.build_compound_reading_usage import current_pairs, RANK_LIMIT


# Choose by the story's sense. These words do not add a reading to the character.
# A specific entry and sense must independently pass all lexical checks.
MATCHES = {
    "交": ("交わる", "まじわる", "1271700", 2),
    "写": ("写す", "うつす", "1588320", 1),
    "参": ("参加", "さんか", "1302090", 1),
    "収": ("収入", "しゅうにゅう", "1330790", 1),
    "束": ("花束", "はなたば", "1194790", 1),
    "楽": ("音楽", "おんがく", "1183720", 1),
    "池": ("池", "いけ", "1421700", 1),
    "照": ("照らす", "てらす", "1350840", 1),
    "率": ("比率", "ひりつ", "1483680", 1),
    "由": ("経由", "けいゆ", "1251670", 1),
    "略": ("略称", "りゃくしょう", "1552030", 1),
    "苦": ("苦い", "にがい", "1244310", 1),
    "親": ("親", "おや", "1365040", 1),
    "都": ("都会", "とかい", "1444970", 1),
}


def generate(conn, directory):
    joyo_main_table.verify_projection(conn)
    hashes = check_sources(conn, directory)
    base = Path(__file__).resolve().parents[1] / "data/learner"
    prior = learner_vocabulary.combined(
        conn, *((base / name).read_bytes() for name in learner_vocabulary.ASSETS))
    pairs = {(w, k): (entry, sense) for w, k, entry, sense in MATCHES.values()}
    with gzip.open(directory / INPUTS["compound-jmdict-permitted-pairs"]) as xml:
        eligible = current_pairs(xml, pairs, with_locators=True, preferred_senses=pairs)
    if eligible != pairs:
        raise ValueError(f"unavailable JMdict sense for {sorted(pairs.keys() - eligible.keys())}")

    ranks = defaultdict(list)
    with (directory / INPUTS["compound-jiten-global-ranks"]).open(encoding="utf-8-sig", newline="") as stream:
        for item in csv.DictReader(stream):
            pair = item["Word"], item["Form"]
            if pair in pairs and 0 < int(item["Rank"]) <= RANK_LIMIT:
                ranks[pair].append(int(item["Rank"]))
    rows = defaultdict(list)
    with ZipFile(directory / INPUTS["compound-furigana-alignments"]) as archive:
        for i, row in enumerate(json.loads(archive.read("JmdictFurigana.json").decode("utf-8-sig")), 1):
            pair = row["text"], row["reading"]
            if pair in pairs:
                rows[pair].append((i, row))

    compound = set(compound_candidates(conn, set()))
    kun = set(kun_candidates(conn, set())) | set(kun_candidates(conn, set(), standalone=True))
    result = {}
    for c, (word, reading, entry, sense) in sorted(MATCHES.items()):
        pair = word, reading
        choices = [x for x in compound | kun if x[:3] == (c, word, reading)]
        if c not in prior or len(choices) != 1 or len(rows[pair]) != 1 or not ranks[pair]:
            raise ValueError(f"missing or ambiguous evidence for {c} in {word}")
        choice, = choices
        rt = choice[3]
        (i, row), = rows[pair]
        offset = reading_offset(row, c, rt)
        if offset is None:
            raise ValueError(f"unaligned reading for {c} in {word}")
        item = dict(word=word, reading=reading, targetReading=rt, readingOffset=offset, furiganaRow=i,
                    entryID=int(entry), sense=sense, globalRank=min(ranks[pair]))
        if choice in compound:
            spans = row["furigana"]
            if len(spans) != 2 or any(not x.get("rt") for x in spans):
                raise ValueError(f"expected two separate readings for {word}")
            item["compoundReadings"] = [x["rt"] for x in spans]
        else:
            item["kunReading"] = rt if word == c else rt + "." + word[1:]
        reference, selector = learner_vocabulary.mnemonic_target(conn, c)
        result[c] = dict(previous=[prior[c]["word"], prior[c]["reading"]],
                         reference=reference, selector=selector, example=item)
    return {"sources": hashes, "characters": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as conn:
        print(json.dumps(generate(conn, args.directory), ensure_ascii=False, indent=2))
