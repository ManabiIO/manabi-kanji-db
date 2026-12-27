"""Reviewed whole words for recognition, never per-character reading evidence."""
from datetime import date
import hashlib
import json
from pathlib import Path
import re

from . import yamlio

JMDICT = "context-jmdict-2026-12-25"
NAME = "context-liu-bang"
REFERENCES = {
    JMDICT: ("jmdict-e-2026-12-25-nonjoyo", "https://www.edrdg.org/pub/Nihongo/JMdict_e.gz",
             "snapshot-2026-12-25", "65f686bf82c1345c2f39a13100a861e44f4a843648437e6035bc2b6b73134ce4"),
    NAME: ("nipponica-priority-name", "https://kotobank.jp/word/%E5%8A%89%E9%82%A6-149785",
           "retrieved-2026-12-27", "685538336bcafbe69f278bb6b28a1c25ad2985ef3d481a5d2bafcd9d364039d9"),
}
DIRECTORY = Path("data/coverage")
# Review binds the wording, register, spelling, exact sense and evidence edition.
# Pin the approved set as well, so removing a row or re-signing a changed choice fails closed.
APPROVALS_SHA256 = "78521f0123e031755c7f5a6dfae4e1154c566f23cbc3647a1d256a29662cc16f"
COUNT_FIELDS = ("wholeWordContexts", "dictionaryRedirects", "historicalNames")
TAGS = {
    "rarely used kanji form": "rare-spelling",
    "word containing out-dated kanji or kanji usage": "old-spelling",
    "word usually written using kana alone": "usually-kana",
    "rare term": "rare-term",
    "dated term": "dated",
    "historical term": "historical",
    "formal or literary term": "formal-literary",
    "ateji (phonetic) reading": "ateji",
    "gikun (meaning as reading) or jukujikun (special kanji reading)": "special-reading",
    "idiomatic expression": "idiom",
    "company name": "company",
    "organization name": "organization",
}
FIELDS = {"word", "reading", "gloss", "usage", "lookupKey", "entryID", "sense", "reference",
          "author", "authorType", "reviewer", "rationale", "revision"}
HEADER = {"targetLanguage": "ja", "locale": "en", "license": "CC-BY-SA-4.0",
          "status": "approved", "reviewerType": "agent"}


def revision(c, item):
    body = {key: item[key] for key in FIELDS - {"reviewer", "rationale", "revision"}}
    payload = json.dumps([c, HEADER, body, REFERENCES[item["reference"]]], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def kind(item):
    if item["reference"] == NAME:
        return "historical-name"
    return "dictionary-redirect" if item["lookupKey"] else "whole-word"


def validate_choice(c, item):
    if not isinstance(item, dict) or set(item) != FIELDS or len(c) != 1:
        raise ValueError(f"{c}: expected one literal and exact word context fields")
    for key in ("word", "reading", "gloss", "author", "reviewer", "rationale", "reference"):
        text = item[key]
        if not isinstance(text, str) or not text.strip() or text.strip() != text or not text.isprintable():
            raise ValueError(f"{c}: invalid {key}")
    if not re.fullmatch("[ぁ-ゖァ-ヶー]+", item["reading"]):
        raise ValueError(f"{c}: expected a complete kana reading")
    if item["authorType"] not in ("agent", "project") or (item["authorType"] == "project") != (
            item["author"] == "JMdict contributors" and item["reference"] == JMDICT):
        raise ValueError(f"{c}: unsupported context author")
    if item["author"].casefold() == item["reviewer"].casefold():
        raise ValueError(f"{c}: independent review required")
    tags = item["usage"]
    if (not isinstance(tags, list) or not all(isinstance(t, str) and t in TAGS.values() for t in tags)
            or tags != sorted(set(tags))):
        raise ValueError(f"{c}: unknown or duplicate usage flag")
    lookup = item["lookupKey"]
    if lookup is None:
        if c not in item["word"]:
            raise ValueError(f"{c}: word must contain the literal")
    elif not isinstance(lookup, str) or c not in lookup or c in item["word"]:
        raise ValueError(f"{c}: invalid search-only lookup key")
    if item["reference"] == NAME:
        if (c, item["word"], item["reading"], item["entryID"], item["sense"], lookup, tags) != (
                "劉", "劉邦", "りゅうほう", None, None, None, []):
            raise ValueError(f"{c}: requires the cited historical name")
    elif item["reference"] != JMDICT or any(type(item[k]) is not int or item[k] <= 0 for k in ("entryID", "sense")):
        raise ValueError(f"{c}: requires exact JMdict entry and sense")
    if item["revision"] != revision(c, item):
        raise ValueError(f"{c}: stale word context revision")


def load(root):
    rows = {}
    for path in sorted((root / DIRECTORY).glob("word-contexts-*.yaml")):
        doc = yamlio.load(path)
        if (not isinstance(doc, dict) or doc.keys() != HEADER.keys() | {"reviewedAt", "items"}
                or any(doc[k] != val for k, val in HEADER.items())
                or not isinstance(doc["items"], dict) or not doc["items"]
                or not isinstance(doc["reviewedAt"], str)):
            raise ValueError(f"{path}: invalid word context header")
        reviewed = date.fromisoformat(doc["reviewedAt"]).isoformat()
        for c, item in doc["items"].items():
            if c in rows:
                raise ValueError(f"{path}: duplicate context for {c}")
            try:
                validate_choice(c, item)
            except ValueError as exc:
                raise ValueError(f"{path}: {exc}") from exc
            rows[c] = item | {"reviewedAt": reviewed}
    digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    if digest != APPROVALS_SHA256:
        raise ValueError(f"word context approvals differ from the reviewed set: {digest}")
    return rows


def research_rows(root):
    # Standalone research extracts may omit both the coverage and learner collections.
    # Once either is present, require the entire pinned review, even for an empty directory.
    if not (root / DIRECTORY).exists() and not (root / "data/learner").exists():
        return {}
    return load(root)


def validate(root, refs, characters):
    rows = research_rows(root)
    if not rows:
        return
    for key, pin in REFERENCES.items():
        ref = refs.get(key, {})
        if tuple(ref.get(k) for k in ("source", "url", "revision", "snapshotHash")) != pin:
            raise ValueError(f"{key}: word context reference differs from pinned edition")
    unknown = rows.keys() - characters
    if unknown:
        raise ValueError(f"word context outside character inventory: {sorted(unknown)}")


def schema(*, learner=False):
    # The learner's compact reference relation is a view. Check its rows explicitly.
    subject = "scalar INTEGER PRIMARY KEY REFERENCES learner_priority_character(scalar)" if learner else (
        "literal TEXT PRIMARY KEY REFERENCES character(literal)")
    link = "" if learner else " REFERENCES reference(id)"
    return f"""
CREATE TABLE word_context(
  {subject},
  kind TEXT NOT NULL CHECK(kind IN ('whole-word','historical-name','dictionary-redirect')),
  word TEXT NOT NULL, reading TEXT NOT NULL, gloss TEXT NOT NULL,
  usage_json TEXT NOT NULL CHECK(json_valid(usage_json)), lookup_key TEXT,
  entry_id INTEGER, sense INTEGER, reference_id TEXT NOT NULL{link},
  locale TEXT NOT NULL, author TEXT NOT NULL, author_type TEXT NOT NULL, reviewer TEXT NOT NULL,
  reviewed_at TEXT NOT NULL, rationale TEXT NOT NULL, revision TEXT NOT NULL,
  CHECK((kind='dictionary-redirect')=(lookup_key IS NOT NULL)),
  CHECK((kind='historical-name' AND entry_id IS NULL AND sense IS NULL)
     OR (kind!='historical-name' AND entry_id IS NOT NULL AND sense IS NOT NULL AND entry_id>0 AND sense>0)),
  CHECK(author<>reviewer)
) STRICT;
CREATE INDEX context_word_reading ON word_context(word,reading);
"""


def projection(rows, *, learner):
    for c, d in sorted(rows.items()):
        yield (ord(c) if learner else c, kind(d), d["word"], d["reading"], d["gloss"],
               json.dumps(d["usage"], separators=(",", ":")), d["lookupKey"], d["entryID"], d["sense"],
               d["reference"], HEADER["locale"], d["author"], d["authorType"], d["reviewer"], d["reviewedAt"],
               d["rationale"], d["revision"])


INSERT = "INSERT INTO word_context VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"


def install(conn, review):
    conn.executemany(INSERT, ((ord(c), *row) for c, *row in review.execute(
        "SELECT * FROM word_context ORDER BY literal")))
    return counts(conn)


def counts(conn):
    summary = dict(conn.execute("SELECT kind,count(*) FROM word_context GROUP BY kind"))
    return dict(zip(COUNT_FIELDS, (summary.get(k, 0) for k in ("whole-word", "dictionary-redirect", "historical-name"))))


def verify(conn, root, *, required=False):
    table = conn.execute("SELECT type FROM sqlite_schema WHERE name='word_context'").fetchone()
    if not table and not required:
        return {}
    if table != ("table",):
        raise ValueError("missing word context table")
    for key, pin in REFERENCES.items():
        if conn.execute("SELECT source_id,url,revision,snapshot_hash FROM reference WHERE id=?", (key,)).fetchall() != [pin]:
            raise ValueError(f"{key}: incorrect learner context citation")
    if conn.execute("SELECT * FROM word_context ORDER BY scalar").fetchall() != list(projection(load(root), learner=True)):
        raise ValueError("learner word contexts differ from reviewed decisions")
    return counts(conn)


def verify_coverage(conn, examples):
    """Check the disjoint union against the actual decoded cards, not a historical gap list."""
    requested = {chr(scalar) for scalar, in conn.execute("""
        SELECT scalar FROM learner_priority_character
        WHERE (cohort='joyo' AND cohort_position BETWEEN 1 AND 2136)
           OR (cohort='frequent-non-joyo' AND cohort_position BETWEEN 1 AND 1000)
    """)}
    contexts = {chr(scalar) for scalar, in conn.execute("SELECT scalar FROM word_context")}
    differences = (requested - examples) ^ contexts
    if len(requested) != 3136 or differences:
        raise ValueError(f"priority vocabulary incomplete or overlapping: {sorted(differences)}")
