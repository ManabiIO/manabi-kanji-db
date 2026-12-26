"""Generate individual kanji compound-reading evidence from pinned inputs.

Run from the Manabi Kanji DB checkout with:
python -m scripts.build_compound_reading_usage LEARNER.sqlite READING_FACTS.json.gz JMdict_e.gz OUTPUT.json
"""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass, field
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import unicodedata
import xml.etree.ElementTree as ET
import zlib

from kanjidb import yamlio
from kanjidb.learner_metadata import COMPOUND_SOURCE_REFERENCES, reading_frequency


JMDICT_AUDIT_REFERENCE = COMPOUND_SOURCE_REFERENCES["qualifiedSense"]
FACTS_SHA256 = "de196aeef216c8a76445749c693175b111d1055e9d5cdfde7f4e4658029674a4"
FACT_INPUTS = {
    "jiten-global.csv": "globalRank",
    "jiten-novel.csv": "novelRank",
    "JMdict_e.gz": "permittedPair",
    "JmdictFurigana-2.3.1+2026-10-25.json.zip": "alignedReading",
}
RANK_LIMIT = 50_000
RANKS = ("globalRank", "novelRank")
OLD_SPELLING = {"word containing out-dated kanji or kanji usage", "rarely used kanji form", "search-only kanji form"}
OLD_READING = {"out-dated or obsolete kana usage", "rarely used kana form", "search-only kana form"}
OLD_SENSE = {"archaic", "archaism", "obsolete term"}
SAMPLE = ("Exact JMdict spelling and reading pairs for all-kanji words with one occurrence of the target glyph. "
          "Exclude archaic, obsolete, rare, and search-only forms using the later JMdict audit. "
          "Require adequate single-character furigana coverage and the same qualifier in the top 50,000 "
          "Jiten global and novel samples. Counts are distinct ranked dictionary forms.")
SOURCES = [
    {"name": "Jiten frequency data", "url": "https://jiten.moe/frequency-dictionaries"},
    {"name": "JMdict", "url": "https://www.edrdg.org/jmdict/j_jmdict.html"},
    {"name": "JmdictFurigana", "url": "https://github.com/Doublevil/JmdictFurigana"},
]


def hiragana(text):
    return "".join(chr(ord(char) - 96) if "ァ" <= char <= "ヶ" else char for char in text)


def katakana(text):
    return "".join(chr(ord(char) + 96) if "ぁ" <= char <= "ゖ" else char for char in text)


def reading_selections(database):
    query = """
        SELECT g.scalar, b.id, g.byte_offset, g.byte_length, b.payload, k.payload
        FROM explainer_glyph g
        JOIN explainer_block b ON b.id=g.block_id
        JOIN kanjidic_glyph k ON k.scalar=g.scalar
        WHERE g.scalar IN (SELECT scalar FROM component_membership WHERE role='Sound')
        ORDER BY b.id, g.byte_offset
    """
    selections = {}
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as connection:
        last_id, block = None, b""
        for scalar, block_id, offset, length, compressed, kanjidic in connection.execute(query):
            if block_id != last_id:
                block = zlib.decompress(compressed, -15)
                last_id = block_id
            record = json.loads(block[offset:offset + length])
            entry = json.loads(zlib.decompress(kanjidic, -15))
            groups = (entry.get("readingMeaning") or {}).get("groups", [])
            readings = {hiragana(r["value"]) for group in groups for r in group["readings"] if r["type"] == "ja_on"}
            readings.update(map(hiragana, entry.get("additionalOnyomi") or []))
            useful = set()
            for component in record["components"]:
                if "Sound" in component["roles"]:
                    hints = (component.get("readingRelationship") or {}).get("usefulReadings") or []
                    if len(hints) == 1 and hiragana(hints[0]) in readings:
                        useful.add(hiragana(hints[0]))
            if useful:
                selections[chr(scalar)] = (readings, useful)
    return selections


def current_pairs(xml, candidates, *, with_locators=False, preferred_senses=None):
    """A selected entry and sense must still pass spelling, reading and modern usage checks."""
    preferred_senses = preferred_senses or {}
    modern = {}
    for pair, locator in current_senses(xml, candidates):
        if pair not in modern and preferred_senses.get(pair) in (None, locator):
            modern[pair] = locator
    return modern if with_locators else set(modern)


def current_senses(xml, candidates):
    """Yield every eligible (spelling, reading) and (entry, sense) in source order."""
    surfaces = {surface for surface, _ in candidates}
    parser = ET.iterparse(xml, events=("start", "end"))
    _, root = next(parser)
    for event, entry in parser:
        if event != "end" or entry.tag != "entry":
            continue
        spellings = {
            group.findtext("keb") for group in entry.findall("k_ele")
            if group.findtext("keb") in surfaces and not OLD_SPELLING.intersection(
                tag.text for tag in group.findall("ke_inf"))
        }
        if spellings:
            senses = [
                (number, {tag.text for tag in sense.findall("stagk")}, {tag.text for tag in sense.findall("stagr")})
                for number, sense in enumerate(entry.findall("sense"), start=1)
                if not OLD_SENSE.intersection(tag.text for tag in sense.findall("misc"))
            ]
            for reading in entry.findall("r_ele"):
                if reading.find("re_nokanji") is not None or OLD_READING.intersection(
                        tag.text for tag in reading.findall("re_inf")):
                    continue
                kana = reading.findtext("reb")
                allowed = {tag.text for tag in reading.findall("re_restr")}
                for surface in (spellings & allowed if allowed else spellings):
                    pair = surface, kana
                    if pair in candidates:
                        for number, written, heard in senses:
                            if (not written or surface in written) and (not heard or kana in heard):
                                yield pair, (entry.findtext("ent_seq"), number)
        root.clear()


def can_geminate(base, observed, following):
    if not base or not observed.endswith("っ") or observed[:-1] != base[:-1] or not following:
        return False
    consonant = following[0]
    return (
        base[-1] in "つち" and consonant in "かきくけこさしすせそたちつてとはひふへほぱぴぷぺぽ"
        or base[-1] in "くき" and consonant in "かきくけこ"
    )


@dataclass
class Cohort:
    candidate: int = 0
    aligned: int = 0
    forms: Counter = field(default_factory=Counter)
    examples: dict = field(default_factory=dict)

    def add(self, word, observed, matches, rank):
        self.candidate += 1
        if not observed:
            return
        self.aligned += 1
        if matches:
            self.forms[observed] += 1
            self.examples.setdefault(observed, []).append((rank, word["surface"], word["reading"]))

    def sample(self, forms):
        return {
            "candidateCount": self.candidate,
            "alignedCount": self.aligned,
            "forms": {katakana(form): self.forms[form] for form in forms},
        }

    def qualifier(self, forms):
        return reading_frequency(sum(self.forms[form] for form in forms), self.candidate, self.aligned)


def samples(facts, audit, selections):
    admitted = [
        (row, word) for row, word in enumerate(facts, start=1)
        if any(0 < (word[name] or 0) <= RANK_LIMIT for name in RANKS)
        and len(word["surface"]) >= 2
        and all(char == "々" or unicodedata.name(char, "").startswith("CJK UNIFIED IDEOGRAPH-")
                for char in word["surface"])
        and any(char in selections for char in word["surface"])
    ]
    modern = current_pairs(audit, {(word["surface"], word["reading"]) for _, word in admitted}, with_locators=True)
    rows = defaultdict(list)
    measurements = defaultdict(lambda: (Cohort(), Cohort()))
    for row, word in admitted:
        surface = word["surface"]
        if (surface, word["reading"]) not in modern:
            continue
        segments = word["segments"] if word["alignmentStatus"] == "unique" else []
        segments = segments or []
        for char in (set(surface) & selections.keys()):
            if surface.count(char) != 1:
                continue
            index = next((i for i, (glyph, _) in enumerate(segments) if glyph == char), None)
            observed = segments[index][1] if index is not None else ""
            following = segments[index + 1][1] if index is not None and index + 1 < len(segments) else ""
            inventory, useful = selections[char]
            parents = [base for base in inventory if can_geminate(base, observed, following)] if observed not in inventory else []
            for reading in useful:
                matches = observed == reading or parents == [reading]
                entry, sense = modern[surface, word["reading"]]
                rows[char, reading].append({
                    "factRow": row, "word": surface, "reading": word["reading"],
                    **{key: word[key] if 0 < (word[key] or 0) <= RANK_LIMIT else None for key in RANKS},
                    "entryID": entry, "qualifiedSense": sense,
                    "alignedReading": katakana(observed) if observed else None,
                    "matchingForm": katakana(observed) if matches else None,
                })
                for key, cohort in zip(RANKS, measurements[char, reading]):
                    rank = word[key]
                    if rank and 0 < rank <= RANK_LIMIT:
                        cohort.add(word, observed, matches, rank)

    result = defaultdict(list)
    for (character, base), (global_, novel) in sorted(measurements.items()):
        if not global_.forms[base] or not novel.forms[base]:
            continue
        forms = [base] + sorted((global_.forms.keys() & novel.forms.keys()) - {base})
        qualifier = global_.qualifier(forms)
        if not qualifier or qualifier != novel.qualifier(forms):
            continue
        counted_forms = {katakana(form) for form in forms}
        for row in rows[character, base]:
            if row["matchingForm"] not in counted_forms:
                row["matchingForm"] = None
        examples = [
            {"word": word, "reading": reading, "surfaceForm": katakana(form)}
            for form in forms
            for _, word, reading in sorted(global_.examples[form])[:2 if len(forms) == 1 else 1]
        ]
        result[character].append({
            "reading": katakana(base),
            **global_.sample(forms),
            "examples": examples,
            "novelSample": novel.sample(forms),
            "cohortRows": rows[character, base],
        })
    return dict(result)


def load_lexical_audit(path, reference):
    archive = path.read_bytes()
    digest = hashlib.sha256(archive).hexdigest()
    if digest != reference["snapshotHash"]:
        raise ValueError(f"JMdict audit archive does not match reference {reference['id']}: {digest}")
    try:
        xml = gzip.decompress(archive)
    except (OSError, EOFError, zlib.error) as exc:
        raise ValueError("expected a gzipped JMdict XML archive") from exc
    if not xml.startswith(b"<?xml"):
        raise ValueError("JMdict archive must contain XML")
    return BytesIO(xml), {
        "url": reference["url"],
        "archiveSHA256": digest,
        "xmlSHA256": hashlib.sha256(xml).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("learner", "facts", "audit", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.learner = args.learner.resolve(strict=True)
    output = args.output.absolute()
    if output.resolve() != output or any(output == source.resolve() for source in (args.learner, args.facts, args.audit)):
        parser.error("use a distinct output file without symlink components")
    registry = Path(__file__).resolve().parents[1] / "sources" / "registry.yaml"
    references = {item["id"]: item for item in yamlio.load(registry)["references"]}
    reference = references[JMDICT_AUDIT_REFERENCE]
    try:
        lexical_audit, audit_input = load_lexical_audit(args.audit, reference)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    facts = args.facts.read_bytes()
    if hashlib.sha256(facts).hexdigest() != FACTS_SHA256:
        parser.error("normalized reading facts do not match the pinned archive")
    normalized = json.loads(gzip.decompress(facts))
    pins = {name: references[COMPOUND_SOURCE_REFERENCES[role]]["snapshotHash"] for name, role in FACT_INPUTS.items()}
    if normalized["sourceHashes"] != pins:
        parser.error("normalized reading facts disagree with the registered input snapshots")
    with args.learner.open("rb") as database:
        learner_sha = hashlib.file_digest(database, "sha256").hexdigest()
    payload = {
        "version": 3,
        "sample": SAMPLE,
        "normalizedFactsSHA256": hashlib.sha256(facts).hexdigest(),
        "sourceReferences": COMPOUND_SOURCE_REFERENCES,
        "sources": SOURCES,
        "inputs": {
            "jmdictAuditXML": audit_input,
            "learnerInputSHA256": learner_sha,
        },
        "characters": samples(normalized["pairs"], lexical_audit,
                              reading_selections(args.learner)),
    }
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
