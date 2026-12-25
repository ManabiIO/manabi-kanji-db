"""Lossless KANJIDIC2 fields plus the Reader reading presentation overlay."""
from __future__ import annotations

import gzip
import hashlib
import json
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

SHA256 = "65f1fd6bac364ceab956b4b3716a9951edf89308e4ec43afdd91d7984e9034b4"
VERSION = "2026-332"
SCHEMA = """
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE kanjidic_glyph(scalar INTEGER PRIMARY KEY,decoded_size INTEGER NOT NULL CHECK(decoded_size BETWEEN 1 AND 65536),
                            payload BLOB NOT NULL);
CREATE TABLE kanjidic_reading(reading TEXT NOT NULL,kind TEXT NOT NULL,
    scalar INTEGER NOT NULL REFERENCES kanjidic_glyph(scalar),PRIMARY KEY(reading,kind,scalar)) WITHOUT ROWID;
CREATE TABLE kanjidic_classical_radical(
    scalar INTEGER PRIMARY KEY REFERENCES kanjidic_glyph(scalar),
    radical_number INTEGER NOT NULL CHECK(radical_number BETWEEN 1 AND 214)
) STRICT;
CREATE INDEX kanjidic_by_classical_radical ON kanjidic_classical_radical(radical_number, scalar);
"""


def deflate_raw(raw: bytes | bytearray) -> bytes:
    """Compress raw RFC 1951 DEFLATE bytes, preferring libdeflate level 12 when installed."""
    try:
        import deflate  # type: ignore[import-not-found]
    except ImportError:
        deflater = zlib.compressobj(level=9, wbits=-15)
        return deflater.compress(raw) + deflater.flush()
    return deflate.deflate_compress(bytes(raw), compresslevel=12)


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def optional_int(node, key):
    text = node.findtext(key)
    return int(text) if text is not None else None


def reference(node):
    item = {"type": node.attrib["dr_type"], "value": node.text}
    if "m_vol" in node.attrib and "m_page" in node.attrib:
        item["morohashi"] = {"volume": int(node.attrib["m_vol"]), "page": int(node.attrib["m_page"])}
    return item


def character_record(entry):
    literal = entry.findtext("literal")
    codes = [{"type": n.attrib["cp_type"], "value": n.text} for n in entry.findall("codepoint/cp_value")]
    if not literal or len(literal) != 1 or not any(c["type"] == "ucs" and int(c["value"], 16) == ord(literal) for c in codes):
        raise ValueError(f"invalid literal/UCS identity for {literal}")
    misc = entry.find("misc")
    rm = entry.find("reading_meaning")
    groups = []
    for g in entry.findall("reading_meaning/rmgroup"):
        groups.append({
            "readings": [{"type": n.attrib["r_type"], "onType": n.get("on_type"),
                          "status": n.get("r_status"), "value": n.text} for n in g.findall("reading")],
            "meanings": [{"lang": n.get("m_lang", "en"), "value": n.text} for n in g.findall("meaning")],
        })
    return {
        "literal": literal, "codepoints": codes,
        "radicals": [{"type": n.attrib["rad_type"], "value": int(n.text)} for n in entry.findall("radical/rad_value")],
        "misc": {
            "grade": optional_int(misc, "grade"), "strokeCounts": [int(n.text) for n in misc.findall("stroke_count")],
            "variants": [{"type": n.attrib["var_type"], "value": n.text} for n in misc.findall("variant")],
            "frequency": optional_int(misc, "freq"), "radicalNames": [n.text for n in misc.findall("rad_name")],
            # This KANJIDIC field is the former four-level test.
            "jlptLevel": optional_int(misc, "jlpt"),
        },
        "dictionaryReferences": [reference(n) for n in entry.findall("dic_number/dic_ref")],
        "queryCodes": [{"type": n.attrib["qc_type"], "skipMisclassification": n.get("skip_misclass"),
                        "value": n.text} for n in entry.findall("query_code/q_code")],
        "readingMeaning": {"groups": groups, "nanori": [n.text for n in rm.findall("nanori")]} if rm is not None else None,
    }


def classical_radical(record):
    values = [r["value"] for r in record.get("radicals", []) if r["type"] == "classical"]
    if len(values) != 1 or type(values[0]) is not int or not 1 <= values[0] <= 214:
        raise ValueError(f"{record['literal']}: expected one KANJIDIC2 classical radical number")
    return values[0]


def pinned_xml(archive: Path) -> ET.Element:
    with archive.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != SHA256:
            raise ValueError("unexpected KANJIDIC2 archive; use the pinned snapshot")
        source.seek(0)
        with gzip.GzipFile(fileobj=source) as stream:
            doc = ET.parse(stream).getroot()
    if doc.tag != "kanjidic2" or doc.findtext("header/database_version") != VERSION:
        raise ValueError("unexpected KANJIDIC2 edition")
    return doc


def english_meaning_positions(doc: ET.Element) -> set[tuple[str, int, int]]:
    """One-based XML positions include intervening non-English meanings."""
    return {
        (entry.findtext("literal"), group_number, number)
        for entry in doc.findall("character")
        for group_number, group in enumerate(entry.findall("reading_meaning/rmgroup"), 1)
        for number, meaning in enumerate(group.findall("meaning"), 1)
        if meaning.get("m_lang", "en") == "en" and (meaning.text or "").strip()
    }


def import_baseline(conn, archive: Path, display: dict, *, ranked_characters=None):
    doc = pinned_xml(archive)
    literals = set()
    languages = set()
    for entry in sorted(doc.findall("character"), key=lambda n: ord(n.findtext("literal"))):
        record = character_record(entry)
        literal = record["literal"]
        scalar = ord(literal)
        if literal in literals:
            raise ValueError(f"duplicate KANJIDIC2 entry for {literal}")
        literals.add(literal)
        if ranked_characters is not None and record["misc"]["frequency"] is not None:
            ranked_characters.add(literal)
        record.update(display.get(literal, {}))
        raw = compact_json(record).encode("utf-8")
        packed = deflate_raw(raw)
        conn.execute("INSERT INTO kanjidic_glyph VALUES (?,?,?)", (scalar, len(raw), packed))
        family = classical_radical(record)
        conn.execute("INSERT INTO kanjidic_classical_radical VALUES (?,?)", (scalar, family))
        readings = {}
        rm = record["readingMeaning"] or {}
        for group in rm.get("groups", []):
            languages.update(m["lang"] for m in group["meanings"])
            for reading in group["readings"]:
                if reading["type"] in ("ja_on", "ja_kun"):
                    readings.setdefault(reading["type"], []).append(reading["value"])
        readings["nanori"] = rm.get("nanori", [])
        for key, kind in (("additionalOnyomi", "ja_on"), ("additionalKunyomi", "ja_kun")):
            readings.setdefault(kind, []).extend(record.get(key, []))
        for kind, values in readings.items():
            conn.executemany("INSERT INTO kanjidic_reading VALUES (?,?,?)",
                             [(value, kind, scalar) for value in dict.fromkeys(values)])
    metadata = {"fileVersion": int(doc.findtext("header/file_version")), "databaseVersion": VERSION,
                "dictDate": doc.findtext("header/date_of_creation"), "version": "1",
                "languages": sorted(languages), "jlptScale": "pre-2010", "sourceSHA256": SHA256}
    conn.execute("INSERT INTO metadata VALUES ('kanjidic',?)", (compact_json(metadata),))
    return literals
