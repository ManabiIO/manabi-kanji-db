"""Reconstruct reviewed priority examples, or replay the original proposals on the pre-review snapshot."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from kanjidb import learner_vocabulary as vocabulary
from scripts.build_compound_reading_usage import FACTS_SHA256
from scripts.build_nonjoyo_vocabulary import load_inputs, serialize
from scripts.build_card_vocabulary import card_records
from scripts.build_reader_vocabulary import select


SELECTION = Path(__file__).resolve().parents[1] / "data/coverage/priority-vocabulary-2026-12-26.json"
DECISIONS = SELECTION.with_name("priority-review-2026-12-26.json")


def check_cards(conn, rows, *, installed=False):
    remaining = set(rows)
    for c, card in card_records(conn, set()):
        if c not in rows:
            continue
        row = rows[c]
        vocabulary.check_priority_cohort(conn, c, row["cohort"])
        if not installed and card.get("example") is not None:
            raise ValueError(f"priority example needs a vacant slot for {c}")
        if "lessonPair" in row and not installed:
            vocabulary.checked_sound_lesson(card, row, projecting=True)
        pair = vocabulary.example(card, row)
        if installed and card.get("example") != pair:
            raise ValueError(f"wrong installed priority example for {c}")
        remaining.remove(c)
    if remaining:
        raise ValueError(f"missing priority cards: {sorted(remaining)}")


def generate(conn, facts, audit, *, proposals=False, table=False, pattern=False, scene=False, revisited=False):
    if sum((proposals, table, pattern, scene, revisited)) > 1:
        raise ValueError("choose one review packet")
    ref = vocabulary.PRIORITY_JMDICT
    refs, pairs, xml = load_inputs(facts, audit, ref)
    sources = vocabulary.TABLE_SOURCES if table else vocabulary.PRIORITY_SOURCES
    if table or pattern or scene or revisited:
        cards = vocabulary.choice_decisions(SELECTION.parents[2], pattern=pattern, scene=scene, revisited=revisited)
    else:
        proposed = json.loads(SELECTION.read_bytes())
        if proposed["status"] != "pending" or proposed["reference"] != ref:
            raise ValueError("expected the pending set and its December sense reference")
        cards = proposed["candidates"]
        if not proposals:
            cards = vocabulary.reviewed_rows(cards, json.loads(DECISIONS.read_bytes()))
    choices = [(c, item["word"], item["reading"], item["entryID"], item["sense"],
                item["dictionaryReading"], item["soundLesson"]) for c, item in cards.items()]
    cohorts = {c: "joyo" if table else row["cohort"] for c, row in cards.items()}
    ordinals = {c: row["readingOrdinal"] for c, row in cards.items()} if table else None
    rows = select(conn, pairs, xml, choices, cohorts=cohorts, table_ordinals=ordinals)
    for c, item in rows.items():
        expected = cards[c]
        if "lessonPair" in expected:
            item.update({k: expected[k] for k in ("lessonPair", "soundGroup", "soundShape")})
        revision = conn.execute("""
            SELECT revision FROM approved_claim WHERE kind='mnemonic' AND locale='en' AND subject_literal=?
        """, (c,)).fetchall()
        if (revision != [(expected["priorRevision" if proposals else "storyRevision"],)]
                or any(item[key] != expected[key] for key in ("binding", "factRow", "targetReading"))):
            raise ValueError(f"review no longer matches scene or fact row for {c}")
    asset = (vocabulary.REVISITED_ASSET if revisited else vocabulary.SCENE_ASSET if scene
             else vocabulary.TABLE_ASSET if table
             else vocabulary.PATTERN_ASSET if pattern else vocabulary.PRIORITY_ASSET)
    installed = not proposals and conn.execute(
        "SELECT 1 FROM asset WHERE name=?", (asset,)
    ).fetchone() is not None
    check_cards(conn, rows, installed=installed)
    return {
        **({"status": "pending"} if proposals else {}),
        "sources": {key: refs[key]["snapshotHash"] for key in sources},
        "normalizedFactsSHA256": FACTS_SHA256,
        "characters": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("learner", type=Path)
    parser.add_argument("facts", type=Path)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--proposals", action="store_true", help="use the original pending packet")
    parser.add_argument("--table", action="store_true", help="replay reviewed 2010 Jōyō table examples")
    parser.add_argument("--pattern", action="store_true", help="replay additional sound pattern examples")
    parser.add_argument("--scenes", action="store_true", help="replay words approved after a scene revision")
    parser.add_argument("--revisited", action="store_true", help="replay held senses with fresh approvals")
    args = parser.parse_args()
    uri = args.learner.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        result = generate(connection, args.facts, args.audit, proposals=args.proposals, table=args.table,
                          pattern=args.pattern, scene=args.scenes, revisited=args.revisited)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.proposals else serialize(result))
