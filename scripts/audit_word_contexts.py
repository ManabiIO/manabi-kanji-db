"""Replay the selected whole-word locators against the pinned JMdict_e.gz.

Run with python -m scripts.audit_word_contexts JMdict_e.gz. This never approves
an editorial gloss or treats dictionary lookup aliases as usable spellings.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

from kanjidb import word_context as wc
from scripts.build_compound_reading_usage import OLD_READING, OLD_SENSE, load_lexical_audit


def values(element, key):
    return {tag.text for tag in element.findall(key)}


def check_entry(entry, item, spelling=None):
    """A keb and reb coexisting in an entry is insufficient. Check both restriction lists."""
    word, kana, index = item["word"], item["reading"], item["sense"]
    forms = {k.findtext("keb"): values(k, "ke_inf") for k in entry.findall("k_ele")}
    search = "search-only kanji form"
    if word not in forms or search in forms[word]:
        raise ValueError("missing or search-only display spelling")
    if item["lookupKey"] and search not in forms.get(item["lookupKey"], set()):
        raise ValueError("lookup key must be search-only in the same entry")
    keys = {word}
    if item["lookupKey"]:
        keys.add(item["lookupKey"])
    if spelling is not None:
        wc.validate_spelling(word, spelling, item)
        if spelling["kind"] == "spelling":
            form = spelling["form"]
            if form not in forms or forms[form]:
                raise ValueError("alternate spelling must be an unflagged keb in this entry")
            keys.add(form)
    allowed = [r for r in entry.findall("r_ele") if r.findtext("reb") == kana
               and r.find("re_nokanji") is None and not OLD_READING.intersection(values(r, "re_inf"))
               and (not values(r, "re_restr") or keys <= values(r, "re_restr"))]
    if len(allowed) != 1:
        raise ValueError("unavailable or restricted reading")
    senses = entry.findall("sense")
    if not 1 <= index <= len(senses):
        raise ValueError("missing sense")
    sense = senses[index - 1]
    misc = values(sense, "misc")
    if (OLD_SENSE.intersection(misc) or (values(sense, "stagk") and not keys <= values(sense, "stagk"))
            or (values(sense, "stagr") and kana not in values(sense, "stagr"))):
        raise ValueError("obsolete or restricted sense")
    if item.get("authorType") == "project" and item["gloss"] not in values(sense, "gloss"):
        raise ValueError("verbatim project gloss does not match the selected sense")
    labels = forms[word] | values(allowed[0], "re_inf") | misc
    tags = sorted({wc.TAGS[label] for label in labels if label in wc.TAGS})
    if tags != item["usage"]:
        raise ValueError(f"expected usage flags {tags}")


def audit(rows, archive, spellings):
    expected = wc.spelling_subjects(rows)
    if expected != spellings.keys():
        raise ValueError(f"spelling replay mismatch: {sorted(expected ^ spellings.keys())}")
    _, url, _, digest = wc.REFERENCES[wc.JMDICT]
    xml, _ = load_lexical_audit(archive, {"id": wc.JMDICT, "url": url, "snapshotHash": digest})
    pending = defaultdict(dict)
    manual = []
    for c, item in rows.items():
        if item["reference"] == wc.JMDICT:
            pending[str(item["entryID"])][c] = item
        else:
            manual.append(c)
    errors = {}
    parser = ET.iterparse(xml, events=("start", "end"))
    _, root = next(parser)
    for event, entry in parser:
        if event != "end" or entry.tag != "entry":
            continue
        for c, item in pending.pop(entry.findtext("ent_seq"), {}).items():
            try:
                check_entry(entry, item, spellings.get(c))
            except ValueError as exc:
                errors[c] = str(exc)
        root.clear()
    for entry, items in pending.items():
        errors.update({c: f"missing entry {entry}" for c in items})
    if errors:
        raise ValueError(f"word context review required: {errors}")
    return len(rows) - len(manual), manual


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jmdict", type=Path)
    args = parser.parse_args()
    contexts = wc.load(Path.cwd())
    spellings = wc.load_spellings(Path.cwd(), contexts)
    verified, manual = audit(contexts, args.jmdict, spellings)
    print(f"{verified} JMdict locators and {len(spellings)} alternative spellings verified. "
          f"Review non-JMdict citations separately: {manual}.")
