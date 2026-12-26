"""Replay proposed words against the learner and lexical evidence, without approving them."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from kanjidb import learner_vocabulary as vocabulary
from kanjidb.learner_metadata import COMPOUND_SOURCE_REFERENCES
from scripts.build_compound_reading_usage import FACTS_SHA256
from scripts.build_nonjoyo_vocabulary import load_inputs
from scripts.build_card_vocabulary import card_records
from scripts.build_reader_vocabulary import select


SELECTION = Path(__file__).resolve().parents[1] / "data/coverage/priority-vocabulary-2026-12-26.json"


def check_cards(conn, rows):
    remaining = set(rows)
    for c, card in card_records(conn, set()):
        if c not in rows:
            continue
        row = rows[c]
        if card.get("example") is not None:
            raise ValueError(f"priority example needs a vacant slot for {c}")
        if row["cohort"] not in {"joyo", "frequent-non-joyo"} or not conn.execute("""
            SELECT 1 FROM learner_priority_character WHERE scalar=? AND cohort=?
            AND cohort_position BETWEEN 1 AND CASE WHEN cohort='joyo' THEN 2136 ELSE 1000 END
        """, (ord(c), row["cohort"])).fetchone():
            raise ValueError(f"outside selected priority cohort for {c}")
        vocabulary.example(card, row)
        remaining.remove(c)
    if remaining:
        raise ValueError(f"missing priority cards: {sorted(remaining)}")


def generate(conn, facts, audit):
    ref = "priority-jmdict-qualified-pairs"
    refs, pairs, xml = load_inputs(facts, audit, ref)
    proposed = json.loads(SELECTION.read_bytes())
    if proposed["status"] != "pending" or proposed["reference"] != ref:
        raise ValueError("expected the pending set and its December sense reference")
    cards = proposed["candidates"]
    choices = [(c, item["word"], item["reading"], item["entryID"], item["sense"],
                item["dictionaryReading"], item["soundLesson"]) for c, item in cards.items()]
    cohorts = {c: row["cohort"] for c, row in cards.items()}
    rows = select(conn, pairs, xml, choices, cohorts=cohorts)
    for c, item in rows.items():
        expected = cards[c]
        revision = conn.execute("""
            SELECT revision FROM approved_claim WHERE kind='mnemonic' AND locale='en' AND subject_literal=?
        """, (c,)).fetchall()
        if (revision != [(expected["priorRevision"],)]
                or any(item[key] != expected[key] for key in ("binding", "factRow", "targetReading"))):
            raise ValueError(f"review no longer matches scene or fact row for {c}")
    check_cards(conn, rows)
    inputs = [COMPOUND_SOURCE_REFERENCES[key] for key in ("permittedPair", "alignedReading", "globalRank", "novelRank")]
    return {
        "status": "pending",
        "sources": {key: refs[key]["snapshotHash"] for key in (*inputs, ref)},
        "normalizedFactsSHA256": FACTS_SHA256,
        "characters": rows,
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
