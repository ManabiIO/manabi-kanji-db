from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from .database import build
from .validation import ValidationError, validate


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m kanjidb")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="validate YAML, sources, claims, and relationships")
    joyo = sub.add_parser("import-joyo-main-table", help="reproduce the pinned official vocabulary TSV")
    joyo.add_argument("index_html", type=Path, help="saved Agency for Cultural Affairs index snapshot")
    joyo.add_argument("--check", action="store_true", help="require the existing canonical TSV to match")
    draft = sub.add_parser("draft-history", help="print an independently authored historical claim as candidate YAML")
    for name in ("id", "literal", "text", "reference", "selector", "author"):
        draft.add_argument("--" + name, required=True)
    draft.add_argument("--locale", default="en")
    draft.add_argument("--author-type", choices=["human", "agent", "community"], required=True)
    build_parser = sub.add_parser("build", help="build a deterministic SQLite snapshot")
    build_parser.add_argument("--output", type=Path, default=Path("dist/kanji.sqlite"))
    sub.add_parser("verify-reproducible", help="build twice in a clean temporary directory and compare hashes")
    audit = sub.add_parser("audit-citations", help="check pins and optionally retrieve exact public locators")
    audit.add_argument("--refresh", action="store_true", help="retrieve references and emit review queue")
    audit.add_argument("--output", type=Path, default=Path("dist/citation-review-queue.json"))
    audit.add_argument("--limit", type=int, default=100, help="maximum references to retrieve in this refresh batch")
    audit.add_argument("--offset", type=int, default=0, help="zero-based offset into the sorted reference list")
    package_parser = sub.add_parser("package", help="build the database and deterministic release archive")
    package_parser.add_argument("--output", type=Path, default=Path("dist/manabi-kanji-db-release.zip"))
    fetch = sub.add_parser("fetch-learner-inputs", help="fetch and verify pinned learner inputs")
    fetch.add_argument("--cache", type=Path, required=True)
    learner = sub.add_parser("build-learner", help="build the standalone offline kanji dictionary")
    learner.add_argument("--cache", type=Path, required=True)
    learner.add_argument("--output", type=Path, default=Path("dist/manabi-kanji.sqlite"))
    verify_learner_parser = sub.add_parser("verify-learner", help="qualify the exact installed learner SQLite")
    verify_learner_parser.add_argument("path", type=Path)
    verify_learner_parser.add_argument("--sha256", required=True, help="expected SHA-256 from qualification")
    verify_learner_parser.add_argument(
        "--require-current-history-ids", action="store_true",
        help="require every currently selected reviewed-history claim identity",
    )
    verify_learner_parser.add_argument("--require-visual-names", action="store_true",
                                       help="require the current classical radical index and visual names")
    verify_learner_parser.add_argument("--require-official-joyo-examples", action="store_true",
                                       help="require the pinned official Jōyō main-table examples")
    verify_learner_parser.add_argument("--require-historical-references", action="store_true",
                                       help="require the pinned CODH historical references")
    verify_learner_parser.add_argument("--require-historical-catalogue", action="store_true",
                                       help="require the all-dictionary CODH historical print catalogue")
    verify_learner_parser.add_argument("--require-priority-cohort", action="store_true",
                                       help="require the frozen Jōyō and frequent non-Jōyō priority index")
    verify_learner_parser.add_argument("--require-word-spellings", action="store_true",
                                       help="require reviewed alternatives for rare and older word spellings")
    verify_learner_parser.add_argument("--require-word-contexts", action="store_true",
                                       help="require reviewed word contexts for priority cards without aligned examples")
    verify_learner_parser.add_argument("--require-japanese-structure", action="store_true",
                                       help="require the pinned Japanese-source IDS structure index")
    args = parser.parse_args()
    root = Path.cwd()
    try:
        if args.command == "fetch-learner-inputs":
            from .learner import fetch_inputs
            fetch_inputs(args.cache)
            return 0
        if args.command == "build-learner":
            from .learner import build_learner
            digest = build_learner(root, args.output, args.cache)
            print(f"built {args.output} sha256={digest}")
            return 0
        if args.command == "verify-learner":
            from .learner import verify_learner
            results = verify_learner(
                args.path, args.sha256,
                require_current_history_ids=args.require_current_history_ids,
                require_visual_names=args.require_visual_names,
                require_official_joyo_examples=args.require_official_joyo_examples,
                require_historical_references=args.require_historical_references,
                require_historical_catalogue=args.require_historical_catalogue,
                require_priority_cohort=args.require_priority_cohort,
                require_japanese_structure=args.require_japanese_structure,
                require_word_contexts=args.require_word_contexts,
                require_word_spellings=args.require_word_spellings,
            )
            summary = ", ".join(f"{key}={count}" for key, count in results.items())
            print(f"qualified {args.path} sha256={args.sha256.lower()} ({summary})")
            return 0
        if args.command == "draft-history":
            from datetime import date
            import yaml
            from .validation import validate_claim, validate_registry
            from .yamlio import load

            registry = root / "sources/registry.yaml"
            _, refs = validate_registry(load(registry), registry)
            if len(args.literal) != 1:
                parser.error("--literal requires one Unicode character")
            subject = {"type": "character", "literal": args.literal, "codepoint": f"U+{ord(args.literal):04X}"}
            binding = {"reference": args.reference, "selector": args.selector,
                       "claimField": "claimText", "supportType": "factual-evidence"}
            statement = json.dumps([subject, binding, args.text], ensure_ascii=False, sort_keys=True)
            claim = {"id": args.id, "kind": "historical-origin", "subject": subject,
                     "revision": hashlib.sha256(statement.encode()).hexdigest(),
                     "localizedRevision": hashlib.sha256(args.text.encode()).hexdigest(),
                     "status": "candidate", "claimText": args.text, "targetLanguage": "ja", "locale": args.locale,
                     "author": {"name": args.author, "type": args.author_type, "recordedAt": date.today().isoformat()},
                     "license": "CC-BY-SA-4.0", "evidence": [binding], "review": {"state": "pending"}}
            validate_claim(claim, Path("<draft>"), refs)
            print(yaml.safe_dump(claim, allow_unicode=True, sort_keys=False), end="")
            return 0
        if args.command == "import-joyo-main-table":
            from . import joyo_main_table
            from .validation import validate_registry
            from .yamlio import load

            registry = root / "sources/registry.yaml"
            sources, references = validate_registry(load(registry), registry)
            joyo_main_table.import_index(root, args.index_html, sources, references, check=args.check)
            print(f"verified {joyo_main_table.CANONICAL_PATH} sha256={joyo_main_table.CANONICAL_SHA256}")
            return 0
        if args.command == "validate":
            claims, sources, refs = validate(root)
            print(f"valid: {claims} claims, {sources} sources, {refs} exact references")
            return 0
        if args.command == "build":
            digest = build(root, args.output)
            print(f"built {args.output} sha256={digest}")
            return 0
        if args.command == "verify-reproducible":
            import os
            scratch = Path(tempfile.mkdtemp(prefix="kanjidb-repro-"))
            first, second = scratch / "first.sqlite", scratch / "second.sqlite"
            first_hash, second_hash = build(root, first), build(root, second)
            if first_hash != second_hash:
                raise ValidationError(f"builds differ: {first_hash} != {second_hash}")
            from .release import package_database
            first_release, second_release = scratch / "first.zip", scratch / "second.zip"
            first_release_hash = package_database(root, first, first_release)
            second_release_hash = package_database(root, second, second_release)
            if first_release_hash != second_release_hash:
                raise ValidationError(f"release archives differ: {first_release_hash} != {second_release_hash}")
            print(f"reproducible: database={first_hash}; release={first_release_hash}; artifacts={scratch}")
            return 0
        if args.command == "package":
            from .release import package
            digest = package(root, args.output)
            print(f"packaged {args.output} sha256={digest}")
            return 0
        if args.command == "audit-citations":
            from .audit import audit
            count = audit(root, args.output, refresh=args.refresh, limit=args.limit, offset=args.offset)
            print(f"citation audit: {count} references; queue={args.output}")
            return 0
    except (ValidationError, ValueError, OSError) as exc:
        parser.exit(1, f"error: {exc}\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
