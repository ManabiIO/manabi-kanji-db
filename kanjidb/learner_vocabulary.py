"""Project attested Jōyō words into vacant vocabulary slots on learner cards."""
from __future__ import annotations

import hashlib
import json
import re

from .learner_metadata import katakana

ASSET = "card-vocabulary.json"
SHA256 = "a4de7010060a4f99c20480bc19e97a779b326d456457cc2ac8df89b6b694f460"
KUN_ASSET = "card-vocabulary-kun.json"
KUN_SHA256 = "3d5c6bacba718d823053f9f226017caf14ea9923ab92dd63f41f132a7862207c"
STANDALONE_ASSET = "card-vocabulary-standalone.json"
STANDALONE_SHA256 = "5cc11ed0444e05bfc5d4c7e2e35b6a3a9ba62906c42becf23f56dff93174a14b"
# Preserve all 118 existing vocabulary slots, including whole-word readings.
INHERITED_SHA256 = "cdef1ed568eb4382e3a902b5fe312cb29d121f7c1ea3c3fac97b7481d2b58141"
COUNT_FIELDS = ("cardVocabularyExamples", "joyoCardVocabularyAdditions")


def available_for_kun(record):
    """Leave cards teaching a sound free to select a matching sound example."""
    if (record.get("takeaway") or {}).get("kind") == "reading":
        return False
    return not any(p.get("readingRelationship") for p in record["components"] if "Sound" in p["roles"])


def selections(conn, data, *, kun=False, standalone=False):
    pin = STANDALONE_SHA256 if standalone else KUN_SHA256 if kun else SHA256
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != pin:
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
        if standalone:
            full = indexed = item["kunReading"]
            if (not re.fullmatch("[ぁ-ゖ]+", full) or item["word"] != c or item["reading"] != full
                    or item["targetReading"] != full or item["readingOffset"] != 0):
                raise ValueError(f"incorrect standalone kun word for {c}")
            kind = "kun"
        elif kun:
            suffix = item["word"][1:]
            stem = item["targetReading"]
            if (not re.fullmatch("[ぁ-ゖ]+", stem) or not re.fullmatch("[ぁ-ゖ]+", suffix)
                    or item["word"] != c + suffix or item["reading"] != stem + suffix
                    or item["kunReading"] != stem + "." + suffix or item["readingOffset"] != 0):
                raise ValueError(f"incorrect okurigana in card vocabulary for {c}")
            kind, full, indexed = "kun", item["reading"], item["kunReading"]
        else:
            kind = "on"
            full = indexed = katakana(item["targetReading"])
        restriction = " AND j.is_indented=0" if kind == "kun" else ""
        matches = conn.execute("""
            SELECT example_text FROM official_joyo_main_table_reading j
            JOIN kanjidic_reading k ON k.scalar=? AND k.kind=? AND k.reading=?
            WHERE j.character_literal=? AND j.reading_kind=? AND j.character_reading=?
        """ + restriction, (ord(c), "ja_" + kind, indexed, c, kind, full))
        if not any(item["word"] in (examples or "").split("，") for examples, in matches):
            raise ValueError(f"card vocabulary lacks an exact Jōyō example and dictionary {kind}-reading for {c}")
    return selected


def example(record, item):
    word, reading, rt = item["word"], item["reading"], item["targetReading"]
    if "kunReading" in item:
        if not available_for_kun(record):
            raise ValueError(f"kun example conflicts with sound evidence for {record['character']}")
        return {"word": word, "reading": reading}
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


def combined(conn, on_data, kun_data, standalone_data=None):
    selected = selections(conn, on_data)
    if standalone_data is not None and kun_data is None:
        raise ValueError("standalone vocabulary requires kun evidence")
    for data, standalone in ((kun_data, False), (standalone_data, True)):
        if data is None:
            continue
        additional = selections(conn, data, kun=True, standalone=standalone)
        if selected.keys() & additional.keys():
            raise ValueError("duplicate card vocabulary across selections")
        selected.update(additional)
    return selected


def install(conn, root):
    files = {name: (root / "data/learner" / name).read_bytes() for name in (ASSET, KUN_ASSET, STANDALONE_ASSET)}
    selected = combined(conn, files[ASSET], files[KUN_ASSET], files[STANDALONE_ASSET])
    conn.executemany("INSERT INTO asset VALUES (?,?)", files.items())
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
    files = dict(conn.execute("""
        SELECT name, CASE WHEN length(data) BETWEEN 1 AND 131072 THEN data END
        FROM asset WHERE name IN (?,?,?)
    """, (ASSET, KUN_ASSET, STANDALONE_ASSET)))
    if ASSET not in files:
        if files or any(k in manifest for k in COUNT_FIELDS):
            raise ValueError("missing card vocabulary evidence")
        return None
    if KUN_ASSET in files and files[KUN_ASSET] is None:
        raise ValueError("invalid kun vocabulary evidence size")
    if STANDALONE_ASSET in files and files[STANDALONE_ASSET] is None:
        raise ValueError("invalid standalone vocabulary evidence size")
    selected = combined(conn, files[ASSET], files.get(KUN_ASSET), files.get(STANDALONE_ASSET))
    if any(type(manifest.get(k)) is not int for k in COUNT_FIELDS):
        raise ValueError("missing card vocabulary counts")
    return selected
