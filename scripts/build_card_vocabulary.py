"""Rebuild the Jōyō card vocabulary selections from a qualified learner DB and pinned archives."""
import argparse
from collections import defaultdict
from contextlib import closing
import csv
import gzip
import hashlib
import json
import re
from pathlib import Path
import sqlite3
from zipfile import ZipFile

from kanjidb import joyo_main_table, learner, learner_explainer, learner_vocabulary
from kanjidb.learner_metadata import katakana
from scripts.build_compound_reading_usage import current_pairs, RANK_LIMIT

INPUTS = {
    "compound-jmdict-permitted-pairs": "JMdict_e.gz",
    "compound-furigana-alignments": "JmdictFurigana-2.3.1+2026-10-25.json.zip",
    "compound-jiten-global-ranks": "jiten-global.csv",
}


# Favor the standalone verb 好む over 好く. The common 好き is not a
# complete dictionary form of す.く under this okurigana rule.
KUN_WORDS = {"好": ("好む", "このむ")}
# JMdict can admit several spellings even when its usage notes distinguish
# which form typically carries a sense. Keep the exact pair and entry together.
KUN_SENSES = {
    ("代わる", "かわる"): ("1590820", 2),  # take someone's place
    ("利く", "きく"): ("1591100", 2),       # a sense or function works
    ("早い", "はやい"): ("1404975", 2),    # early, as distinct from fast (速い)
    ("聴く", "きく"): ("1591110", 2),       # listen deliberately
    ("超える", "こえる"): ("1593070", 2),  # exceed a limit
    ("遭う", "あう"): ("1198180", 2),       # meet with misfortune
    ("降りる", "おりる"): ("1589500", 2),  # get off a vehicle
}


STANDALONE_SENSES = {
    ("脚", "あし"): ("1404630", 2),  # leg, as distinct from foot (足)
    ("街", "まち"): ("1603990", 2),  # downtown or main street (restricted to 街)
    ("様", "さま"): ("1545790", 3),  # appearance or manner, not the honorific suffix
}


COMPOUND_SENSES = {
    ("旦那", "だんな"): ("1418410", 2),  # husband
}


# Select the sense licensed by this spelling or illustrated by the story.
ADDITIONAL_KUN_SENSES = {
    ("丼", "どんぶり"): ("1562970", 2),     # bowl of food served over rice
    ("兼ねる", "かねる"): ("1256520", 2),   # serve two functions
    ("冠", "かんむり"): ("1577620", 2),     # crown
    ("宮", "みや"): ("2081050", 2),         # palace
    ("憂い", "うれい"): ("1540740", 2),     # anxiety (愁い usually expresses grief)
    ("搾る", "しぼる"): ("1594520", 2),     # extract juice (絞る for wringing a towel)
    ("札", "ふだ"): ("1298970", 2),         # label or tag
    ("瀬", "せ"): ("1374360", 2),           # rapids
    ("綿", "わた"): ("1533340", 2),         # cotton wadding
    ("肥える", "こえる"): ("1484260", 2),   # soil grows fertile
    ("謹む", "つつしむ"): ("1598000", 3),   # show reverence (慎む for exercising restraint)
    ("豚", "ぶた"): ("1457390", 2),         # pork
}

# Avoid a dated word, an unusual inflection, a sense that fails to
# distinguish the spelling and two conjunction/adverb forms usually in kana.
HELD_KUN_PAIRS = {("童", "わらべ"), ("亡い", "ない"), ("善い", "よい"), ("且つ", "かつ"), ("又", "また")}
# Match the shunning scene to the verb 疎む.
ADDITIONAL_KUN_WORDS = {"疎": ("疎む", "うとむ")}


def check_sources(conn, directory):
    hashes = {}
    for ref, name in INPUTS.items():
        with (directory / name).open("rb") as stream:
            hashes[ref] = hashlib.file_digest(stream, "sha256").hexdigest()
        if conn.execute("SELECT snapshot_hash FROM reference WHERE id=?", (ref,)).fetchall() != [(hashes[ref],)]:
            raise ValueError(f"source digest mismatch for {name}")
    return hashes


def card_records(conn, inherited):
    """Skip the original vocabulary slots even when replaying the expanded DB."""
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
            yield c, record


def candidates(conn, inherited):
    official = {(c, on, word) for c, on, words in conn.execute("""
        SELECT character_literal,character_reading,example_text
        FROM official_joyo_main_table_reading WHERE reading_kind='on' AND example_text IS NOT NULL
    """) for word in words.split("，")}
    readings = set(conn.execute("SELECT char(scalar),reading FROM kanjidic_reading WHERE kind='ja_on'"))
    for c, record in card_records(conn, inherited):
        for part in record["components"]:
            rel = part.get("readingRelationship") or {}
            on = rel.get("defaultReading")
            if "Sound" not in part["roles"] or (c, on) not in readings:
                continue
            for ex in rel.get("usefulExamples") or []:
                word, kana, rt = ex["word"], ex["reading"], ex["kanjiReading"]
                if word.count(c) == 1 and katakana(rt) == on and (c, on, word) in official:
                    yield c, word, kana, rt


def kun_candidates(conn, inherited, *, standalone=False):
    """Require the full spelling in the official examples and an exact dictionary reading."""
    available = {c for c, record in card_records(conn, inherited) if learner_vocabulary.available_for_general_example(record)}
    official = {(c, kana, word) for c, kana, words in conn.execute("""
        SELECT character_literal,character_reading,example_text FROM official_joyo_main_table_reading
        WHERE reading_kind='kun' AND is_indented=0 AND example_text IS NOT NULL
    """) for word in words.split("，")}
    for c, reading in conn.execute("SELECT char(scalar),reading FROM kanjidic_reading WHERE kind='ja_kun'"):
        if c not in available:
            continue
        if standalone:
            # JMdict 1322990 marks 者 as rarely used without a qualifier (e.g. 若者).
            if c != "者" and re.fullmatch(r"[ぁ-ゖ]+", reading) and (c, reading, c) in official:
                yield c, c, reading, reading
            continue
        if not re.fullmatch(r"[ぁ-ゖ]+\.[ぁ-ゖ]+", reading):
            continue
        stem, suffix = reading.split(".")
        if (c, stem + suffix, c + suffix) in official:
            yield c, c + suffix, stem + suffix, stem


def compound_candidates(conn, inherited, *, expanded=False):
    available = {c for c, record in card_records(conn, inherited)
                 if learner_vocabulary.available_for_general_example(record)}
    for choice in learner_vocabulary.compound_readings(conn, expanded=expanded):
        if choice[0] in available:
            yield choice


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


def select_example(result, c, item, *, kun, compound=False):
    if kun and c in KUN_WORDS and (item["word"], item["reading"]) != KUN_WORDS[c]:
        return
    prior = result.get(c)
    if prior is not None:
        if not (kun or compound) or item["globalRank"] == prior["globalRank"]:
            raise ValueError(f"multiple eligible examples require selection for {c}")
        if prior["globalRank"] < item["globalRank"]:
            return
    result[c] = item


def generate(conn, directory, *, kun=False, standalone=False, compound=False, expanded=False,
             additional_kun=False):
    compound = compound or expanded
    kun = kun or standalone
    joyo_main_table.verify_projection(conn)
    hashes = check_sources(conn, directory)
    donor_path = learner.source_path(directory, "kanji-explanations.zip")
    if learner.digest(donor_path) != learner_explainer.DONOR_SHA256:
        raise ValueError("unexpected donor digest")
    with ZipFile(donor_path) as archive:
        inherited = {c for c, r in learner_explainer.donor_records(archive).items() if r.get("example")}
    base = Path(__file__).resolve().parents[1] / "data/learner"
    if additional_kun:
        inherited.update(learner_vocabulary.combined(
            conn, *((base / name).read_bytes() for name in learner_vocabulary.ASSETS)))
    elif kun or compound:
        inherited.update(learner_vocabulary.selections(conn, (base / learner_vocabulary.ASSET).read_bytes()))
    if standalone or compound:
        inherited.update(learner_vocabulary.selections(conn, (base / learner_vocabulary.KUN_ASSET).read_bytes(), kun=True))
    if compound:
        inherited.update(learner_vocabulary.selections(
            conn, (base / learner_vocabulary.STANDALONE_ASSET).read_bytes(), standalone=True))
        if expanded:
            inherited.update(learner_vocabulary.selections(
                conn, (base / learner_vocabulary.COMPOUND_ASSET).read_bytes(), compound=True))
        choices = set(compound_candidates(conn, inherited, expanded=expanded))
    elif additional_kun:
        choices = set(kun_candidates(conn, inherited))
        choices.update(kun_candidates(conn, inherited, standalone=True))
    elif kun:
        choices = set(kun_candidates(conn, inherited, standalone=standalone))
    else:
        choices = set(candidates(conn, inherited))
    rank_limit = 15000 if expanded else (5000 if kun or compound else RANK_LIMIT)
    pairs = {(w, k) for _, w, k, _ in choices}
    ranks = defaultdict(list)
    with (directory / INPUTS["compound-jiten-global-ranks"]).open(encoding="utf-8-sig", newline="") as stream:
        for item in csv.DictReader(stream):
            pair = item["Word"], item["Form"]
            if pair in pairs and 0 < int(item["Rank"]) <= rank_limit:
                ranks[pair].append(int(item["Rank"]))
    if additional_kun:
        preferred = ADDITIONAL_KUN_SENSES
    elif compound:
        preferred = {} if expanded else COMPOUND_SENSES
    elif kun:
        preferred = STANDALONE_SENSES if standalone else KUN_SENSES
    else:
        preferred = {}
    with gzip.open(directory / INPUTS["compound-jmdict-permitted-pairs"]) as xml:
        eligible = current_pairs(xml, pairs, with_locators=True, preferred_senses=preferred)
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
        entry, sense = eligible[pair]
        item = dict(word=word, reading=reading, targetReading=rt, readingOffset=offset, furiganaRow=i,
                    entryID=int(entry), sense=sense, globalRank=min(ranks[pair]))
        if additional_kun and (pair in HELD_KUN_PAIRS or pair != ADDITIONAL_KUN_WORDS.get(c, pair)):
            continue
        if kun or additional_kun:
            item["kunReading"] = rt if word == c else rt + "." + word[1:]
        if compound:
            spans = row["furigana"]
            if len(spans) != 2 or any(not span.get("rt") for span in spans):
                continue
            item["compoundReadings"] = [span["rt"] for span in spans]
            if expanded and word in learner_vocabulary.COMPOUND_FORMS:
                bases, surface = learner_vocabulary.COMPOUND_FORMS[word]
                if tuple(item["compoundReadings"]) == surface:
                    item["dictionaryReadings"] = list(bases)
        select_example(result, c, item, kun=kun or additional_kun, compound=compound)
    if expanded:
        selected_forms = {item["word"] for item in result.values() if "dictionaryReadings" in item}
        missing = learner_vocabulary.COMPOUND_FORMS.keys() - selected_forms
        if missing:
            raise ValueError(f"reviewed compound forms no longer eligible: {sorted(missing)}")
    if compound:
        for word, kana in preferred:
            for c in word:
                selected = result.get(c)
                if not selected or (selected["word"], selected["reading"]) != (word, kana):
                    raise ValueError(f"reviewed compound no longer eligible for {c}: {word} ({kana})")
    if kun or additional_kun:
        overrides = ADDITIONAL_KUN_WORDS if additional_kun else KUN_WORDS
        reviewed = preferred.keys() if standalone else (*preferred, *overrides.values())
        for word, kana in reviewed:
            selected = result.get(word[0])
            if not selected or (selected["word"], selected["reading"]) != (word, kana):
                raise ValueError(f"reviewed kun selection no longer eligible: {word} ({kana})")
    return {"sources": hashes, "characters": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("directory", type=Path, help="directory of pinned October lexical archives")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--additional-kun", action="store_true", help="fill remaining slots with ranked kun words")
    mode.add_argument("--expanded", action="store_true", help="select additional common compounds with reviewed sound changes")
    mode.add_argument("--compound", action="store_true", help="select two-kanji words with both readings attested")
    mode.add_argument("--standalone", action="store_true", help="select single-kanji kun words without okurigana")
    mode.add_argument("--kun", action="store_true", help="select common kun words with written okurigana")
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as conn:
        result = generate(conn, args.directory, kun=args.kun, standalone=args.standalone, compound=args.compound,
                          expanded=args.expanded, additional_kun=args.additional_kun)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
