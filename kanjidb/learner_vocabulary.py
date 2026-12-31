"""Project attested words into learner cards and check scene-specific replacements."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from . import joyo_main_table, yamlio
from .learner_metadata import COMPOUND_SOURCE_REFERENCES, katakana

ASSET = "card-vocabulary.json"
SHA256 = "a4de7010060a4f99c20480bc19e97a779b326d456457cc2ac8df89b6b694f460"
KUN_ASSET = "card-vocabulary-kun.json"
KUN_SHA256 = "3d5c6bacba718d823053f9f226017caf14ea9923ab92dd63f41f132a7862207c"
STANDALONE_ASSET = "card-vocabulary-standalone.json"
STANDALONE_SHA256 = "5cc11ed0444e05bfc5d4c7e2e35b6a3a9ba62906c42becf23f56dff93174a14b"
COMPOUND_ASSET = "card-vocabulary-compound.json"
COMPOUND_SHA256 = "2a45ce0ad5b1fef84339406b7a556818da5b7090d5fb6ef8f272712be9f16cbb"
EXPANDED_ASSET = "card-vocabulary-expanded.json"
EXPANDED_SHA256 = "e9cc194516287b01e7cf92e153712eb27bca3c1fbc3ea56c1da2be339e6f2ed0"
# The first five assets form the frozen input to the additional kun selection.
ASSETS = (ASSET, KUN_ASSET, STANDALONE_ASSET, COMPOUND_ASSET, EXPANDED_ASSET)
ADDITIONAL_KUN_ASSET = "card-vocabulary-additional-kun.json"
ADDITIONAL_KUN_SHA256 = "2b8a5cd38b207d66bdd1494687db317e74cca922aef6598b99017d57c883d3cc"
ALL_ASSETS = (*ASSETS, ADDITIONAL_KUN_ASSET)
MODES = ("kun", "standalone", "compound", "expanded", "additional_kun")
# Verify all 118 original slots before any scene-specific replacements.
INHERITED_SHA256 = "cdef1ed568eb4382e3a902b5fe312cb29d121f7c1ea3c3fac97b7481d2b58141"
COUNT_FIELDS = ("cardVocabularyExamples", "joyoCardVocabularyAdditions")
NONJOYO_COUNT = "nonJoyoCardVocabularyAdditions"
NONJOYO_ASSET = "card-vocabulary-nonjoyo.json"
NONJOYO_SHA256 = "bd8cf9dc9f31d2a8b49b488d3c6d9b6f80899511366861591908ff950c92c7c0"
NONJOYO_JMDICT = "nonjoyo-jmdict-qualified-pairs"
RANKED_PAIR_SOURCES = tuple(COMPOUND_SOURCE_REFERENCES[k] for k in ("permittedPair", "alignedReading", "globalRank"))
NONJOYO_SOURCES = (*RANKED_PAIR_SOURCES, NONJOYO_JMDICT)
READER_ASSET = "card-vocabulary-reader.json"
READER_SHA256 = "b992a01436e2052a360d83efbb2652d167cf7b4c334c8a25d6d1fec3bc3288eb"
READER_SOURCES = (*NONJOYO_SOURCES, COMPOUND_SOURCE_REFERENCES["novelRank"])

RECALL_ASSET = "mnemonic-recall.json"
RECALL_SHA256 = "fe39ee30872ed6a8d0785c42cdcc8fcd267dc69f00abdd879f0b1c0f4269235b"
RECALL_COUNT = "mnemonicExampleReplacements"
RECALL_JMDICT = "recall-jmdict-qualified-pairs"
RECALL_SOURCES = (*RANKED_PAIR_SOURCES, RECALL_JMDICT)

TABLE_ASSET = "card-vocabulary-joyo-table.json"
TABLE_SHA256 = "4ecbe2ac66d7d7fe82b0a43a0ebe1a4d5df610ed486d4b7a76327288cce09e91"
TABLE_COUNT = "reviewedTableExamples"
TABLE_REVIEW = "joyo-table-choices.yaml"
TABLE_REVIEW_SHA256 = "1e08e3b869f66784d58a2a065d9ce260fd7aba9ef3aefffe9e9e3d3dd52a24e8"

PRIORITY_ASSET = "card-vocabulary-priority.json"
PRIORITY_SHA256 = "0c0e3d64d77bf8d01e0d58356cc64a237a01d66cd919ab63c1e3b866a9fd11e5"
PRIORITY_COUNT = "reviewedPriorityExamples"
PRIORITY_JMDICT = "priority-jmdict-qualified-pairs"
PRIORITY_SOURCES = (*RANKED_PAIR_SOURCES, COMPOUND_SOURCE_REFERENCES["novelRank"], PRIORITY_JMDICT)
TABLE_SOURCES = (*PRIORITY_SOURCES, *joyo_main_table.REFERENCE_IDS)

PATTERN_ASSET = "card-vocabulary-sound-pattern.json"
PATTERN_SHA256 = "8f505867f2ca2e6ced91cbd7d234bb03598c5ce5af2544f6ec521d7253903769"
PATTERN_COUNT = "reviewedPatternExamples"
PATTERN_REVIEW = "sound-pattern-choices.yaml"
PATTERN_REVIEW_SHA256 = "21f11a5cfe64247c99199bec859e5eb8ac1ce81560aeaf7b332f9ce311aa09fc"


SCENE_ASSET = "card-vocabulary-scenes.json"
SCENE_SHA256 = "22092fb1def87ec96697b1e02691ddd7c76da0136b175ad718da14ba72e5ddd1"
SCENE_COUNT = "reviewedSceneExamples"
SCENE_REVIEW = "scene-choices.yaml"
SCENE_REVIEW_SHA256 = "3646e01652a3c22c7673ec5ea2bc1f0999f7f65ca3ce8c0243aa3197f54c88ed"
LESSON_FIELDS = {"soundGroup", "soundShape", "lessonPair"}

# These use an existing lesson verbatim or a vacant meaning card. No lesson projection.
REVISITED_ASSET = "card-vocabulary-revisited.json"
REVISITED_SHA256 = "a94c12544086f0b11dbc2ed00a1318b7c2d6fe8174308133b75ac523d5519aaf"
REVISITED_COUNT = "reviewedRevisitedExamples"
REVISITED_REVIEW = "revisited-choices.yaml"
REVISITED_REVIEW_SHA256 = "d8f0de64ebcfb414cdf756e6bb2db609268680dd5c9da5cb30c3a3be90da9f2f"


def available_for_general_example(record):
    """Leave cards teaching a sound free to select a matching sound example."""
    if (record.get("takeaway") or {}).get("kind") == "reading":
        return False
    return not any(p.get("readingRelationship") for p in record["components"] if "Sound" in p["roles"])


# Each exception is scoped to one reviewed word. The left tuple contains
# dictionary readings in word order, the right tuple the two actual ruby spans.
# Never apply a substitution to other words sharing the same kanji.
COMPOUND_FORMS = {
    "結局": (("けつ", "きょく"), ("けっ", "きょく")),
    "先輩": (("せん", "はい"), ("せん", "ぱい")),
    "完璧": (("かん", "へき"), ("かん", "ぺき")),
    "嫉妬": (("しつ", "と"), ("しっ", "と")),
    "誕生": (("たん", "しょう"), ("たん", "じょう")),
    "患者": (("かん", "しゃ"), ("かん", "じゃ")),
    "頂戴": (("ちょう", "たい"), ("ちょう", "だい")),
    "却下": (("きゃく", "か"), ("きゃっ", "か")),
    "実践": (("じつ", "せん"), ("じっ", "せん")),
    "黄金": (("おう", "こん"), ("おう", "ごん")),
    "葛藤": (("かつ", "とう"), ("かっ", "とう")),
    "必須": (("ひつ", "す"), ("ひっ", "す")),
    "撤回": (("てつ", "かい"), ("てっ", "かい")),
    "漆黒": (("しつ", "こく"), ("しっ", "こく")),
    "匹敵": (("ひつ", "てき"), ("ひっ", "てき")),
    "沸騰": (("ふつ", "とう"), ("ふっ", "とう")),
    "店舗": (("てん", "ほ"), ("てん", "ぽ")),
    "傑作": (("けつ", "さく"), ("けっ", "さく")),
    "没収": (("ぼつ", "しゅう"), ("ぼっ", "しゅう")),
    "乳房": (("ち", "ふさ"), ("ち", "ぶさ")),
    "列車": (("れつ", "しゃ"), ("れっ", "しゃ")),
    "摂取": (("せつ", "しゅ"), ("せっ", "しゅ")),
    "隠蔽": (("いん", "へい"), ("いん", "ぺい")),
    "別荘": (("べつ", "そう"), ("べっ", "そう")),
    "井戸": (("い", "と"), ("い", "ど")),
    "殿方": (("との", "かた"), ("との", "がた")),
    "窒息": (("ちつ", "そく"), ("ちっ", "そく")),
    "鉛筆": (("えん", "ひつ"), ("えん", "ぴつ")),
    "寸法": (("すん", "ほう"), ("すん", "ぽう")),
    "洪水": (("こう", "すい"), ("こう", "ずい")),
    "直径": (("ちょく", "けい"), ("ちょっ", "けい")),
    "復旧": (("ふく", "きゅう"), ("ふっ", "きゅう")),
    "疾走": (("しつ", "そう"), ("しっ", "そう")),
}


def compound_readings(conn, *, expanded=False):
    """Index exact two-kanji readings by the character whose official example names the word."""
    rows = conn.execute("""
        SELECT DISTINCT j.character_literal,j.character_reading,j.example_text
        FROM official_joyo_main_table_reading j JOIN kanjidic_reading k
          ON k.scalar=unicode(j.character_literal) AND k.kind='ja_' || j.reading_kind
          AND k.reading=j.character_reading
        WHERE j.reading_kind IN ('on','kun') AND j.is_indented=0
    """)
    readings = {}
    examples = set()
    for c, reading, words in rows:
        kana = "".join(chr(ord(ch) - 96) if "ァ" <= ch <= "ヶ" else ch for ch in reading)
        if not re.fullmatch("[ぁ-ゖ]+", kana):
            continue
        readings.setdefault(c, set()).add(kana)
        for word in (words or "").split("，"):
            if len(word) == 2 and word.count(c) == 1:
                examples.add((c, word, kana))
    for c, word, target in sorted(examples):
        index = word.index(c)
        for other in sorted(readings.get(word[1 - index], ())):
            bases = (other, target) if index else (target, other)
            yield c, word, "".join(bases), target
            if expanded and word in COMPOUND_FORMS and COMPOUND_FORMS[word][0] == bases:
                spans = COMPOUND_FORMS[word][1]
                yield c, word, "".join(spans), spans[index]


def selections(conn, data, *, kun=False, standalone=False, compound=False, expanded=False, additional_kun=False):
    if additional_kun:
        pin = ADDITIONAL_KUN_SHA256
    elif expanded:
        pin = EXPANDED_SHA256
    elif compound:
        pin = COMPOUND_SHA256
    else:
        pin = STANDALONE_SHA256 if standalone else KUN_SHA256 if kun else SHA256
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("card vocabulary evidence digest mismatch")
    evidence = json.loads(data)
    check_sources(conn, evidence)
    selected = evidence["characters"]
    if compound or expanded:
        return check_compounds(conn, selected, expanded=expanded)
    for c, item in selected.items():
        if standalone or (additional_kun and item["word"] == c):
            full = indexed = item["kunReading"]
            if (not re.fullmatch("[ぁ-ゖ]+", full) or item["word"] != c or item["reading"] != full
                    or item["targetReading"] != full or item["readingOffset"] != 0):
                raise ValueError(f"incorrect standalone kun word for {c}")
            kind = "kun"
        elif kun or additional_kun:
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
        check_single_reading(conn, c, item, kind, full, indexed)
    return selected


def check_sources(conn, evidence):
    for ref, digest in evidence["sources"].items():
        bindings = conn.execute("""
            SELECT r.snapshot_hash,s.sha256 FROM reference r JOIN source s ON s.id=r.source_id
            WHERE r.id=?
        """, (ref,)).fetchall()
        if bindings != [(digest, digest)]:
            raise ValueError(f"card vocabulary source mismatch for {ref}")


def check_compounds(conn, selected, *, expanded=False):
    choices = set(compound_readings(conn, expanded=expanded))
    for c, item in selected.items():
        word, reading, target = item["word"], item["reading"], item["targetReading"]
        if (c, word, reading, target) not in choices:
            raise ValueError(f"unattested compound reading for {c}")
        spans = item["compoundReadings"]
        index = word.index(c)
        if (len(spans) != 2 or "".join(spans) != reading or spans[index] != target
                or item["readingOffset"] != (len(spans[0]) if index else 0)):
            raise ValueError(f"incorrect compound spans for {c}")
        if expanded:
            if word in COMPOUND_FORMS:
                bases, surface = COMPOUND_FORMS[word]
                if item.get("dictionaryReadings") != list(bases) or spans != list(surface):
                    raise ValueError(f"incorrect dictionary or spoken readings for {c}")
            elif "dictionaryReadings" in item:
                raise ValueError(f"unreviewed compound form for {c}")
    return selected


def check_single_reading(conn, c, item, kind, full, indexed):
    restriction = " AND j.is_indented=0" if kind == "kun" else ""
    matches = conn.execute("""
        SELECT example_text FROM official_joyo_main_table_reading j
        JOIN kanjidic_reading k ON k.scalar=? AND k.kind=? AND k.reading=?
        WHERE j.character_literal=? AND j.reading_kind=? AND j.character_reading=?
    """ + restriction, (ord(c), "ja_" + kind, indexed, c, kind, full))
    if not any(item["word"] in (examples or "").split("，") for examples, in matches):
        raise ValueError(f"card vocabulary lacks an exact Jōyō example and dictionary {kind}-reading for {c}")


def check_reading_spans(conn, c, item):
    """New words use exact unmodified official readings. For retained donor
    words, check just the target against KANJIDIC2, including non-Jōyō kanji.
    """
    word, reading, target = item["word"], item["reading"], item["targetReading"]
    offset = item["readingOffset"]
    if (word.count(c) != 1 or not re.fullmatch("[ぁ-ゖ]+", target)
            or offset < 0 or not reading.startswith(target, offset)):
        raise ValueError(f"incorrect target span for {c}")
    if item.get("retained"):
        if not conn.execute("""
            SELECT 1 FROM kanjidic_reading WHERE scalar=? AND
              ((kind='ja_on' AND reading=?) OR (kind='ja_kun' AND reading=?))
        """, (ord(c), katakana(target), target)).fetchone():
            raise ValueError(f"missing dictionary reading for {c}")
        return
    spans = item["wordReadings"]
    index = word.index(c)
    if (len(word) not in (1, 2) or len(spans) != len(word) or "".join(spans) != reading
            or spans[index] != target or len("".join(spans[:index])) != offset):
        raise ValueError(f"incorrect word readings for {c}")
    for ch, span in zip(word, spans, strict=True):
        if not conn.execute("""
            SELECT 1 FROM official_joyo_main_table_reading j JOIN kanjidic_reading k
              ON k.scalar=unicode(j.character_literal) AND k.kind='ja_' || j.reading_kind
              AND k.reading=j.character_reading
            WHERE j.character_literal=? AND j.is_indented=0 AND
              ((j.reading_kind='on' AND j.character_reading=?) OR
               (j.reading_kind='kun' AND j.character_reading=?))
        """, (ch, katakana(span), span)).fetchone():
            raise ValueError(f"missing official and dictionary reading for {ch} in {word}")


def sound_relationships(record):
    return [part["readingRelationship"] for part in record["components"]
            if "Sound" in part["roles"] and part.get("readingRelationship")]


def default_sounds(record):
    return {rel["defaultReading"] for rel in sound_relationships(record) if rel.get("defaultReading")}


def meaning_only(record):
    """Some meaning cards explicitly withhold all modern sound suggestions."""
    return ((record.get("takeaway") or {}).get("kind") == "meaning"
            and all(rel.get("defaultReading", "") is None and rel.get("usefulReadings") == []
                    and rel.get("usefulExamples") == [] for rel in sound_relationships(record)))


def checked_sound_lesson(record, item, *, projecting=False):
    """Extend just the named lesson on build. Verification must see both examples."""
    c = record["character"]
    group, shape = item["soundGroup"], item["soundShape"]
    take = record.get("takeaway") or {}
    parts = [p for p in record["components"] if p.get("id") == group]
    groups = [g for g in record["groups"] if g["id"] == group]
    if (len(parts) != 1 or len(groups) != 1 or parts[0]["groups"] != [group]
            or parts[0]["shape"] != shape or "Sound" not in parts[0]["roles"]
            or groups[0]["attributes"].get("element") != shape
            or groups[0]["strokes"] != parts[0]["strokes"]
            or take.get("kind") != "reading" or take.get("componentID") != group):
        raise ValueError(f"wrong sound occurrence for {c}")
    rel = parts[0].get("readingRelationship") or {}
    rt = item["targetReading"]
    on = katakana(rt)
    if (default_sounds(record) != {on} or rel.get("component") != shape or rel.get("defaultReading") != on
            or on not in (rel.get("usefulReadings") or []) or on not in (rel.get("readings") or [])):
        raise ValueError(f"wrong sound reading for {c}")
    word, reading = item["word"], item["reading"]
    matches = [row for row in (rel.get("readingPattern") or {}).get("examples") or []
               if (row.get("surface"), row.get("reading")) == (word, reading)]
    if (len(matches) != 1 or matches[0].get("character") != c
            or type(matches[0].get("position")) is not int or matches[0]["position"] != word.index(c)
            or matches[0].get("alignedReading") != rt or type(matches[0].get("rank")) is not int
            or matches[0]["rank"] != item["globalRank"]):
        raise ValueError(f"missing exact sound pattern example for {c}")
    # A vacant vocabulary slot can still have an existing component lesson.
    # Only replacements have a previous *card* example.
    old_word, old_reading = item["lessonPair"] if "lessonPair" in item else item["previous"]
    if (old_word, old_reading) == (word, reading):
        raise ValueError(f"duplicate sound example for {c}")
    old = dict(word=old_word, reading=old_reading, kanjiReading=rt)
    new = dict(word=word, reading=reading, kanjiReading=rt)
    if rel.get("usefulExamples") != ([old] if projecting else [old, new]):
        raise ValueError(f"unexpected useful sound examples for {c}")
    if projecting:
        rel["usefulExamples"] = [old, new]


def example(record, item):
    word, reading, rt = item["word"], item["reading"], item["targetReading"]
    if "soundGroup" in item:
        checked_sound_lesson(record, item)
    if item.get("soundLesson") is False:
        if available_for_general_example(record) or meaning_only(record):
            return {"word": word, "reading": reading}
        raise ValueError(f"new sound lesson requires review for {record['character']}")
    if item.get("soundLesson") and default_sounds(record) != {katakana(rt)}:
        raise ValueError(f"conflicting default sound for {record['character']}")
    if item.get("retained") or "wordReadings" in item:
        pair = {"word": word, "reading": reading}
        if item.get("retained"):
            if item.get("inheritedExample") != pair:
                raise ValueError(f"changed retained example for {record['character']}")
            defaults = default_sounds(record)
            if defaults and katakana(rt) not in defaults:
                raise ValueError(f"retained example conflicts with sound evidence for {record['character']}")
            return pair
        if available_for_general_example(record):
            return pair
        # 情 has a historical sound component, but no modern reading lesson.
        # Keep its meaning example only while there is no useful reading to teach.
        if (item.get("inheritedExample") and (record.get("takeaway") or {}).get("kind") == "meaning"
                and not any(rel.get("defaultReading") or rel.get("usefulReadings") or rel.get("usefulExamples")
                            for rel in sound_relationships(record))):
            return pair
        # An active lesson (銅) must still pass the exact useful-example check below.
    if "compoundReadings" in item:
        if not available_for_general_example(record):
            raise ValueError(f"compound example conflicts with sound evidence for {record['character']}")
        return {"word": word, "reading": reading}
    if "kunReading" in item:
        if not (available_for_general_example(record)
                or (item.get("cohort") == "frequent-non-joyo" and meaning_only(record))):
            raise ValueError(f"kun example conflicts with sound evidence for {record['character']}")
        return {"word": word, "reading": reading}
    for rel in sound_relationships(record):
        if rel.get("defaultReading") != katakana(rt):
            continue
        if any((e["word"], e["reading"], e["kanjiReading"]) == (word, reading, rt)
               for e in rel.get("usefulExamples") or []):
            return {"word": word, "reading": reading}
    raise ValueError(f"card vocabulary differs from sound evidence for {record['character']}")


def counts(inherited, selected):
    """Reassemble the original donor from untouched slots and pinned previous pairs."""
    if inherited.keys() & selected.keys():
        raise ValueError("duplicate inherited card vocabulary")
    replaced = {c: item["inheritedExample"] for c, item in selected.items() if "inheritedExample" in item}
    original = json.dumps(inherited | replaced, sort_keys=True, ensure_ascii=False).encode()
    digest = hashlib.sha256(original).hexdigest()
    if digest != INHERITED_SHA256:
        raise ValueError("inherited card vocabulary differs from the pinned donor")
    extra = sum(item.get("cohort") == "frequent-non-joyo" for item in selected.values())
    result = {"cardVocabularyExamples": len(inherited) + len(selected),
              "joyoCardVocabularyAdditions": len(selected) - len(replaced) - extra}
    if extra:
        result[NONJOYO_COUNT] = extra
    replacements = sum("previous" in item for item in selected.values())
    if replacements:
        result[RECALL_COUNT] = replacements
    priority = sum(item.get("priorityAddition", False) for item in selected.values())
    if priority:
        result[PRIORITY_COUNT] = priority
    table = sum(item.get("tableAddition", False) for item in selected.values())
    if table:
        result[TABLE_COUNT] = table
    pattern = sum(item.get("patternAddition", False) for item in selected.values())
    if pattern:
        result[PATTERN_COUNT] = pattern
    for marker, key in (("sceneAddition", SCENE_COUNT), ("revisitedAddition", REVISITED_COUNT)):
        count = sum(item.get(marker, False) for item in selected.values())
        if count:
            result[key] = count
    return result


def combined(conn, on_data, kun_data, standalone_data=None, compound_data=None, expanded_data=None,
             additional_kun_data=None):
    selected = selections(conn, on_data)
    previous = "on"
    previous_data = on_data
    inputs = (kun_data, standalone_data, compound_data, expanded_data, additional_kun_data)
    for mode, data in zip(MODES, inputs, strict=True):
        if data is not None and previous_data is None:
            raise ValueError(f"{mode} vocabulary requires {previous} evidence")
        previous, previous_data = mode, data
        if data is None:
            continue
        additional = selections(conn, data, **{mode: True})
        if selected.keys() & additional.keys():
            raise ValueError("duplicate card vocabulary across selections")
        selected.update(additional)
    return selected


MATCH_ASSET = "mnemonic-examples.json"
MATCH_SHA256 = "488db50cef9658cdb03262f818b0c449b130b70cc62d159bdc5155de08c073a1"
CONTEXT_ASSET = "mnemonic-context.json"
CONTEXT_SHA256 = "9cfbda0e2dda44a7a8ed79e53f73d911af6dba670fb5626b8cd6e2e09793e7be"
READING_ASSET = "mnemonic-readings.json"
READING_SHA256 = "94cb2cc9213503898ade8ffdd9ea1fecafb8c4c95771fa11e0c391b9bf972497"


def mnemonic_target(conn, c):
    rows = conn.execute("""
        SELECT s.target_reference_id, s.target_selector, s.text_revision FROM story s
        JOIN approved_claim a ON a.id=s.claim_id
        WHERE a.kind='mnemonic' AND a.subject_type='character' AND a.subject_literal=?
          AND a.locale='en' AND a.target_language='ja' AND a.status='approved'
          AND a.review_state='approved' AND s.fictional=1 AND s.text_revision=a.text_revision
    """, (c,)).fetchall()
    if len(rows) != 1:
        raise ValueError(f"expected one approved mnemonic for {c}")
    return rows[0]


def check_kun_form(c, item):
    stem, _, ending = item["kunReading"].partition(".")
    if (not re.fullmatch(r"[ぁ-ゖ]+(?:\.[ぁ-ゖ]+)?", item["kunReading"])
            or item["word"] != c + ending or item["reading"] != stem + ending
            or item["readingOffset"] != 0 or item["targetReading"] != stem):
        raise ValueError(f"incorrect mnemonic kun reading for {c}")


def check_nonjoyo(conn, c, item):
    check_kun_form(c, item)
    if not conn.execute("""
        SELECT 1 FROM learner_priority_character p JOIN kanjidic_reading k USING(scalar)
        WHERE p.scalar=? AND p.cohort='frequent-non-joyo' AND k.kind='ja_kun' AND k.reading=?
    """, (ord(c), item["kunReading"])).fetchone():
        raise ValueError(f"missing frequent non-Jōyō character or dictionary kun reading for {c}")
    if mnemonic_target(conn, c) != (item["reference"], item["selector"], item["textRevision"]):
        raise ValueError(f"mnemonic target or wording changed for {c}")
    if (any(type(item.get(key)) is not int or item[key] <= 0
            for key in ("entryID", "sense", "factRow", "globalRank")) or item["globalRank"] > 50_000):
        raise ValueError(f"invalid non-Jōyō vocabulary evidence for {c}")


def scene_binding(conn, c):
    """Bind a selection to the same approved reference, selector and wording."""
    payload = json.dumps(mnemonic_target(conn, c), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def check_reader_word(conn, c, item, *, cohort="frequent-non-joyo", table=False):
    word, reading, target = item["word"], item["reading"], item["targetReading"]
    segments = item["segments"]
    if (word.count(c) != 1 or not re.fullmatch("[ぁ-ゖ]+", reading)
            or "".join(form for form, _ in segments) != word
            or "".join(kana for _, kana in segments) != reading
            or any(not form or not kana or (re.search("[ぁ-ゖ]", form) and form != kana)
                   for form, kana in segments)
            or [c, target] not in segments):
        raise ValueError(f"incorrect reading segments for {c}")
    i = segments.index([c, target])
    if type(item["readingOffset"]) is not int or item["readingOffset"] != sum(len(s[1]) for s in segments[:i]):
        raise ValueError(f"incorrect target reading offset for {c}")
    indexed = item["dictionaryReading"]
    kind = "ja_on" if indexed == katakana(target) else "ja_kun"
    suffix = word.split(c)[1]
    if kind == "ja_kun" and indexed != target and not (
            re.fullmatch("[ぁ-ゖ]+", suffix) and indexed == target + "." + suffix):
        raise ValueError(f"incorrect dictionary form for {c}")
    if not conn.execute("""
        SELECT 1 FROM learner_priority_character p JOIN kanjidic_reading k USING(scalar)
        WHERE p.scalar=? AND p.cohort=? AND k.kind=? AND k.reading=?
    """, (ord(c), cohort, kind, indexed)).fetchone():
        raise ValueError(f"missing {cohort} character or dictionary reading for {c}")
    if scene_binding(conn, c) != item["binding"]:
        raise ValueError(f"mnemonic target or wording changed for {c}")
    ranks = [item[k] for k in ("globalRank", "novelRank") if item[k] is not None]
    if table:
        if cohort != "joyo" or type(item["readingOrdinal"]) is not int:
            raise ValueError(f"invalid Jōyō example locator for {c}")
        check_priority_cohort(conn, c, cohort)
        row = conn.execute("""
            SELECT example_text FROM official_joyo_main_table_reading
            WHERE character_literal=? AND reading_ordinal=? AND is_indented=0
              AND reading_kind=? AND character_reading=?
        """, (c, item["readingOrdinal"], kind[3:], indexed.replace(".", ""))).fetchone()
        if not row or word not in (row[0] or "").split("，"):
            raise ValueError(f"missing exact Jōyō table example for {c}")
    if ((not ranks and not table) or any(type(rank) is not int or not 0 < rank <= 50_000 for rank in ranks)
            or type(item["soundLesson"]) is not bool
            or any(type(item[k]) is not int or item[k] <= 0 for k in ("entryID", "sense", "factRow"))):
        raise ValueError(f"invalid reader vocabulary evidence for {c}")


def nonjoyo_examples(conn, selected, data, *, reader=False):
    pin = READER_SHA256 if reader else NONJOYO_SHA256
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("non-Jōyō vocabulary evidence digest mismatch")
    evidence = json.loads(data)
    if set(evidence["sources"]) != set(READER_SOURCES if reader else NONJOYO_SOURCES):
        raise ValueError("missing non-Jōyō vocabulary source")
    check_sources(conn, evidence)
    additions = {}
    for c, item in evidence["characters"].items():
        if c in selected or "inheritedExample" in item:
            raise ValueError(f"non-Jōyō example needs a vacant slot for {c}")
        if reader:
            check_reader_word(conn, c, item)
        else:
            check_nonjoyo(conn, c, item)
        additions[c] = item | {"cohort": "frequent-non-joyo"}
    return selected | additions


def match_examples(conn, selected, data, *, context=False, readings=False):
    """Check the previous slot and exact approved scene before applying each example."""
    pin = READING_SHA256 if readings else CONTEXT_SHA256 if context else MATCH_SHA256
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("mnemonic example evidence digest mismatch")
    evidence = json.loads(data)
    check_sources(conn, evidence)
    compounds, matches = {}, {}
    for c, row in evidence["characters"].items():
        prior = selected.get(c)
        item = row["example"]
        if row.get("inherited"):
            if not (context or readings) or c in selected or not row["previous"]:
                raise ValueError(f"wrong inherited example slot for {c}")
            word, reading = row["previous"]
            item = item | {"inheritedExample": {"word": word, "reading": reading}}
        elif row["previous"] is None:
            eligible = item["word"] == c if readings else "compoundReadings" in item
            if c in selected or not eligible:
                raise ValueError(f"mnemonic example needs a vacant slot for {c}")
        elif (not prior or not ("compoundReadings" in prior or "kunReading" in prior)
              or [prior["word"], prior["reading"]] != row["previous"]):
            raise ValueError(f"wrong prior example for {c}")
        if mnemonic_target(conn, c) != (row["reference"], row["selector"], row["textRevision"]):
            raise ValueError(f"mnemonic target or wording changed for {c}")
        if readings:
            unchanged = row["previous"] == [item["word"], item["reading"]]
            if bool(item.get("retained")) != unchanged or (unchanged and not row.get("inherited")):
                raise ValueError(f"wrong retained pair for {c}")
            check_reading_spans(conn, c, item)
        elif "compoundReadings" in item:
            compounds[c] = item
        elif row.get("inherited") and "kunReading" not in item:
            # example() also requires this exact word and kana in the sound lesson.
            on = katakana(item["targetReading"])
            check_single_reading(conn, c, item, "on", on, on)
        else:
            # The same replacement set can contain standalone kanji and words with okurigana.
            check_kun_form(c, item)
            check_single_reading(conn, c, item, "kun", item["reading"], item["kunReading"])
        matches[c] = item
    check_compounds(conn, compounds)
    return selected | matches


def recall_examples(conn, selected, data):
    """Bind each replacement to an existing slot, a reviewed scene and exact ruby."""
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != RECALL_SHA256:
        raise ValueError("mnemonic recall evidence digest mismatch")
    evidence = json.loads(data)
    if set(evidence["sources"]) != set(RECALL_SOURCES):
        raise ValueError("missing mnemonic recall source")
    check_sources(conn, evidence)
    for c, item in evidence["characters"].items():
        prior = selected.get(c)
        if (not prior or "inheritedExample" in prior or "cohort" in prior
                or item["previous"] != [prior["word"], prior["reading"]]
                or item["previous"] == [item["word"], item["reading"]]):
            raise ValueError(f"wrong prior recall example for {c}")
        if mnemonic_target(conn, c) != (item["reference"], item["selector"], item["textRevision"]):
            raise ValueError(f"mnemonic target or wording changed for {c}")
        if (any(type(item.get(k)) is not int or item[k] <= 0
                for k in ("entryID", "sense", "globalRank", "factRow")) or item["globalRank"] > 50_000):
            raise ValueError(f"invalid mnemonic recall locator for {c}")
        check_reading_spans(conn, c, item)
        if "soundGroup" in item and prior["targetReading"] != item["targetReading"]:
            raise ValueError(f"changed target sound for {c}")
    return selected | evidence["characters"]


GAP_REPORT = "priority-gaps-35147426.json"
GAP_DIGEST = "d1ed58363967bd3f3e9b2d60428ba5ef57eeab4734609636338d65d3b95bf448"


REFRESH_DIGEST = "6d13ebb3fea2426f69427bcc025d8ac8b1c5353aa91d6c77b9bdf0e13b2e57b7"


def refreshed_bindings(coverage):
    """Keep the original ranked and sense screens immutable across wording reviews."""
    path = coverage / "refreshed-mnemonic-bindings.json"
    raw = path.read_bytes()
    if path.is_symlink() or hashlib.sha256(raw).hexdigest() != REFRESH_DIGEST:
        raise ValueError("mnemonic binding review digest mismatch")
    return json.loads(raw)["characters"]


def refresh_decision(changes, c, original):
    # Only the wording and approval can change. The lexical locator, eligible
    # senses and ranking must still come from the independently pinned report.
    if c not in changes:
        return original
    row = changes[c]
    fields = {"binding", "storyRevision", "reviewer", "rationale"}
    if set(row) != fields | {"priorBinding"} or row["priorBinding"] != original["binding"]:
        raise ValueError(f"wrong source for refreshed mnemonic binding for {c}")
    return original | {field: row[field] for field in fields}


def ranked_candidates(characters, coverage):
    """Reconstruct only the explicitly selected rows of the frozen screening run."""
    if not isinstance(characters, list) or not all(isinstance(c, str) and len(c) == 1 for c in characters):
        raise ValueError("expected a list of single ranked priority characters")
    raw = (coverage / GAP_REPORT).read_bytes()
    if hashlib.sha256(raw).hexdigest() != GAP_DIGEST:
        raise ValueError("priority gap report digest mismatch")
    report = json.loads(raw)
    selected = {}
    changes = refreshed_bindings(coverage)
    for c in characters:
        row = report["characters"].get(c)
        if not row or row["reason"] != "needsReview" or c in selected:
            raise ValueError(f"invalid ranked priority candidate for {c}")
        row = refresh_decision(changes, c, row)
        item = row["firstByRank"]
        selected[c] = {k: value for k, value in item.items() if k not in {"firstApplicableSense", "bestRank"}}
        selected[c].update(cohort=row["cohort"], binding=row["binding"], sense=item["firstApplicableSense"])
    return selected


SENSE_REVIEW = "priority-senses-3b12ec41.json"
SENSE_DIGEST = "477bb5ce720ceead82ffbba6dd6ba3d5b3f92325081b1b05cda70a08003c6f74"


def sense_candidates(coverage, candidates, approved, held):
    """Replay decisions across all matching senses, including previous rejections."""
    raw = (coverage / SENSE_REVIEW).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SENSE_DIGEST:
        raise ValueError("priority sense review digest mismatch")
    report = json.loads(raw)
    choices = report["characters"]
    superseded = report["superseded"].keys()
    selected = {c for c, row in choices.items() if row["choice"] is not None}
    if (report["reference"] != PRIORITY_JMDICT or report["status"] != "reviewed"
            or selected & candidates.keys() != superseded
            or not superseded <= candidates.keys() or superseded & held.keys()
            or (approved.keys() & choices.keys()) != selected):
        raise ValueError("unexpected priority sense decisions")
    additions = {}
    changes = refreshed_bindings(coverage)
    for c in sorted(selected):
        item = refresh_decision(changes, c, choices[c])
        word = item["selected"]
        if (item["locators"][item["choice"]] != [word["factRow"], word["entryID"], word["sense"]]
                or any(approved[c].get(k) != item[k]
                       for k in ("storyRevision", "binding", "reviewer", "rationale"))):
            raise ValueError(f"unreviewed priority sense for {c}")
        additions[c] = word | {"binding": item["binding"]}
    return additions


def reviewed_rows(candidates, review, *, coverage=None):
    approved, held = review["approved"], review["withheld"]
    directory = coverage or Path(__file__).resolve().parents[1] / "data/coverage"
    if "rankedCharacters" in review:
        ranked = ranked_candidates(review["rankedCharacters"], directory)
        if ranked.keys() & candidates.keys() or not ranked.keys() <= approved.keys():
            raise ValueError("duplicate or unreviewed ranked priority choice")
        candidates = candidates | ranked
    if "senseReview" in review:
        if review["senseReview"] != SENSE_REVIEW:
            raise ValueError("unknown priority sense review")
        candidates = candidates | sense_candidates(directory, candidates, approved, held)
    if (review["reference"] != PRIORITY_JMDICT or not review["reviewedAt"]
            or review["proposed"] != len(candidates) or approved.keys() & held.keys()
            or approved.keys() | held.keys() != candidates.keys()):
        raise ValueError("incomplete priority review")
    for c, row in approved.items():
        original = candidates[c]
        if (not row["reviewer"].strip() or not row["rationale"].strip()
                or ("priorRevision" not in original and row["binding"] != original["binding"])
                or any(type(row.get(k)) is not type(value) or row[k] != value
                       for k, value in original.items() if k not in {"priorRevision", "binding"})):
            raise ValueError(f"unreviewed priority choice for {c}")
    return approved


def check_priority_review(conn, approved, rows):
    """Require the exact reviewed story and evidence even on offline builds."""
    if approved.keys() != rows.keys():
        raise ValueError("priority vocabulary differs from the approved set")
    for c, review in approved.items():
        revision = conn.execute("""
            SELECT revision FROM approved_claim WHERE kind='mnemonic' AND locale='en' AND subject_literal=?
        """, (c,)).fetchall()
        if (revision != [(review["storyRevision"],)]
                or any(rows[c].get(key) != value for key, value in review.items()
                       if key not in {"storyRevision", "reviewer", "rationale"})):
            raise ValueError(f"stale priority vocabulary approval for {c}")


def check_priority_cohort(conn, c, cohort):
    if cohort not in ("joyo", "frequent-non-joyo") or not conn.execute("""
        SELECT 1 FROM learner_priority_character WHERE scalar=? AND cohort=?
        AND cohort_position BETWEEN 1 AND CASE WHEN cohort='joyo' THEN 2136 ELSE 1000 END
    """, (ord(c), cohort)).fetchone():
        raise ValueError(f"outside selected priority cohort for {c}")


def priority_examples(conn, selected, data, *, pattern=False, scene=False, revisited=False):
    """Apply additions only to vacant cards in the two reviewed priority cohorts."""
    if sum((scene, pattern, revisited)) > 1:
        raise ValueError("choose one priority vocabulary asset")
    pin, marker = PRIORITY_SHA256, "priorityAddition"
    if pattern:
        pin, marker = PATTERN_SHA256, "patternAddition"
    elif scene:
        pin, marker = SCENE_SHA256, "sceneAddition"
    elif revisited:
        pin, marker = REVISITED_SHA256, "revisitedAddition"
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("priority vocabulary evidence digest mismatch")
    evidence = json.loads(data)
    if set(evidence["sources"]) != set(PRIORITY_SOURCES):
        raise ValueError("missing priority vocabulary source")
    check_sources(conn, evidence)
    additions = {}
    for c, item in evidence["characters"].items():
        if c in selected or "inheritedExample" in item:
            raise ValueError(f"priority example needs a vacant slot for {c}")
        if revisited and set(item) != {
                "word", "reading", "dictionaryReading", "targetReading", "readingOffset", "segments",
                "entryID", "sense", "factRow", "globalRank", "novelRank", "soundLesson", "binding", "cohort"}:
            raise ValueError(f"unexpected revisited vocabulary fields for {c}")
        cohort = item["cohort"]
        check_priority_cohort(conn, c, cohort)
        check_reader_word(conn, c, item, cohort=cohort)
        if scene and ("previous" in item or (not item["soundLesson"] and LESSON_FIELDS.intersection(item))):
            raise ValueError(f"unexpected scene evidence for {c}")
        if pattern or (scene and item["soundLesson"]):
            check_pattern_fields(c, item)
            if item["globalRank"] is None or "previous" in item:
                raise ValueError(f"invalid sound pattern addition for {c}")
        additions[c] = item | {marker: True}
    return selected | additions


def table_examples(conn, selected, data):
    """The exact official example supplies independent support irrespective of rank."""
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != TABLE_SHA256:
        raise ValueError("Jōyō table vocabulary digest mismatch")
    evidence = json.loads(data)
    if set(evidence["sources"]) != set(TABLE_SOURCES):
        raise ValueError("missing Jōyō table vocabulary source")
    check_sources(conn, evidence)
    additions = {}
    for c, item in evidence["characters"].items():
        if c in selected or item.get("cohort") != "joyo" or "inheritedExample" in item:
            raise ValueError(f"Jōyō table example needs a vacant Jōyō slot for {c}")
        check_reader_word(conn, c, item, cohort="joyo", table=True)
        additions[c] = item | {"tableAddition": True}
    return selected | additions


def check_pattern_fields(c, row):
    pair = row.get("lessonPair")
    if (row.get("soundLesson") is not True or row["dictionaryReading"] != katakana(row["targetReading"])
            or row.get("cohort") not in ("joyo", "frequent-non-joyo")
            or not isinstance(pair, list) or len(pair) != 2
            or not all(isinstance(s, str) and s.strip() for s in pair)
            or c not in pair[0] or pair == [row["word"], row["reading"]]
            or not isinstance(row.get("soundShape"), str) or not row["soundShape"].strip()
            or not isinstance(row.get("soundGroup"), str)
            or not re.fullmatch(rf"kvg:{ord(c):05x}-g[1-9][0-9]*", row["soundGroup"])):
        raise ValueError(f"invalid sound pattern decision for {c}")


def table_decisions(root):
    return choice_decisions(root, pattern=False)


def choice_decisions(root, *, pattern=False, scene=False, revisited=False):
    if sum((scene, pattern, revisited)) > 1:
        raise ValueError("choose one review packet")
    if revisited:
        name, digest = REVISITED_REVIEW, REVISITED_REVIEW_SHA256
    elif scene:
        name, digest = SCENE_REVIEW, SCENE_REVIEW_SHA256
    else:
        name, digest = (PATTERN_REVIEW, PATTERN_REVIEW_SHA256) if pattern else (TABLE_REVIEW, TABLE_REVIEW_SHA256)
    path = root / "data/coverage" / name
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"{name} review digest mismatch")
    decisions = yamlio.load(path)
    if (not isinstance(decisions, dict) or set(decisions) != {"reviewedAt", "reference", "approved"}
            or decisions["reference"] != PRIORITY_JMDICT
            or not isinstance(decisions["approved"], dict) or not decisions["approved"]
            or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", str(decisions["reviewedAt"]))):
        raise ValueError(f"invalid review in {name}")
    fields = {"word", "reading", "targetReading", "dictionaryReading", "factRow", "entryID", "sense",
              "soundLesson", "reviewer", "rationale", "storyRevision", "binding"}
    by_cohort = pattern or scene or revisited
    fields |= {"cohort"} if by_cohort else {"readingOrdinal"}
    numbers = ("factRow", "entryID", "sense") if by_cohort else ("factRow", "entryID", "sense", "readingOrdinal")
    for c, row in decisions["approved"].items():
        if not isinstance(row, dict):
            raise ValueError(f"expected a decision for {c} in {name}")
        extended = pattern or (scene and row.get("soundLesson") is True)
        expected = fields | LESSON_FIELDS if extended else fields
        if (len(c) != 1 or set(row) != expected
                or (by_cohort and row["cohort"] not in ("joyo", "frequent-non-joyo"))
                or not all(isinstance(row[k], str) and row[k].strip() for k in (
                    "reviewer", "rationale", "word", "reading", "targetReading", "dictionaryReading"))
                or not all(isinstance(row[k], str) and re.fullmatch("[a-f0-9]{64}", row[k])
                           for k in ("storyRevision", "binding"))
                or type(row["soundLesson"]) is not bool
                or any(type(row[k]) is not int or row[k] < 1 for k in numbers)):
            raise ValueError(f"invalid decision for {c} in {name}")
        if extended:
            check_pattern_fields(c, row)
    if revisited:
        check_revisited_choices(path.parent, decisions["approved"])
    return decisions["approved"]


def check_revisited_choices(directory, approved):
    """An earlier hold can only be revisited at one of its exact screened locators."""
    raw = (directory / SENSE_REVIEW).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SENSE_DIGEST:
        raise ValueError("priority sense review digest mismatch")
    earlier = json.loads(raw)["characters"]
    for c, row in approved.items():
        locator = [row["factRow"], row["entryID"], row["sense"]]
        prior = earlier.get(c)
        if not prior or prior["choice"] is not None or locator not in prior["locators"]:
            raise ValueError(f"no prior hold at this sense for {c}")


def install(conn, root):
    files = {name: (root / "data/learner" / name).read_bytes() for name in ALL_ASSETS}
    selected = combined(conn, *(files[name] for name in ALL_ASSETS))
    conn.executemany("INSERT INTO asset VALUES (?,?)", files.items())
    for name in (MATCH_ASSET, CONTEXT_ASSET, READING_ASSET):
        data = (root / "data/learner" / name).read_bytes()
        conn.execute("INSERT INTO asset VALUES (?,?)", (name, data))
        selected = match_examples(conn, selected, data, context=name == CONTEXT_ASSET, readings=name == READING_ASSET)
    for name in (NONJOYO_ASSET, READER_ASSET):
        data = (root / "data/learner" / name).read_bytes()
        conn.execute("INSERT INTO asset VALUES (?,?)", (name, data))
        selected = nonjoyo_examples(conn, selected, data, reader=name == READER_ASSET)
    data = (root / "data/learner" / RECALL_ASSET).read_bytes()
    conn.execute("INSERT INTO asset VALUES (?,?)", (RECALL_ASSET, data))
    selected = recall_examples(conn, selected, data)
    data = (root / "data/learner" / PRIORITY_ASSET).read_bytes()
    result = priority_examples(conn, selected, data)
    coverage = root / "data/coverage"
    candidates = json.loads((coverage / "priority-vocabulary-2026-12-26.json").read_bytes())["candidates"]
    decisions = json.loads((coverage / "priority-review-2026-12-26.json").read_bytes())
    check_priority_review(conn, reviewed_rows(candidates, decisions, coverage=coverage), json.loads(data)["characters"])
    conn.execute("INSERT INTO asset VALUES (?,?)", (PRIORITY_ASSET, data))
    data = (root / "data/learner" / TABLE_ASSET).read_bytes()
    result = table_examples(conn, result, data)
    check_priority_review(conn, table_decisions(root), json.loads(data)["characters"])
    conn.execute("INSERT INTO asset VALUES (?,?)", (TABLE_ASSET, data))
    for name, options in ((PATTERN_ASSET, {"pattern": True}), (SCENE_ASSET, {"scene": True}),
                          (REVISITED_ASSET, {"revisited": True})):
        data = (root / "data/learner" / name).read_bytes()
        result = priority_examples(conn, result, data, **options)
        check_priority_review(conn, choice_decisions(root, **options), json.loads(data)["characters"])
        conn.execute("INSERT INTO asset VALUES (?,?)", (name, data))
    return result


def project(records, selected):
    inherited = {c: r["example"] for c, r in records.items() if r.get("example") is not None}
    for c, item in selected.items():
        if "inheritedExample" in item:
            if inherited.pop(c, None) != item["inheritedExample"]:
                raise ValueError(f"wrong inherited example for {c}")
        elif c in inherited or c not in records:
            raise ValueError(f"card vocabulary needs a vacant slot for {c}")
    result = counts(inherited, selected)
    for c, item in selected.items():
        if "soundGroup" in item:
            checked_sound_lesson(records[c], item, projecting=True)
        records[c]["example"] = example(records[c], item)
    return result


def verification_inputs(conn, manifest):
    slots = ",".join("?" for _ in ALL_ASSETS)
    files = dict(conn.execute(f"""
        SELECT name, CASE WHEN length(data) BETWEEN 1 AND 131072 THEN data END
        FROM asset WHERE name IN ({slots})
    """, ALL_ASSETS))
    names = (MATCH_ASSET, CONTEXT_ASSET, READING_ASSET, NONJOYO_ASSET, READER_ASSET, RECALL_ASSET,
             PRIORITY_ASSET, TABLE_ASSET, PATTERN_ASSET, SCENE_ASSET, REVISITED_ASSET)
    marks = ",".join("?" for _ in names)
    overlays = dict(conn.execute(f"""
        SELECT name, CASE WHEN length(data) BETWEEN 1 AND 131072 THEN data END
        FROM asset WHERE name IN ({marks})
    """, names))
    if (REVISITED_ASSET in overlays) != (REVISITED_COUNT in manifest):
        raise ValueError("revisited evidence and count must occur together")
    if (SCENE_ASSET in overlays) != (SCENE_COUNT in manifest):
        raise ValueError("scene evidence and count must occur together")
    if (PATTERN_ASSET in overlays) != (PATTERN_COUNT in manifest):
        raise ValueError("sound pattern evidence and count must occur together")
    if (TABLE_ASSET in overlays) != (TABLE_COUNT in manifest):
        raise ValueError("Jōyō table vocabulary evidence and count must occur together")
    if (PRIORITY_ASSET in overlays) != (PRIORITY_COUNT in manifest):
        raise ValueError("priority vocabulary evidence and count must occur together")
    if (RECALL_ASSET in overlays) != (RECALL_COUNT in manifest):
        raise ValueError("mnemonic recall evidence and count must occur together")
    if READER_ASSET in overlays and NONJOYO_ASSET not in overlays:
        raise ValueError("reader vocabulary requires earlier non-Jōyō examples")
    if (NONJOYO_ASSET in overlays) != (NONJOYO_COUNT in manifest):
        raise ValueError("non-Jōyō vocabulary evidence and count must occur together")
    if ASSET not in files:
        if files or overlays or any(k in manifest for k in COUNT_FIELDS):
            raise ValueError("missing card vocabulary evidence")
        return None
    for mode, name in zip(MODES, ALL_ASSETS[1:], strict=True):
        if name in files and files[name] is None:
            raise ValueError(f"invalid {mode} vocabulary evidence size")
    selected = combined(conn, *(files.get(name) for name in ALL_ASSETS))
    if any(type(manifest.get(k)) is not int for k in COUNT_FIELDS):
        raise ValueError("missing card vocabulary counts")
    if MATCH_ASSET in overlays:
        selected = match_examples(conn, selected, overlays[MATCH_ASSET])
    if CONTEXT_ASSET in overlays:
        if MATCH_ASSET not in overlays:
            raise ValueError("mnemonic context requires earlier matches")
        selected = match_examples(conn, selected, overlays[CONTEXT_ASSET], context=True)
    if READING_ASSET in overlays:
        if CONTEXT_ASSET not in overlays:
            raise ValueError("mnemonic readings require context")
        selected = match_examples(conn, selected, overlays[READING_ASSET], readings=True)
    if NONJOYO_ASSET in overlays:
        if READING_ASSET not in overlays:
            raise ValueError("non-Jōyō vocabulary requires mnemonic readings")
        previous = len(selected)
        selected = nonjoyo_examples(conn, selected, overlays[NONJOYO_ASSET])
        if READER_ASSET in overlays:
            selected = nonjoyo_examples(conn, selected, overlays[READER_ASSET], reader=True)
        nonjoyo = len(selected) - previous
    if RECALL_ASSET in overlays:
        if READER_ASSET not in overlays:
            raise ValueError("mnemonic recall requires the previous vocabulary layers")
        selected = recall_examples(conn, selected, overlays[RECALL_ASSET])
        if type(manifest[RECALL_COUNT]) is not int or manifest[RECALL_COUNT] != sum(
                "previous" in item for item in selected.values()):
            raise ValueError("incorrect mnemonic recall count")
    if PRIORITY_ASSET in overlays:
        if RECALL_ASSET not in overlays:
            raise ValueError("priority vocabulary requires the previous vocabulary layers")
        previous = len(selected)
        selected = priority_examples(conn, selected, overlays[PRIORITY_ASSET])
        if type(manifest[PRIORITY_COUNT]) is not int or manifest[PRIORITY_COUNT] != len(selected) - previous:
            raise ValueError("incorrect priority vocabulary count")
    if TABLE_ASSET in overlays:
        if PRIORITY_ASSET not in overlays:
            raise ValueError("Jōyō table vocabulary requires previous layers")
        previous = len(selected)
        selected = table_examples(conn, selected, overlays[TABLE_ASSET])
        if type(manifest[TABLE_COUNT]) is not int or manifest[TABLE_COUNT] != len(selected) - previous:
            raise ValueError("incorrect Jōyō table vocabulary count")
    if PATTERN_ASSET in overlays:
        if TABLE_ASSET not in overlays:
            raise ValueError("sound pattern vocabulary requires previous layers")
        previous = len(selected)
        selected = priority_examples(conn, selected, overlays[PATTERN_ASSET], pattern=True)
        if type(manifest[PATTERN_COUNT]) is not int or manifest[PATTERN_COUNT] != len(selected) - previous:
            raise ValueError("incorrect sound pattern count")
    if SCENE_ASSET in overlays:
        if PATTERN_ASSET not in overlays:
            raise ValueError("scene vocabulary requires previous layers")
        previous = len(selected)
        selected = priority_examples(conn, selected, overlays[SCENE_ASSET], scene=True)
        if type(manifest[SCENE_COUNT]) is not int or manifest[SCENE_COUNT] != len(selected) - previous:
            raise ValueError("incorrect scene vocabulary count")
    if REVISITED_ASSET in overlays:
        if SCENE_ASSET not in overlays:
            raise ValueError("revisited vocabulary requires previous layers")
        previous = len(selected)
        selected = priority_examples(conn, selected, overlays[REVISITED_ASSET], revisited=True)
        if type(manifest[REVISITED_COUNT]) is not int or manifest[REVISITED_COUNT] != len(selected) - previous:
            raise ValueError("incorrect revisited vocabulary count")
    if NONJOYO_ASSET in overlays:
        markers = ("priorityAddition", "patternAddition", "sceneAddition", "revisitedAddition")
        nonjoyo += sum(any(row.get(key) for key in markers) and row["cohort"] == "frequent-non-joyo"
                       for row in selected.values())
        if type(manifest[NONJOYO_COUNT]) is not int or manifest[NONJOYO_COUNT] != nonjoyo:
            raise ValueError("incorrect non-Jōyō vocabulary count")
    return selected
