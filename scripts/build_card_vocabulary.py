"""Rebuild the Jōyō card vocabulary selections from a qualified learner DB and pinned archives."""
import argparse
from collections import defaultdict
from contextlib import closing
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile

from kanjidb import joyo_main_table, learner, learner_explainer
from kanjidb.learner_metadata import katakana
from scripts.build_compound_reading_usage import current_pairs, RANK_LIMIT

INPUTS = {
    "compound-jmdict-permitted-pairs": "JMdict_e.gz",
    "compound-furigana-alignments": "JmdictFurigana-2.3.1+2026-10-25.json.zip",
    "compound-jiten-global-ranks": "jiten-global.csv",
}


def check_sources(conn, directory):
    hashes = {}
    for ref, name in INPUTS.items():
        with (directory / name).open("rb") as stream:
            hashes[ref] = hashlib.file_digest(stream, "sha256").hexdigest()
        if conn.execute("SELECT snapshot_hash FROM reference WHERE id=?", (ref,)).fetchall() != [(hashes[ref],)]:
            raise ValueError(f"source digest mismatch for {name}")
    return hashes


def candidates(conn, inherited):
    """Skip all original vocabulary slots, including when replaying against the expanded DB."""
    joyo_main_table.verify_projection(conn)
    official = {(c, on, word) for c, on, words in conn.execute("""
        SELECT character_literal,character_reading,example_text
        FROM official_joyo_main_table_reading WHERE reading_kind='on' AND example_text IS NOT NULL
    """) for word in words.split("，")}
    readings = set(conn.execute("SELECT char(scalar),reading FROM kanjidic_reading WHERE kind='ja_on'"))
    limit = learner.MAX_EXPLAINER_BLOCK_BYTES
    for bid, size, payload in learner.lookup_payload_rows(conn, "explainer_block", "id", limit):
        block = learner.decode_lookup_payload(payload, size, f"explainer block {bid}", max_decoded=limit)
        for scalar, start, length in conn.execute("""
            SELECT scalar,byte_offset,byte_length FROM explainer_glyph WHERE block_id=?
        """, (bid,)):
            c = chr(scalar)
            if c in inherited:
                continue
            record = json.loads(block[start:start + length])
            if record["character"] != c:
                raise ValueError(f"wrong glyph for {c}")
            for part in record["components"]:
                rel = part.get("readingRelationship") or {}
                on = rel.get("defaultReading")
                if "Sound" not in part["roles"] or (c, on) not in readings:
                    continue
                for ex in rel.get("usefulExamples") or []:
                    word, kana, rt = ex["word"], ex["reading"], ex["kanjiReading"]
                    if word.count(c) == 1 and katakana(rt) == on and (c, on, word) in official:
                        yield c, word, kana, rt


def reading_offset(row, c, rt):
    """Return the exact kana span start. In 経緯 (けいい), 緯 is the second い."""
    spans = row["furigana"]
    if (row["text"].count(c) != 1 or "".join(x["ruby"] for x in spans) != row["text"]
            or "".join(x.get("rt") or x["ruby"] for x in spans) != row["reading"]):
        return None
    offset = 0
    for span in spans:
        if span["ruby"] == c and span.get("rt") == rt:
            return offset
        offset += len(span.get("rt") or span["ruby"])
    return None


def generate(conn, directory):
    hashes = check_sources(conn, directory)
    donor_path = learner.source_path(directory, "kanji-explanations.zip")
    if learner.digest(donor_path) != learner_explainer.DONOR_SHA256:
        raise ValueError("unexpected donor digest")
    with ZipFile(donor_path) as archive:
        inherited = {c for c, r in learner_explainer.donor_records(archive).items() if r.get("example")}
    choices = set(candidates(conn, inherited))
    pairs = {(w, k) for _, w, k, _ in choices}
    ranks = defaultdict(list)
    with (directory / INPUTS["compound-jiten-global-ranks"]).open(encoding="utf-8-sig", newline="") as stream:
        for item in csv.DictReader(stream):
            pair = item["Word"], item["Form"]
            if pair in pairs and 0 < int(item["Rank"]) <= RANK_LIMIT:
                ranks[pair].append(int(item["Rank"]))
    with gzip.open(directory / INPUTS["compound-jmdict-permitted-pairs"]) as xml:
        eligible = current_pairs(xml, pairs, with_locators=True)
    rows = defaultdict(list)
    with ZipFile(directory / INPUTS["compound-furigana-alignments"]) as archive:
        for i, row in enumerate(json.loads(archive.read("JmdictFurigana.json").decode("utf-8-sig")), 1):
            pair = row["text"], row["reading"]
            if pair in pairs:
                rows[pair].append((i, row))
    result = {}
    for c, word, reading, rt in sorted(choices):
        pair = word, reading
        if pair not in eligible or len(rows[pair]) != 1 or not ranks[pair]:
            continue
        i, row = rows[pair][0]
        offset = reading_offset(row, c, rt)
        if offset is None:
            continue
        if c in result:
            raise ValueError(f"multiple eligible examples require selection for {c}")
        entry, sense = eligible[pair]
        result[c] = dict(word=word, reading=reading, targetReading=rt, readingOffset=offset, furiganaRow=i,
                         entryID=int(entry), sense=sense, globalRank=min(ranks[pair]))
    return {"sources": hashes, "characters": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("directory", type=Path, help="directory of pinned October lexical archives")
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as conn:
        print(json.dumps(generate(conn, args.directory), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
