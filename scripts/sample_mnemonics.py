"""Draw a repeatable editorial sample from an offline learner snapshot."""

from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3


# Keep the original priority cohort comparable across the 1,000 and 1,500 editions.
SIZES = {"joyo": 48, "frequent-non-joyo": 32, "additional": 16}


def draw(rows, seed, sizes=SIZES):
    pools = defaultdict(list)
    seen = set()
    for literal, cohort, position, revision in rows:
        if literal in seen:
            raise ValueError(f"multiple approved English stories for {literal}")
        seen.add(literal)
        if cohort is None or (cohort == "frequent-non-joyo" and position > 1000):
            cohort = "additional"
        if cohort not in SIZES:
            raise ValueError(f"unknown learner cohort for {literal}")
        key = hashlib.sha256(f"{seed}|{cohort}|{ord(literal):x}".encode()).digest()
        pools[cohort].append((key, literal, revision))
    result = {}
    for cohort, size in sizes.items():
        if len(pools[cohort]) < size:
            raise ValueError(f"insufficient approved stories for {cohort}")
        chosen = sorted(pools[cohort])[:size]
        result[cohort] = {
            "population": len(pools[cohort]),
            "characters": "".join(c for _, c, _ in chosen),
            "revisions": {c: revision for _, c, revision in chosen},
        }
    return result


def sample(db, seed):
    rows = db.execute("""
        SELECT a.subject_literal, p.cohort, p.cohort_position, a.revision
        FROM approved_claim a JOIN story s ON s.claim_id=a.id
        LEFT JOIN learner_priority_character p ON p.scalar=unicode(a.subject_literal)
        WHERE a.kind='mnemonic' AND a.locale='en' AND a.target_language='ja'
          AND a.subject_type='character' AND a.status='approved' AND a.review_state='approved'
          AND a.review_claim_revision=a.revision AND s.text_revision=a.text_revision
    """)
    return {"seed": seed, "draw": draw(rows, seed)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--seed", required=True, help="Choose before looking at the cards.")
    args = parser.parse_args()
    uri = args.database.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        print(json.dumps(sample(connection, args.seed), ensure_ascii=False, indent=2))
