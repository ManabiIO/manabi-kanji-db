"""Regenerate the distributable reading decisions from the pinned Manabi policy and lexical inputs."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kanjidb.learner_kanjidic import SHA256

PIN = "796e891ec485bae8749fb6a6b660a0d632cc24d3"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy-source", type=Path, required=True, help="ManabiDictionaries checkout at " + PIN)
    parser.add_argument("--reading-cache", type=Path, required=True,
                        help="directory containing the pinned JMdict_e.gz or archived JMdict_e.xml")
    parser.add_argument("--kanjidic", type=Path, required=True, help="pinned official compressed XML")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.policy_source
    if hashlib.sha256(args.kanjidic.read_bytes()).hexdigest() != SHA256:
        parser.error("the reading projection requires the exact dictionary edition")
    scripts = source / "Scripts"
    hashes = {
        "kanjidic_reading_display.py": "42454e36113b8e7d92b7901a4ea544573422b5250d49a752361799f54a55b3a7",
        "build_kanji_reading_facts.py": "ebf5ac5e997996d113d4ac22bedd84aa137de4bbb05c2a47a866e0a16e94a1d7",
        "kanji_reading_priority.py": "f5bd95fa8d36fc9e0542808477908b7be00579b5b9043b49fd1411271bff609f",
        "kanji_reading_patterns.py": "800799afb8deaf02665f7fff64f57e3f2ef017b23051d1bcd469c2dbf3f64d24",
    }
    for name, expected in hashes.items():
        if hashlib.sha256((scripts / name).read_bytes()).hexdigest() != expected:
            parser.error(f"unexpected policy source: {name}; use revision {PIN}")
    sys.path.insert(0, str(scripts.resolve()))
    from kanjidic_reading_display import apply_reading_display, load_reading_display
    display = load_reading_display(args.reading_cache)
    with gzip.open(args.kanjidic, "rb") as stream:
        root = ET.parse(stream).getroot()
    records = {}
    for entry in root.findall("character"):
        literal = entry.findtext("literal")
        record = {"literal": literal}
        for key, kind in (("onyomi", "ja_on"), ("kunyomi", "ja_kun")):
            record[key] = [n.text for n in entry.findall(f"reading_meaning/rmgroup/reading[@r_type='{kind}']")]
        counts = len(record["onyomi"]), len(record["kunyomi"])
        apply_reading_display(record, display)
        extra = {k: v for k, v in record.items() if k.endswith("DisplayStyles")}
        for key, name, count in zip(("onyomi", "kunyomi"), ("additionalOnyomi", "additionalKunyomi"), counts):
            if record[key][count:]:
                extra[name] = record[key][count:]
        if extra:
            records[literal] = extra
    payload = {"kanjidicSHA256": SHA256, "policyRevision": PIN, "records": records}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
