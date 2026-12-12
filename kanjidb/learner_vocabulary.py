"""Display selected whole words already attested on the same card and in the Jōyō table."""
from __future__ import annotations

import hashlib
import json

from .learner_metadata import katakana

ASSET = "card-vocabulary.json"
SHA256 = "a4de7010060a4f99c20480bc19e97a779b326d456457cc2ac8df89b6b694f460"
# Preserve all 118 existing vocabulary slots, including whole-word readings.
INHERITED_SHA256 = "cdef1ed568eb4382e3a902b5fe312cb29d121f7c1ea3c3fac97b7481d2b58141"
COUNT_FIELDS = ("cardVocabularyExamples", "joyoCardVocabularyAdditions")


def selections(conn, data):
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("card vocabulary evidence digest mismatch")
    evidence = json.loads(data)
    for ref, digest in evidence["sources"].items():
        bindings = conn.execute("""
            SELECT r.snapshot_hash,s.sha256 FROM reference r JOIN source s ON s.id=r.source_id
            WHERE r.id=?
        """, (ref,)).fetchall()
        if bindings != [(digest, digest)]:
            raise ValueError(f"card vocabulary source mismatch for {ref}")
    selected = evidence["characters"]
    for c, item in selected.items():
        on = katakana(item["targetReading"])
        matches = conn.execute("""
            SELECT example_text FROM official_joyo_main_table_reading j
            JOIN kanjidic_reading k ON k.scalar=? AND k.kind='ja_on' AND k.reading=j.character_reading
            WHERE j.character_literal=? AND j.reading_kind='on' AND j.character_reading=?
        """, (ord(c), c, on))
        if not any(item["word"] in (examples or "").split("，") for examples, in matches):
            raise ValueError(f"card vocabulary lacks an exact Jōyō example and dictionary on-reading for {c}")
    return selected


def example(record, item):
    word, reading, rt = item["word"], item["reading"], item["targetReading"]
    for part in record["components"]:
        rel = part.get("readingRelationship") or {}
        if "Sound" not in part["roles"] or rel.get("defaultReading") != katakana(rt):
            continue
        if any((e["word"], e["reading"], e["kanjiReading"]) == (word, reading, rt)
               for e in rel.get("usefulExamples") or []):
            return {"word": word, "reading": reading}
    raise ValueError(f"card vocabulary differs from sound evidence for {record['character']}")


def counts(inherited, selected):
    digest = hashlib.sha256(json.dumps(inherited, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    if digest != INHERITED_SHA256:
        raise ValueError("inherited card vocabulary differs from the pinned donor")
    return {"cardVocabularyExamples": len(inherited) + len(selected), "joyoCardVocabularyAdditions": len(selected)}


def install(conn, root):
    data = (root / "data/learner" / ASSET).read_bytes()
    selected = selections(conn, data)
    conn.execute("INSERT INTO asset VALUES (?,?)", (ASSET, data))
    return selected


def project(records, selected):
    inherited = {c: r["example"] for c, r in records.items() if r.get("example") is not None}
    result = counts(inherited, selected)
    for c, item in selected.items():
        if c in inherited or c not in records:
            raise ValueError(f"card vocabulary needs a vacant slot for {c}")
        records[c]["example"] = example(records[c], item)
    return result


def verification_inputs(conn, manifest):
    row = conn.execute("""
        SELECT CASE WHEN length(data) BETWEEN 1 AND 131072 THEN data END FROM asset WHERE name=?
    """, (ASSET,)).fetchone()
    if row is None:
        if any(k in manifest for k in COUNT_FIELDS):
            raise ValueError("missing card vocabulary evidence")
        return None
    selected = selections(conn, row[0])
    if any(type(manifest.get(k)) is not int for k in COUNT_FIELDS):
        raise ValueError("missing card vocabulary counts")
    return selected
