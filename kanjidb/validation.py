from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from . import learner_kanjidic
from .yamlio import load

ID = re.compile(r"^[a-z0-9]+(?:[-.][a-z0-9]+)*$")
LOCALE = re.compile(r"^[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?(?:-[A-Za-z0-9]{5,8})*$")
KINDS = {"visual-name", "semantic-function", "historical-phonetic", "modern-japanese-sound", "historical-origin", "reading-example", "mnemonic"}
STATUSES = {"candidate", "approved", "rejected", "stale", "withheld"}
REVIEW_STATES = {"pending", "approved", "rejected", "stale"}
SHA256 = re.compile(r"[0-9a-f]{64}")
REVIEWED_REVISIONS = Path("data/reviewed-claim-revisions.yaml")

JMdict_PAIR_SUPPORT = "exact-jmdict-spelling-reading-pair"
FURIGANA_RUBY_SUPPORT = "exact-single-character-ruby"


def parse_reading_example_evidence(
    claim: dict, refs: dict[str, dict], path: Path, *, occurrence_literal: str | None = None,
) -> dict[str, Any]:
    """Validate and normalize the established JMdict/Furigana selector contract."""
    evidence = claim.get("evidence")
    jmdict_rows = [item for item in evidence if item.get("supportType") == JMdict_PAIR_SUPPORT]
    ruby_rows = [item for item in evidence if item.get("supportType") == FURIGANA_RUBY_SUPPORT]
    need(len(jmdict_rows) == 1, path, "evidence", "reading-example requires exactly one exact JMdict spelling/reading pair")
    need(len(ruby_rows) == 1, path, "evidence", "reading-example requires exactly one exact single-character ruby alignment")
    jmdict, ruby = jmdict_rows[0], ruby_rows[0]
    for label, item in (("JMdict", jmdict), ("Furigana", ruby)):
        need(item.get("claimField") == "claimText", path, "evidence", f"{label} evidence must support claimText")
        ref = refs.get(item.get("reference"))
        need(ref is not None, path, "evidence", f"{label} evidence reference is unknown")
        source = ref["source"]
        if label == "JMdict":
            need(source.startswith("jmdict-e-"), path, "evidence", "JMdict pair evidence must reference a JMdict source")
        else:
            need(source.startswith("jmdict-furigana-"), path, "evidence", "ruby evidence must reference a JmdictFurigana source")

    pair = re.fullmatch(
        r"ent_seq=([1-9][0-9]*); keb=([^;]+); reb=([^;]+); applicable sense indices=([1-9][0-9]*(?:,[1-9][0-9]*)*)",
        jmdict["selector"],
    )
    need(pair is not None, path, "evidence", "JMdict selector must identify entry, spelling, reading, and applicable sense indices")
    entry_id, word, word_reading = int(pair.group(1)), pair.group(2), pair.group(3)
    sense_indices = [int(index) for index in pair.group(4).split(",")]
    need(sense_indices == sorted(set(sense_indices)), path, "evidence", "JMdict sense indices must be positive, unique, and ordered")

    alignment = re.fullmatch(
        r"row=([1-9][0-9]*); text=([^;]+); reading=([^;]+); Unicode scalar index=(0|[1-9][0-9]*) \(zero-based\); ruby=([^;]+); rt=([^;]+)",
        ruby["selector"],
    )
    need(alignment is not None, path, "evidence", "Furigana selector must identify row, word, reading, scalar offset, ruby, and target reading")
    row, alignment_word, alignment_reading = int(alignment.group(1)), alignment.group(2), alignment.group(3)
    offset, target_ruby, target_reading = int(alignment.group(4)), alignment.group(5), alignment.group(6)
    subject = claim.get("subject", {})
    literal = occurrence_literal
    if literal is None and subject.get("type") == "character":
        literal = subject.get("literal")
    need(alignment_word == word and alignment_reading == word_reading, path, "evidence", "JMdict and Furigana selectors must identify the same exact word and reading")
    need(is_scalar(literal), path, "subject", "reading-example subject must be one character")
    need(target_ruby == literal, path, "evidence", "Furigana ruby must be the claim's target character")
    need(offset < len(word) and word[offset] == literal, path, "evidence", "Furigana scalar offset must point to the target character in the exact spelling")
    return {
        "jmdict_entry_id": entry_id,
        "word": word,
        "word_reading": word_reading,
        "target_scalar_offset": offset,
        "ruby": target_ruby,
        "target_reading": target_reading,
        "applicable_sense_indices": sense_indices,
        "jmdict_reference_id": jmdict["reference"],
        "furigana_reference_id": ruby["reference"],
        "furigana_row": row,
    }


class ValidationError(ValueError):
    pass


def need(condition: bool, path: Path, field: str, message: str) -> None:
    if not condition:
        raise ValidationError(f"{path}:{field}: {message}")


def exact_keys(obj: Any, keys: set[str], path: Path, field: str = "") -> None:
    need(isinstance(obj, dict), path, field or "$", "must be a mapping")
    actual = set(obj)
    need(actual <= keys, path, field or "$", f"unknown field(s): {', '.join(sorted(actual - keys))}")


def nonempty(value: Any, path: Path, field: str) -> None:
    need(isinstance(value, str) and bool(value.strip()), path, field, "must be a nonempty string")


def is_scalar(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 1 and not 0xD800 <= ord(value) <= 0xDFFF


def validate_locale(value: Any, path: Path, field: str) -> None:
    need(isinstance(value, str) and LOCALE.fullmatch(value) is not None, path, field, "must be a BCP 47 locale such as en, zh-Hant, or pt-BR")


def validate_url(value: Any, path: Path, field: str) -> None:
    need(isinstance(value, str), path, field, "must be an absolute HTTPS URL")
    need(not any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in value),
         path, field, "URL contains whitespace or a control character")
    need("\\" not in value and not re.search(r"%(?![0-9A-Fa-f]{2})", value),
         path, field, "URL contains a backslash or malformed percent escape")
    try:
        parsed = urlparse(value)
        host = parsed.hostname
        # urllib validates an explicit port only when this property is accessed.
        port = parsed.port
    except ValueError as exc:
        raise ValidationError(f"{path}:{field}: invalid URL authority: {exc}") from exc
    need(parsed.scheme == "https" and bool(host), path, field, "must be an absolute HTTPS URL with a hostname")
    need(parsed.username is None and parsed.password is None, path, field, "public citation URLs must omit credentials")
    need(not parsed.netloc.endswith(":") and port != 0, path, field, "invalid URL port")


def validate_registry(doc: Any, path: Path) -> tuple[dict[str, dict], dict[str, dict]]:
    exact_keys(doc, {"version", "sources", "references"}, path)
    need(doc.get("version") == 1, path, "version", "must equal 1")
    sources, refs = doc.get("sources"), doc.get("references")
    need(isinstance(sources, list), path, "sources", "must be a list")
    need(isinstance(refs, list), path, "references", "must be a list")
    source_by_id: dict[str, dict] = {}
    for i, source in enumerate(sources):
        field = f"sources[{i}]"
        exact_keys(source, {"id", "author", "project", "url", "license", "licenseVersion", "licenseEvidenceURL", "scope", "attribution", "modifications", "sourceLanguage", "upstream", "revision", "sha256", "acquisitionMethod", "retrievedAt"}, path, field)
        sid = source.get("id")
        need(isinstance(sid, str) and ID.fullmatch(sid), path, f"{field}.id", "malformed source id")
        need(sid not in source_by_id, path, f"{field}.id", "duplicate source id")
        for key in ("author", "project", "license", "licenseVersion", "scope", "attribution", "modifications", "revision", "acquisitionMethod", "retrievedAt"):
            nonempty(source.get(key), path, f"{field}.{key}")
        need(source.get("license") in {"CC-BY-SA", "CC-BY", "CC0", "Public-Domain", "MIT", "LicenseRef-ACC-Public-Domain-with-Fallback", "LicenseRef-GlyphWiki", "LicenseRef-Citation-Only", "LicenseRef-Unicode-3.0", "LicenseRef-BabelStone-IDS-Waiver"}, path, f"{field}.license", "unknown license ID; define a scoped LicenseRef before importing")
        validate_url(source.get("url"), path, f"{field}.url")
        validate_url(source.get("licenseEvidenceURL"), path, f"{field}.licenseEvidenceURL")
        validate_locale(source.get("sourceLanguage"), path, f"{field}.sourceLanguage")
        try:
            datetime.fromisoformat(source["retrievedAt"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValidationError(f"{path}:{field}.retrievedAt: must be an ISO-8601 timestamp") from exc
        need(isinstance(source.get("upstream"), list), path, f"{field}.upstream", "must be a list")
        digest = source.get("sha256")
        need(digest is None or re.fullmatch(r"[0-9a-f]{64}", str(digest)) is not None, path, f"{field}.sha256", "must be a lowercase SHA-256")
        source_by_id[sid] = source
    ref_by_id: dict[str, dict] = {}
    for i, ref in enumerate(refs):
        field = f"references[{i}]"
        exact_keys(ref, {"id", "source", "url", "externalId", "locator", "revision", "snapshotHash", "retrievedAt", "supports"}, path, field)
        rid = ref.get("id")
        need(isinstance(rid, str) and ID.fullmatch(rid), path, f"{field}.id", "malformed reference id")
        need(rid not in ref_by_id, path, f"{field}.id", "duplicate reference id")
        need(ref.get("source") in source_by_id, path, f"{field}.source", "unknown source id")
        for key in ("externalId", "locator", "revision", "retrievedAt"):
            nonempty(ref.get(key), path, f"{field}.{key}")
        validate_url(ref.get("url"), path, f"{field}.url")
        try:
            datetime.fromisoformat(ref["retrievedAt"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValidationError(f"{path}:{field}.retrievedAt: must be an ISO-8601 timestamp") from exc
        digest = ref.get("snapshotHash")
        need(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest), path, f"{field}.snapshotHash", "must be a lowercase SHA-256")
        need(isinstance(ref.get("supports"), list) and ref["supports"], path, f"{field}.supports", "must describe what this reference supports")
        ref_by_id[rid] = ref
    return source_by_id, ref_by_id


# Frozen unresolved approvals on main, excluding independently rechecked stories.
# Bind the entire record and its dependency fingerprint. A changed claim, label,
# reference or reviewer cannot inherit an old identity exception.
LEGACY_REVIEW_SHA256 = "4e819a3769d7a972861600433d499ad3d97aa23dc31bebc006f69d75bcedc5b6"


def reviewer_identity(name: str) -> str:
    name = " ".join(name.casefold().split())
    return re.sub(r"(?:\s*\(\s*pr\s*#\s*\d+\s*\))+$", "", name).strip()


def legacy_review_digest(claim: dict, fingerprint: str) -> str:
    payload = json.dumps([claim, fingerprint], ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


def validate_claim(doc: Any, path: Path, refs: dict[str, dict], *, legacy: dict | None = None,
                   fingerprints: dict | None = None) -> dict:
    fields = {"id", "kind", "subject", "revision", "localizedRevision", "status", "claimText", "author", "license", "evidence", "review", "targetLanguage", "locale", "translationOf", "story"}
    exact_keys(doc, fields, path)
    cid = doc.get("id")
    need(isinstance(cid, str) and ID.fullmatch(cid), path, "id", "malformed claim id")
    need(doc.get("kind") in KINDS, path, "kind", "unknown claim kind")
    need(doc.get("status") in STATUSES, path, "status", "unknown status")
    subject = doc.get("subject")
    need(isinstance(subject, dict), path, "subject", "must use a typed subject mapping")
    subject_type = subject.get("type")
    if subject_type == "character":
        exact_keys(subject, {"type", "literal", "codepoint"}, path, "subject")
        literal = subject.get("literal")
        need(is_scalar(literal), path, "subject.literal", "must be one literal Unicode scalar")
        need(subject.get("codepoint") == f"U+{ord(literal):04X}", path, "subject.codepoint", "must match the literal")
    elif subject_type == "component":
        exact_keys(subject, {"type", "id"}, path, "subject")
        need(isinstance(subject.get("id"), str) and ID.fullmatch(subject["id"]), path, "subject.id", "malformed component ID")
    elif subject_type == "occurrence":
        exact_keys(subject, {"type", "structure", "occurrence"}, path, "subject")
        for key in ("structure", "occurrence"):
            nonempty(subject.get(key), path, f"subject.{key}")
    elif subject_type in {"reading", "asset", "sense"}:
        exact_keys(subject, {"type", "id"}, path, "subject")
        nonempty(subject.get("id"), path, "subject.id")
    else:
        raise ValidationError(f"{path}:subject.type: unsupported typed subject {subject_type!r}")
    nonempty(doc.get("revision"), path, "revision")
    nonempty(doc.get("localizedRevision"), path, "localizedRevision")
    nonempty(doc.get("claimText"), path, "claimText")
    validate_locale(doc.get("targetLanguage"), path, "targetLanguage")
    validate_locale(doc.get("locale"), path, "locale")
    author = doc.get("author")
    exact_keys(author, {"name", "type", "recordedAt"}, path, "author")
    nonempty(author.get("name"), path, "author.name")
    need(author.get("type") in {"human", "agent", "community"}, path, "author.type", "must be human, agent, or community")
    try:
        date.fromisoformat(str(author.get("recordedAt")))
    except ValueError as exc:
        raise ValidationError(f"{path}:author.recordedAt: must be YYYY-MM-DD") from exc
    need(doc.get("license") == "CC-BY-SA-4.0", path, "license", "new community content uses CC-BY-SA-4.0")
    translation = doc.get("translationOf")
    if translation is not None:
        exact_keys(translation, {"claim", "locale", "textRevision"}, path, "translationOf")
        nonempty(translation.get("claim"), path, "translationOf.claim")
        validate_locale(translation.get("locale"), path, "translationOf.locale")
        nonempty(translation.get("textRevision"), path, "translationOf.textRevision")
    evidence_fields = {"claimText", "subject"}
    if subject_type == "occurrence":
        evidence_fields.add("subject.occurrence")
    if doc["kind"] == "mnemonic":
        exact_keys(doc.get("story"), {"locale", "originality", "targetReference", "targetSelector", "occurrences", "fiction", "textRevision"}, path, "story")
        story = doc["story"]
        validate_locale(story.get("locale"), path, "story.locale")
        need(story.get("originality") in {"original", "adapted"}, path, "story.originality", "must be original or adapted")
        nonempty(story.get("targetReference"), path, "story.targetReference")
        need(story.get("targetReference") in refs, path, "story.targetReference", "unknown target reference")
        nonempty(story.get("targetSelector"), path, "story.targetSelector")
        need(story.get("fiction") is True, path, "story.fiction", "the imagined scene must be explicitly marked as fiction")
        nonempty(story.get("textRevision"), path, "story.textRevision")
        need(story.get("textRevision") == doc.get("localizedRevision"), path, "story.textRevision", "must equal the localized text revision")
        occurrences = story.get("occurrences")
        need(isinstance(occurrences, list) and occurrences, path, "story.occurrences", "must bind to exact component occurrences")
        for i, occurrence in enumerate(occurrences):
            exact_keys(occurrence, {"structure", "occurrence", "labelClaim", "authoredForm", "crosswalk"}, path, f"story.occurrences[{i}]")
            for key in ("structure", "occurrence", "labelClaim"):
                nonempty(occurrence.get(key), path, f"story.occurrences[{i}].{key}")
            need(is_scalar(occurrence.get("authoredForm")), path, f"story.occurrences[{i}].authoredForm", "must be one literal Unicode scalar")
            need("crosswalk" in occurrence and (occurrence["crosswalk"] is None or isinstance(occurrence["crosswalk"], dict)),
                 path, f"story.occurrences[{i}].crosswalk", "must be null or an explicit crosswalk")
        need(doc.get("locale") == story.get("locale"), path, "locale", "must match the story locale")
        evidence_fields.add("story.targetReference")
        evidence_fields.update(f"story.occurrences[{i}]" for i in range(len(occurrences)))
    evidence = doc.get("evidence")
    need(isinstance(evidence, list) and evidence, path, "evidence", "must bind this claim to at least one exact reference")
    for i, item in enumerate(evidence):
        field = f"evidence[{i}]"
        exact_keys(item, {"reference", "claimField", "supportType", "selector"}, path, field)
        ref = item.get("reference")
        need(isinstance(ref, str) and ref in refs, path, f"{field}.reference", "unknown reference id")
        claim_field = item.get("claimField")
        need(isinstance(claim_field, str) and claim_field in evidence_fields, path, f"{field}.claimField",
             f"unsupported evidence target for this claim: {claim_field!r}")
        nonempty(item.get("supportType"), path, f"{field}.supportType")
        nonempty(item.get("selector"), path, f"{field}.selector")
    if any(item["supportType"] == "mnemonic-visual-name" for item in evidence):
        need(doc["kind"] == "visual-name" and subject_type == "component", path, "evidence",
             "a mnemonic visual name must label a component")
        for i, item in enumerate(evidence):
            scoped = item["supportType"] == "mnemonic-visual-name"
            need(scoped == (item["claimField"] == "claimText"), path, f"evidence[{i}]",
                 "use mnemonic-visual-name for all and only the scoped label text evidence")
            if scoped:
                need(refs[item["reference"]]["source"].startswith("kanjivg-"), path,
                     f"evidence[{i}].reference", "a mnemonic visual name requires a KanjiVG drawing")
    if doc["kind"] == "reading-example":
        parse_reading_example_evidence(doc, refs, path)
    review = doc.get("review")
    exact_keys(review, {"state", "reviewer", "reviewedAt", "claimRevision", "sourceRevision", "rationale"}, path, "review")
    need(review.get("state") in REVIEW_STATES, path, "review.state", "unknown review state")
    if doc["status"] == "approved":
        need(review["state"] == "approved", path, "review.state", "approved status requires an approved review")
    if review["state"] == "approved":
        nonempty(review.get("reviewer"), path, "review.reviewer")
        nonempty(review.get("reviewedAt"), path, "review.reviewedAt")
        nonempty(review.get("claimRevision"), path, "review.claimRevision")
        nonempty(review.get("sourceRevision"), path, "review.sourceRevision")
        nonempty(review.get("rationale"), path, "review.rationale")
        need(review.get("reviewer") != author.get("name"), path, "review.reviewer", "the reviewer must be a distinct person or review agent")
    if doc["status"] == "approved":
        need(review.get("claimRevision") == doc.get("revision"), path, "review.claimRevision", "approved review must bind the current claim revision")
        expected_source_revision = source_revision(evidence, refs)
        need(review.get("sourceRevision") == expected_source_revision, path, "review.sourceRevision", "approved review must bind the exact current evidence revisions")
        author_id = reviewer_identity(author["name"])
        reviewer_id = reviewer_identity(review["reviewer"])
        need(author_id and reviewer_id, path, "review.reviewer", "missing reviewer or author identity")
        if author_id == reviewer_id:
            fingerprint = (fingerprints or {}).get(cid)
            need(fingerprint and (legacy or {}).get(cid) == legacy_review_digest(doc, fingerprint),
                 path, "review.reviewer", "a PR number does not identify a distinct reviewer")
    return doc


def source_revision(evidence: list[dict], refs: dict[str, dict]) -> str:
    snapshots = [refs[item["reference"]] for item in evidence]
    return "|".join(sorted(f"{ref['source']}:{ref['revision']}:{ref['snapshotHash']}" for ref in snapshots))


def _reviewable_claim(claim: dict, refs: dict[str, dict]) -> dict:
    return {
        "claim": {key: value for key, value in claim.items() if key not in {"status", "review"}},
        "references": [refs[item["reference"]] for item in claim["evidence"]],
    }


def claim_review_fingerprint(claim: dict, claims: dict[str, dict], refs: dict[str, dict], structures: dict[str, dict]) -> str:
    """Hash the exact inputs covered by editorial review using canonical JSON."""
    payload = _reviewable_claim(claim, refs)
    translation = claim.get("translationOf")
    if translation is not None:
        base = claims[translation["claim"]]
        payload["translatedText"] = {key: base[key] for key in ("locale", "localizedRevision", "claimText")}
    if claim["kind"] == "mnemonic":
        bindings = []
        for binding in claim["story"]["occurrences"]:
            structure = structures[binding["structure"]]
            occurrence = next(item for item in structure["occurrences"] if item["id"] == binding["occurrence"])
            bindings.append({
                "structure": {key: value for key, value in structure.items() if key != "occurrences"},
                "occurrence": occurrence,
                "label": _reviewable_claim(claims[binding["labelClaim"]], refs),
            })
        payload["bindings"] = bindings
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def load_reviewed_fingerprints(root: Path) -> dict[str, str]:
    path = root / REVIEWED_REVISIONS
    need(not path.is_symlink(), path, "$", "reviewed fingerprints must be stored in a regular repository file")
    if not path.exists():
        return {}
    doc = load(path)
    exact_keys(doc, {"version", "revisions"}, path)
    revisions = doc.get("revisions")
    need(doc.get("version") == 1 and isinstance(revisions, dict), path, "$", "requires version 1 and a revisions mapping")
    for cid, fingerprint in revisions.items():
        need(ID.fullmatch(cid) and isinstance(fingerprint, str) and SHA256.fullmatch(fingerprint), path, cid,
             "must map a claim ID to a lowercase SHA-256 fingerprint")
    return revisions


def load_project(root: Path) -> tuple[list[dict], dict[str, dict], dict[str, dict]]:
    registry_path = root / "sources" / "registry.yaml"
    source_by_id, ref_by_id = validate_registry(load(registry_path), registry_path)
    legacy_file = root / "data/coverage/legacy-review-identities.json"
    legacy, fingerprints = {}, {}
    if legacy_file.exists():
        need(not legacy_file.is_symlink(), legacy_file, "$", "expected regular review snapshot")
        raw = legacy_file.read_bytes()
        need(hashlib.sha256(raw).hexdigest() == LEGACY_REVIEW_SHA256, legacy_file, "$",
             "legacy review snapshot changed")
        legacy = json.loads(raw)
        fingerprints = load_reviewed_fingerprints(root)
    claims: list[dict] = []
    ids: set[str] = set()
    for path in sorted((root / "content").rglob("*.yaml")):
        claim = validate_claim(load(path), path, ref_by_id, legacy=legacy, fingerprints=fingerprints)
        need(claim["id"] not in ids, path, "id", f"duplicate claim id {claim['id']}")
        ids.add(claim["id"])
        claims.append(claim)
    # Keep proposal files from displacing established claims in ordered exports.
    # Python's stable sort preserves source path order within each group.
    claims.sort(key=lambda claim: claim["status"] == "candidate")
    return claims, source_by_id, ref_by_id


def _validate_claim_graph(
    root: Path,
    claims: list[dict],
    refs: dict[str, dict],
    imported: tuple,
    assets: list[dict],
) -> None:
    by_id = {claim["id"]: claim for claim in claims}
    characters = {row["literal"] for row in imported[0]}
    components = {row["id"] for row in imported[1]}
    structures = {row["id"]: row for row in imported[2]}
    occurrences = {
        (structure["id"], occurrence["id"]): occurrence
        for structure in structures.values()
        for occurrence in structure["occurrences"]
    }
    asset_ids = {row["id"] for row in assets}

    translations = {}
    for claim in claims:
        cid = claim["id"]
        subject = claim["subject"]
        kind = subject["type"]
        if kind == "character":
            exists = subject["literal"] in characters
        elif kind == "component":
            exists = subject["id"] in components
        elif kind == "occurrence":
            exists = (subject["structure"], subject["occurrence"]) in occurrences
        elif kind == "asset":
            exists = subject["id"] in asset_ids
        else:
            # Reading and sense candidates do not yet have a canonical subject index.
            exists = False
        need(exists, root, f"subject.{cid}", f"unknown {kind} subject")

        translation = claim.get("translationOf")
        if translation is not None:
            field = f"translationOf.{cid}"
            base_id = translation["claim"]
            base = by_id.get(base_id)
            need(base is not None, root, field, "unknown source claim")
            need(translation["locale"] == base["locale"], root, f"{field}.locale", "must match the source claim locale")
            need(claim["locale"] != base["locale"], root, f"{field}.locale", "translation must have a different locale from its source")
            for key in ("kind", "subject", "targetLanguage"):
                need(claim[key] == base[key], root, field, f"translation must preserve the source claim's {key}")
            translations[cid] = base_id

    walked: set[str] = set()
    for start in translations:
        trail: set[str] = set()
        cid = start
        while cid in translations and cid not in walked:
            need(cid not in trail, root, f"translationOf.{cid}", "translation cycle")
            trail.add(cid)
            cid = translations[cid]
        walked.update(trail)

    meaning_positions = None
    for claim in claims:
        cid = claim["id"]
        approved = claim["status"] == "approved"
        if approved and cid in translations:
            base = by_id[translations[cid]]
            need(base["status"] == "approved", root, f"translationOf.{cid}", "approved translation requires a currently approved source claim")
            need(claim["translationOf"]["textRevision"] == base["localizedRevision"], root, f"translationOf.{cid}",
                 "approved translation is stale against its source text revision")
        if claim["kind"] == "mnemonic":
            _validate_story(root, claim, by_id, structures, occurrences, refs)
            if claim["status"] in {"candidate", "approved"}:
                target = refs[claim["story"]["targetReference"]]
                if target["source"] == f"kanjidic2-selected-meanings-{learner_kanjidic.VERSION}":
                    need(target["snapshotHash"] == learner_kanjidic.SHA256, root, f"story.{cid}.targetReference",
                         "selected meanings must use the pinned KANJIDIC2 edition")
                    if meaning_positions is None:
                        archive = root / "sources" / f"kanjidic2-{learner_kanjidic.VERSION}.xml.gz"
                        meaning_positions = learner_kanjidic.english_meaning_positions(learner_kanjidic.pinned_xml(archive))
                _validate_story_target(root, claim, target, meaning_positions)

    reviewed = load_reviewed_fingerprints(root)
    for claim in claims:
        if claim["status"] != "approved":
            continue
        fingerprint = claim_review_fingerprint(claim, by_id, refs, structures)
        need(reviewed.get(claim["id"]) == fingerprint, root, f"review.{claim['id']}",
             "approved claim material or dependencies changed without a matching reviewed fingerprint")


def _validate_story_target(root, claim, target, meaning_positions):
    """Keep earlier citations tied to their own edition, never to a similar-looking scalar."""
    literal = claim["subject"]["literal"]
    selector = claim["story"]["targetSelector"]
    field = f"story.{claim['id']}.targetSelector"
    if target["source"].startswith("kanjidic2-"):
        match = re.fullmatch(
            r"character\[literal='(.)'\]/reading_meaning/rmgroup\[([1-9][0-9]*)\]/meaning\[([1-9][0-9]*)\]",
            selector,
        )
        need(match and match[1] == literal, root, field, "must select a KANJIDIC2 meaning for this exact character")
        if target["source"] == f"kanjidic2-selected-meanings-{learner_kanjidic.VERSION}":
            need((literal, int(match[2]), int(match[3])) in meaning_positions, root, field,
                 "must resolve to a nonempty English meaning in the cited KANJIDIC2 edition")
    elif target["source"] == "kanjipedia-citation-only":
        # The cited headword may be a variant (e.g. 淵 for 渕) or a whole
        # word (奈良漬 for 奈). The reference ID records the reviewed scalar.
        entry = re.fullmatch(r"(?:kanji|kotoba)/([0-9]+)", target["externalId"])
        need(entry and target["id"] == f"kanjipedia-priority-{entry[1]}-u{ord(literal):x}"
             and target["url"] == "https://www.kanjipedia.jp/" + target["externalId"]
             and selector == target["locator"], root, field,
             "must match the exact Kanjipedia entry, character and cited sense")
    elif target["source"] == "nipponica-priority-name":
        need(literal == "劉" and target["id"] == "nipponica-liu-family-name"
             and selector == target["locator"], root, field,
             "must match the scoped Nipponica surname citation for 劉")
    elif target["source"] == "kanji-alive-scoped-kmeaning":
        need(literal in {"記", "曜"} and selector == f"ka_data.csv[kanji='{literal}']/kmeaning", root, field,
             "must select the scoped Kanji Alive meaning for this exact character")


def _story_occurrence_strokes(structure: dict, occurrence: dict) -> list[str]:
    """Collect the complete SVG group, including strokes held by child groups."""
    descendants = {occurrence["id"]}
    changed = True
    while changed:
        changed = False
        for candidate in structure["occurrences"]:
            if candidate["parent"] in descendants and candidate["id"] not in descendants:
                descendants.add(candidate["id"])
                changed = True
    strokes = sorted({
        stroke
        for candidate in structure["occurrences"]
        if candidate["id"] in descendants
        for stroke in candidate["strokeIDs"]
    })
    return strokes


def repeated_fragments(bindings):
    """Flag a single partial stroke bound as another copy of a full form.

    In 形 the two 干 groups have three strokes and one stroke respectively.
    A numbered part of a split group is different. It belongs with its siblings.
    """
    complete, fragments = set(), set()
    for form, attrs, count in bindings:
        if attrs.get("part"):
            continue
        if attrs.get("partial") == "true":
            if count == 1:
                fragments.add(form)
        elif count > 1:
            complete.add(form)
    return sorted(complete & fragments)


def validate_story_crosswalk(root, field, crosswalk, actual_form, authored_form, reference, original):
    """Validate a claimed mapping against the exact KanjiVG group used for the scene."""
    crosswalk_field = f"{field}.crosswalk"
    exact_keys(crosswalk, {"fromCodepoint", "toCodepoint", "sourceAttribute", "reference"}, root, crosswalk_field)
    need(is_scalar(actual_form) and crosswalk.get("fromCodepoint") == f"U+{ord(actual_form):04X}", root,
         f"{crosswalk_field}.fromCodepoint", "must identify the rendered group form exactly")
    need(is_scalar(authored_form) and crosswalk.get("toCodepoint") == f"U+{ord(authored_form):04X}", root,
         f"{crosswalk_field}.toCodepoint", "must identify the authored selector glyph exactly")
    need(crosswalk.get("sourceAttribute") == "original" and crosswalk.get("reference") == reference, root,
         crosswalk_field, "must cite the exact KanjiVG original attribute on the same structure")
    need(original == authored_form, root, crosswalk_field,
         "authored glyph must match the bound occurrence's recorded original attribute")


def _validate_story(
    root: Path,
    claim: dict,
    claims: dict[str, dict],
    structures: dict,
    occurrences: dict,
    refs: dict[str, dict],
) -> None:
    cid = claim["id"]
    subject = claim["subject"]
    story = claim["story"]
    need(subject["type"] == "character", root, f"subject.{cid}", "mnemonics must target a character")
    target_evidence = [item for item in claim["evidence"] if item["claimField"] == "story.targetReference"]
    need(len(target_evidence) == 1, root, f"story.{cid}.targetReference",
         "must have exactly one exact target evidence binding")
    target_item = target_evidence[0]
    need(target_item["reference"] == story["targetReference"] and target_item["selector"] == story["targetSelector"],
         root, f"story.{cid}.targetSelector", "must match the exact cited target evidence")
    need(target_item["supportType"] == "exact-source-meaning-selector",
         root, f"story.{cid}.targetReference", "must use exact-source-meaning-selector evidence")
    seen: set[tuple[str, str]] = set()
    bound_forms = []
    for i, binding in enumerate(story["occurrences"]):
        field = f"story.{cid}.occurrences[{i}]"
        struct = structures.get(binding["structure"])
        need(struct is not None, root, f"{field}.structure", "unknown structure ID")
        need(struct["literal"] == subject["literal"], root, f"{field}.structure", "structure must belong to the mnemonic's target character")
        key = binding["structure"], binding["occurrence"]
        occurrence = occurrences.get(key)
        need(occurrence is not None, root, f"{field}.occurrence", "unknown exact occurrence ID")
        need(key not in seen, root, f"{field}.occurrence", "duplicate occurrence binding")
        seen.add(key)
        if claim["status"] in {"candidate", "approved"}:
            matching_evidence = [item for item in claim["evidence"] if item["claimField"] == f"story.occurrences[{i}]"]
            need(len(matching_evidence) == 1, root, f"{field}.evidence",
                 "must have exactly one exact component-occurrence evidence binding")
            evidence = matching_evidence[0]
            need(evidence["reference"] == struct["reference"], root, f"{field}.evidence.reference",
                 "must cite the exact source reference for the bound structure")
            need(refs[evidence["reference"]]["source"].startswith("kanjivg-"), root, f"{field}.evidence.reference",
                 "component-occurrence evidence must reference KanjiVG")
            need(evidence["supportType"] == "exact-component-occurrence", root, f"{field}.evidence.supportType",
                 "must use exact-component-occurrence evidence")
            strokes = _story_occurrence_strokes(struct, occurrence)
            bound_forms.append((occurrence["form"], occurrence.get("attributes", {}), len(strokes)))
            selector = f"{occurrence['sourceID']}; strokes={','.join(strokes)}"
            need(evidence["selector"] == selector, root, f"{field}.evidence.selector",
                 "must identify this exact SVG group and its complete stroke set")
        crosswalk = binding["crosswalk"]
        actual_form, authored_form = occurrence["form"], binding["authoredForm"]
        need(authored_form == actual_form or crosswalk is not None, root, f"{field}.authoredForm",
             "a different authored glyph must have an explicit source crosswalk")
        if crosswalk is not None:
            validate_story_crosswalk(
                root, field, crosswalk, actual_form, authored_form, struct["reference"],
                occurrence["attributes"].get("original") if struct["source"].startswith("kanjivg-") else None,
            )
        label = claims.get(binding["labelClaim"])
        need(label is not None, root, f"{field}.labelClaim", "unknown label claim")
        need(label["kind"] == "visual-name" and label["subject"]["type"] == "component", root,
             f"{field}.labelClaim", "must bind to a component visual-name claim")
        if claim["status"] in {"candidate", "approved"}:
            scoped = {(item["reference"], item["selector"]) for item in label["evidence"]
                      if item["supportType"] == "mnemonic-visual-name"}
            need(not scoped or (struct["reference"], selector) in scoped, root, f"{field}.labelClaim",
                 "mnemonic visual name must cite this exact drawing, group and stroke set")
        canonical_original = occurrence.get("attributes", {}).get("original")
        label_uses_source_original = (
            isinstance(canonical_original, str) and len(canonical_original) == 1
            and label["subject"]["id"] == f"cmp-u{ord(canonical_original):x}"
            and struct["source"].startswith("kanjivg-")
        )
        need(label["subject"]["id"] == occurrence["component"] or label_uses_source_original, root,
             f"{field}.labelClaim", "label claim must name the rendered component or its exact KanjiVG original form")
        if claim["status"] == "approved":
            need(label["status"] == "approved", root, f"{field}.labelClaim", "approved story requires a currently approved label")
            need(label["locale"] == claim["locale"] and label["targetLanguage"] == claim["targetLanguage"], root,
                 f"{field}.labelClaim", "approved story and label must have the same locale and target language")
    fragments = repeated_fragments(bound_forms)
    need(not fragments, root, f"story.{cid}.occurrences",
         f"a partial stroke cannot represent another full component: {fragments}")


def validate(root: Path, *, preloaded: tuple | None = None) -> tuple[int, int, int]:
    if preloaded is None:
        claims, sources, refs = load_project(root)
        imported = None
    else:
        claims, sources, refs, imported = preloaded
    # Import adapters and release builds share the same semantic contract.
    from . import codh_catalogue, codh_history, joyo_main_table, word_context
    from .database import _assets, _imports, _intake, _imported_candidates
    if imported is None:
        imported = _imports(root, sources)
        joyo_main_table.load(root, sources, refs)
    word_context.validate(root, refs, {row["literal"] for row in imported[0]})
    codh_history.validate_input_registry(root, sources, refs)
    codh_catalogue.validate_input_registry(root, sources, refs)
    _intake(root, refs)
    _imported_candidates(root, sources, refs)
    assets = _assets(root, sources, refs)
    _validate_claim_graph(root, claims, refs, imported, assets)
    return len(claims), len(sources), len(refs)
