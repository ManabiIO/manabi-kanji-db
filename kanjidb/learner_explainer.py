"""Project the pinned Manabi explainer and approved editorial work into indexed blocks."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import struct
import zlib
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile

import yaml

from . import learner_vocabulary
from .learner_metadata import katakana
from .learner_visual_names import project_names
from .learner_geometry import ADAPTED_DRAWINGS, KANJIVG_REVISION, adapted_geometry, read_geometry, verified_drawings
from .validation import ID, SHA256, parse_reading_example_evidence
from .yamlio import load

DONOR_SHA256 = "707c16fb4fbf0ce4301052bdee86bf7effcd349c5006e7fd935e97062296134d"
BLOCK_GLYPHS = 128
MAX_INLINE_RELATED = 24
_SVG_DEC_RE = re.compile(r"(\d+\.\d{2,})")
DONOR_SKIP_ASSETS = frozenset({
    "explanations.bin.deflate",
    "manifest.json",
    "README.md",
    "coverage.json",
    # Legacy donor build artifacts not used by runtime readers or license notices
    "evidence/wiktionary-glyph-origin.json.gz",
    "provenance/reviewed.json",
    "provenance/HistoricalForms/commons-assets-provenance.json",
})
PREVIEW_FIELDS = {"Sound": "soundFamilyPreviews", "Meaning": "meaningFamilyPreviews"}


def is_valid_iso_date(value: object) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True
# The approved editorial correction supersedes this exact selector in the
# content-addressed donor. Keep other Wiktionary lessons available.
SUPERSEDED_DONOR_ORIGINS = {
    (DONOR_SHA256, "胃", "donor-e627ef97818b01104da7ad5a"):
        "https://en.wiktionary.org/w/index.php?title=%E8%83%83&oldid=92754596#Glyph_origin",
    (DONOR_SHA256, "男", "donor-2309499731cf457fe54014f0"):
        "https://en.wiktionary.org/w/index.php?title=%E7%94%B7&oldid=92739176#Glyph_origin",
}


def load_donor_review_decisions(root: Path):
    manifest_path = root / "data/coverage/donor-claim-review.yaml"
    addendum_path = root / "data/coverage/donor-claim-review-addendum-2026-12-01.yaml"
    manifest_bytes = manifest_path.read_bytes()
    addendum = yaml.safe_load(addendum_path.read_text())
    fingerprint = hashlib.sha256(manifest_bytes).hexdigest()
    if (addendum.get("baseManifest") != "data/coverage/donor-claim-review.yaml"
            or addendum.get("baseFingerprint") != fingerprint):
        raise ValueError(f"{addendum_path}: donor review addendum does not match its historical receipt")
    return yaml.safe_load(manifest_bytes), addendum


def load_history_selections(root: Path):
    manifest_path = root / "data/learner/history-selections.json"
    manifest_bytes = manifest_path.read_bytes()
    selections = json.loads(manifest_bytes)
    if not isinstance(selections, list):
        raise ValueError(f"{manifest_path}: history selections must be a list")
    fingerprint = hashlib.sha256(manifest_bytes).hexdigest()
    merged = list(selections)
    addendum_paths = sorted((root / "data/learner").glob("history-selections-addendum-*.yaml"))
    if not addendum_paths:
        raise ValueError("data/learner: missing reviewed history selection addendum")
    for addendum_path in addendum_paths:
        addendum = load(addendum_path)
        if (not isinstance(addendum, dict)
                or set(addendum) != {"version", "reviewer", "reviewedAt", "baseManifest", "baseFingerprint", "selections"}
                or type(addendum.get("version")) is not int
                or addendum["version"] != 1
                or not isinstance(addendum.get("reviewer"), str)
                or not addendum["reviewer"].strip()
                or not is_valid_iso_date(addendum.get("reviewedAt"))
                or addendum.get("baseManifest") != "data/learner/history-selections.json"
                or addendum.get("baseFingerprint") != fingerprint):
            raise ValueError(f"{addendum_path}: history addendum does not match its base selections")
        batch = addendum.get("selections")
        if not isinstance(batch, list) or not batch:
            raise ValueError(f"{addendum_path}: history selections must be a nonempty list")
        for selection in batch:
            required = {"character", "claim", "revision", "textRevision", "reference"}
            optional = {"revisionReview"}
            if (not isinstance(selection, dict)
                    or not required <= set(selection)
                    or not set(selection) <= required | optional
                    or not isinstance(selection.get("character"), str)
                    or len(selection["character"]) != 1
                    or 0xD800 <= ord(selection["character"]) <= 0xDFFF
                    or not isinstance(selection.get("claim"), str)
                    or not re.fullmatch(r"[a-z0-9]+(?:[-.][a-z0-9]+)*", selection["claim"])
                    or not isinstance(selection.get("reference"), str)
                    or not re.fullmatch(r"[a-z0-9]+(?:[-.][a-z0-9]+)*", selection["reference"])
                    or any(not isinstance(selection.get(field), str)
                           or not re.fullmatch(r"[0-9a-f]{64}", selection[field])
                           for field in ("revision", "textRevision"))):
                raise ValueError(f"{addendum_path}: malformed reviewed history selection")
            revision_review = selection.get("revisionReview")
            if "revisionReview" in selection and (
                    not isinstance(revision_review, dict)
                    or set(revision_review) != {"reviewer", "reviewedAt"}
                    or not isinstance(revision_review.get("reviewer"), str)
                    or not revision_review["reviewer"].strip()
                    or not is_valid_iso_date(revision_review.get("reviewedAt"))):
                raise ValueError(f"{addendum_path}: malformed history selection revision review")
        merged.extend(batch)
    characters = [selection.get("character") for selection in merged if isinstance(selection, dict)]
    if len(characters) != len(merged) or len(set(characters)) != len(characters):
        raise ValueError("data/learner: duplicate or malformed history character selection")
    return merged


def apply_component_holds(records, holds):
    """Neutralize only donor roles pinned by source, character, and occurrence."""
    for hold in holds:
        record = records.get(hold["character"])
        if record is None or record.get("sourceSHA256") != hold["sourceSHA256"]:
            continue
        part = next((item for item in record.get("components", [])
                     if item.get("id") == hold["occurrence"] and item.get("shape") == hold["visibleForm"]), None)
        content = ((part or {}).get("roleContent") or {}).get(hold["role"]) or {}
        if (part is not None and part.get("roles") == [hold["role"]]
                and part.get("label") == hold["label"] and content.get("label") == hold["label"]):
            part.update(roles=["Part"], label=None, explanation=None, roleContent={}, related=[], relatedByRole={})
SCHEMA = """
CREATE TABLE explainer_block(id INTEGER PRIMARY KEY, decoded_size INTEGER NOT NULL, payload BLOB NOT NULL);
CREATE TABLE explainer_glyph(scalar INTEGER PRIMARY KEY, block_id INTEGER NOT NULL REFERENCES explainer_block(id),
                             byte_offset INTEGER NOT NULL, byte_length INTEGER NOT NULL);
CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB NOT NULL) WITHOUT ROWID;
-- SQLite 3.40.1 reports false NULLs for secondary indexes on this WITHOUT ROWID table.
CREATE TABLE component_membership(scalar INTEGER NOT NULL, group_id TEXT NOT NULL, form TEXT NOT NULL, canonical TEXT NOT NULL,
                                  role TEXT NOT NULL, PRIMARY KEY(scalar, group_id, role));
CREATE INDEX component_by_form ON component_membership(form, scalar);
CREATE INDEX component_by_role ON component_membership(canonical, role, scalar);
"""


def donor_records(archive: ZipFile) -> dict[str, dict]:
    manifest = json.loads(archive.read("manifest.json"))
    payload = zlib.decompress(archive.read("explanations.bin.deflate"), -15)
    if hashlib.sha256(payload).hexdigest() != manifest["generation"]:
        raise ValueError("invalid explainer generation")
    count, = struct.unpack_from("<I", payload)
    records = {}
    for i in range(count):
        scalar, offset, size = struct.unpack_from("<III", payload, 4 + i * 12)
        record = json.loads(payload[offset:offset + size])
        if record["character"] != chr(scalar) or chr(scalar) in records:
            raise ValueError("invalid explainer scalar index")
        records[chr(scalar)] = record
    return records


def apply_holds(record: dict, holds: list[tuple[str, str, str] | tuple[str, str, str, str]]) -> None:
    """Withhold the held teaching claim without hiding independently attested readings."""
    for hold in holds:
        kind, subject_type, subject_id = hold[:3]
        claim_id = hold[3] if len(hold) == 4 else None
        if subject_type == "character":
            if claim_id and (DONOR_SHA256, record.get("character"), claim_id) in SUPERSEDED_DONOR_ORIGINS:
                # The exact selector removal runs after status-sensitive holds.
                continue
            record.pop("wholeCharacterLessons", None)
            if (record.get("takeaway") or {}).get("kind") in {"picture", "formation"}:
                record["takeaway"] = None
            continue
        for part in record["components"]:
            if subject_id not in part["groups"]:
                continue
            role = "Sound" if kind == "historical-phonetic" else "Picture"
            if role not in part["roles"]:
                continue
            part["explanation"] = None
            part.pop("occurrenceReview", None)
            content = part.get("roleContent", {}).get(role)
            if content:
                content["explanation"] = None
            modern_sound = role == "Sound" and part.get("readingRelationship")
            reviewed_role = any(
                evidence.get("status") == "reviewed-override"
                and evidence.get("character") == record.get("character")
                and any(claim.get("shape") == part["shape"] and role in claim["roles"]
                        and not claim.get("changed") for claim in evidence["claims"])
                for evidence in record.get("formationEvidence", [])
            )
            if modern_sound or reviewed_role:
                continue
            part["roles"] = [r for r in part["roles"] if r != role] or ["Part"]
            part.get("roleContent", {}).pop(role, None)
            part.get("relatedByRole", {}).pop(role, None)
            if part["roles"] == ["Part"]:
                part["label"] = None
                part["related"] = []
            if (record.get("takeaway") or {}).get("componentID") == part["id"]:
                record["takeaway"] = None


def remove_superseded_donor_origin(record: dict, donor_sha256: str, claim_ids: set[str]) -> bool:
    """Remove only the exact pinned donor passage superseded by editorial review."""
    selector = next((url for (digest, literal, claim_id), url in SUPERSEDED_DONOR_ORIGINS.items()
                     if digest == donor_sha256 and literal == record.get("character")
                     and claim_id in claim_ids), None)
    if selector is None:
        return False

    lessons = record.get("wholeCharacterLessons", [])
    removed = [lesson for lesson in lessons if lesson.get("sourceURL") == selector]
    if not removed:
        return False
    kept = [lesson for lesson in lessons if lesson.get("sourceURL") != selector]
    if kept:
        record["wholeCharacterLessons"] = kept
    else:
        record.pop("wholeCharacterLessons", None)

    old_texts = {text for lesson in removed for text in (lesson.get("compactText"), lesson.get("text")) if text}
    takeaway = record.get("takeaway") or {}
    if takeaway.get("kind") in {lesson.get("kind") for lesson in removed} and takeaway.get("text") in old_texts:
        record["takeaway"] = None
    if "formationEvidence" in record:
        record["formationEvidence"] = [item for item in record["formationEvidence"]
                                        if item.get("sourceURL") != selector]
    record["sourceURLs"] = [url for url in record.get("sourceURLs", []) if url != selector]
    return True


def apply_editorial_holds(records: dict[str, dict], holds: dict[str, list[tuple[str, str, str] | tuple[str, str, str, str]]],
                          donor_sha256: str, reviewed_claim_ids: set[str]) -> None:
    """Apply status-sensitive role holds and exact donor corrections to learner records."""
    for literal, record in records.items():
        apply_holds(record, holds.get(literal, []))
        remove_superseded_donor_origin(record, donor_sha256, reviewed_claim_ids)


def story_matches_drawing(record, bindings):
    """A story reviewed on an earlier KanjiVG edition must still point to the same shapes."""
    groups = {group["id"]: group for group in record["groups"]}
    if not bindings or len(groups) != len(record["groups"]):
        return False
    for group_id, form, selector in bindings:
        group = groups.get(group_id)
        if not group or group["attributes"].get("element") != form:
            return False
        # The review selector orders IDs lexically. Drawing order stays in the glyph record.
        indexes = group["strokes"]
        if not indexes or any(type(i) is not int or not 0 <= i < len(record["strokes"]) for i in indexes):
            return False
        stroke_ids = sorted(record["strokes"][i]["id"] for i in indexes)
        if len(stroke_ids) != len(set(stroke_ids)):
            return False
        if selector != f"{group_id}; strokes={','.join(stroke_ids)}":
            return False
    return True


def approved_memory_aids(conn):
    """Reconstruct English scenes and their ordered cues from the standalone projection."""
    stories = {}
    expected_cues = {}
    for literal, text, target, cue_count in conn.execute("""
        SELECT c.subject_literal,c.text,e.selector,
               (SELECT count(*) FROM claim_evidence b WHERE b.claim_id=c.id
                AND b.support_type='exact-component-occurrence')
        FROM approved_claim c
        LEFT JOIN story s ON s.claim_id=c.id AND s.fictional=1 AND s.text_revision=c.text_revision
            AND c.status='approved' AND c.review_state='approved' AND c.review_claim_revision=c.revision
            AND c.target_language='ja'
        LEFT JOIN claim_evidence e ON e.claim_id=c.id AND e.claim_field='story.targetReference'
            AND e.support_type='exact-source-meaning-selector'
            AND e.reference_id=s.target_reference_id AND e.selector=s.target_selector
        WHERE c.locale='en' AND c.kind='mnemonic' AND c.subject_type='character'
        ORDER BY c.subject_literal,c.id
    """):
        if literal in stories:
            raise ValueError(f"multiple English memory aids require selection for {literal}")
        if not text or not target:
            raise ValueError(f"incomplete approved mnemonic or target evidence for {literal}")
        stories[literal] = (text, [])
        expected_cues[literal] = cue_count

    for literal, ordinal, group, form, selector, cue in conn.execute("""
        SELECT c.subject_literal,b.ordinal,b.group_id,b.visible_form,e.selector,label.id
        FROM story_occurrence b JOIN approved_claim c ON c.id=b.claim_id
        LEFT JOIN approved_claim label ON label.id=b.label_claim_id
            AND label.kind='visual-name' AND label.locale=c.locale
            AND label.status='approved' AND label.review_state='approved'
            AND label.review_claim_revision=label.revision AND label.target_language=c.target_language
        LEFT JOIN claim_evidence e ON e.claim_id=b.claim_id
            AND e.claim_field='story.occurrences[' || b.ordinal || ']'
            AND e.support_type='exact-component-occurrence'
        WHERE c.locale='en' AND c.kind='mnemonic' AND c.subject_type='character'
        ORDER BY c.id,b.ordinal
    """):
        bindings = stories[literal][1]
        if ordinal != len(bindings) or not selector or not cue:
            raise ValueError(f"incomplete mnemonic cue evidence for {literal} at position {ordinal}")
        bindings.append((group, form, selector))
    for literal, (_, bindings) in stories.items():
        if (not bindings or len(bindings) != expected_cues[literal]
                or len({group for group, _, _ in bindings}) != len(bindings)):
            raise ValueError(f"missing or duplicate mnemonic occurrence for {literal}")
    return stories


def reviewed_compact_evidence(research, claim):
    evidence = []
    references = {}
    for ref, field, support, selector, source, snapshot_hash in research.execute("""
        SELECT e.reference_id,e.claim_field,e.support_type,e.selector,r.source_id,r.snapshot_hash
        FROM claim_evidence e JOIN reference r ON r.id=e.reference_id
        WHERE e.claim_id=?
    """, (claim,)):
        evidence.append({"reference": ref, "claimField": field, "supportType": support, "selector": selector})
        references[ref] = {"source": source, "snapshotHash": snapshot_hash}
    return evidence, references


def compact_selector(evidence, references, claim, support, source_prefix="", field="claimText"):
    rows = [item for item in evidence if item["supportType"] == support and item["claimField"] == field
            and references[item["reference"]]["source"].startswith(source_prefix)]
    if len(rows) != 1:
        raise ValueError(f"{claim}: expected one reviewed {support} binding")
    return rows[0]


def apply_history_selections(records, research, selections, *, include_claim_id=False):
    """Add only independently approved, source-bound character history notes."""
    for selection in selections:
        row = research.execute("""
            SELECT c.text, source.project, ref.url FROM current_approved_claim c
            JOIN claim_evidence e ON e.claim_id=c.id
            JOIN reference ref ON ref.id=e.reference_id
            JOIN source ON source.id=ref.source_id
            WHERE c.id=? AND c.revision=? AND c.text_revision=? AND c.subject_literal=?
              AND c.subject_type='character' AND c.kind='historical-origin' AND c.locale='en'
              AND e.claim_field='claimText' AND e.reference_id=?
        """, (selection["claim"], selection["revision"], selection["textRevision"],
              selection["character"], selection["reference"])).fetchone()
        if row is None:
            continue
        record = records[selection["character"]]
        if record.get("reviewedHistory") or any(
            lesson["kind"] == "history" for lesson in record.get("wholeCharacterLessons") or []
        ):
            raise ValueError(f"competing history lessons for {selection['character']}")
        text, title, url = row
        record["reviewedHistory"] = {"text": text, "sourceTitle": title, "sourceURL": url}
        if include_claim_id:
            record["reviewedHistory"]["claimID"] = selection["claim"]


def sound_example_rank(peer, part, reading):
    relationship = part.get("readingRelationship") or {}
    examples = {(example["word"], example.get("reading")) for example in relationship.get("usefulExamples") or []
                if katakana(example["kanjiReading"]) == reading}
    ranks = []
    for item in (relationship.get("readingPattern") or {}).get("examples") or []:
        surface, position = item["surface"], item["position"]
        if (item["character"] == peer and type(position) is int and 0 <= position < len(surface)
                and surface[position] == peer and type(item["rank"]) is int
                and katakana(item["alignedReading"]) == reading and (surface, item["reading"]) in examples
                and item["rank"] > 0):
            ranks.append(item["rank"])
    return min(ranks, default=float("inf"))


def family_preview_clue(peer, part, role):
    if role == "Meaning":
        label = (part.get("roleContent") or {}).get(role, {}).get("label")
        if not label and part.get("roles") == ["Meaning"]:
            label = part.get("label")
        return (label or "").strip()
    relationship = part.get("readingRelationship") or {}
    reading = relationship.get("defaultReading")
    if reading and any(peer in example["word"] and katakana(example["kanjiReading"]) == reading
                       for example in relationship.get("usefulExamples") or []):
        return reading
    return None


def supported_meaning_preview(peer, record, part, label):
    """A priority fallback needs a single visible group and the cited component's exact gloss."""
    shape = part["shape"]
    if (record.get("conflict") or not part.get("id") or part.get("groups") != [part["id"]]
            or component_identity(part) != shape or part["roles"] != ["Meaning"]):
        return False
    groups = [g for g in record.get("groups", []) if g["id"] == part["id"]]
    if len(groups) != 1 or groups[0]["strokes"] != part["strokes"]:
        return False
    attrs = groups[0]["attributes"]
    if (attrs.get("element") != shape or attrs.get("original", shape) != shape
            or {"partial", "part", "variant"}.intersection(attrs)):
        return False
    for evidence in record.get("formationEvidence") or []:
        if evidence.get("status") != "supported" or evidence.get("character") != peer:
            continue
        for claim in evidence["claims"]:
            source = claim.get("source") or {}
            revision = source.get("revisionID")
            if type(revision) is not int or revision <= 0:
                continue
            url = f"https://en.wiktionary.org/w/index.php?title={quote(peer)}&oldid={revision}#Glyph_origin"
            if (claim.get("shape") == shape and claim.get("changed") is False
                    and "Meaning" in claim["roles"] and claim.get("sourceGlossStatus") == "plain"
                    and claim.get("sourceGloss") == label and source.get("character") == peer
                    and evidence.get("sourceURL") == url):
                return True
    return False


def preview_candidates(peer, record, ranked, priority):
    """Index only the information needed to check a reverse link across compressed blocks."""
    if not (ranked or priority):
        return
    for part in record.get("components", []):
        if not part.get("strokes"):
            continue
        for role in part["roles"]:
            if role not in {"Sound", "Meaning"}:
                continue
            label = family_preview_clue(peer, part, role)
            if not label:
                continue
            if role == "Sound":
                rank = sound_example_rank(peer, part, label)
                if not ranked and rank == float("inf"):
                    continue
            else:
                # Keep an existing newspaper-ranked meaning peer ahead of any new fallback.
                if not ranked and not supported_meaning_preview(peer, record, part, label):
                    continue
                rank = 0 if ranked else 1
            yield (component_identity(part), role, peer), (rank, label)


def best_preview(literal, use, candidates):
    best = None
    for peer in use["characters"]:
        if peer == literal:
            continue
        for rank, label in candidates.get((literal, use["role"], peer), ()):
            if best is None or rank < best[0]:
                best = rank, peer, label
    return best[1:] if best else None


def select_family_previews(records, ranked_characters, *, priority_characters=()):
    candidates = defaultdict(list)
    for peer, record in records.items():
        for key, option in preview_candidates(peer, record, peer in ranked_characters, peer in priority_characters):
            candidates[key].append(option)
    counts = dict.fromkeys(PREVIEW_FIELDS.values(), 0)
    for literal, record in records.items():
        for use in record.get("usedAsComponent") or []:
            use.pop("previewCharacter", None)
            use.pop("previewClue", None)
            best = best_preview(literal, use, candidates)
            if best:
                use["previewCharacter"], use["previewClue"] = best
                counts[PREVIEW_FIELDS[use["role"]]] += 1
    return counts


def validate_compact_selection(row, location):
    if not isinstance(row, dict) or set(row) != {"claim", "revision", "textRevision"}:
        raise ValueError(f"{location}: select only a claim and its semantic and localized revisions")
    for field, pattern, expected in (("claim", ID, "a claim ID"), ("revision", SHA256, "a lowercase SHA-256 digest"),
                                     ("textRevision", SHA256, "a lowercase SHA-256 digest")):
        if not isinstance(row[field], str) or not pattern.fullmatch(row[field]):
            raise ValueError(f"{location}.{field}: expected {expected}")


def apply_compact_selections(records, research, selections, *, project_root=None, component_holds=None):
    """Project exact display values from the selected approved claim and its evidence."""
    path = Path("data/learner/compact-component-selections.json")
    if project_root is None:
        project_root = Path(__file__).resolve().parents[1]
    if component_holds is None:
        _, addendum = load_donor_review_decisions(project_root)
        component_holds = addendum["componentHolds"]
    apply_component_holds(records, component_holds)
    for selection in selections:
        if (not isinstance(selection, dict) or set(selection) != {"claim", "revision", "textRevision"}
                or any(not isinstance(value, str) for value in selection.values())):
            raise ValueError(f"{path}: select only a claim and its semantic and localized revisions")
        claim = selection["claim"]
        row = research.execute("""
            SELECT r.character_literal, o.group_id, r.visible_form, r.role_kind, r.text,
                   o.source_attributes_json
            FROM approved_component_role r
            JOIN current_approved_claim c ON c.id=r.claim_id AND c.locale=r.locale
            JOIN occurrence o ON o.structure_id=r.structure_id AND o.occurrence_id=r.occurrence_id
            WHERE r.claim_id=? AND c.revision=? AND c.text_revision=? AND r.locale='en'
        """, (claim, selection["revision"], selection["textRevision"])).fetchone()
        if row is None:
            continue  # A withdrawn or revised claim needs a new compact selection.
        literal, group_id, form, kind, text, source_attributes_json = row
        if literal not in records:
            continue  # Callers may project clues onto a deliberately partial record set.
        record = records.get(literal, {})
        part = next((p for p in record.get("components", []) if p["id"] == group_id), None)
        if part is None or part["shape"] != form or not part["strokes"]:
            raise ValueError(f"compact selection does not match drawing: {claim}")
        if part["roles"] != ["Part"]:
            raise ValueError(f"compact selection would overwrite an existing role: {claim}")
        if kind == "semantic-function":
            source_attributes = json.loads(source_attributes_json)
            drawing_component = source_attributes.get("original") or source_attributes.get("element")
            if (not isinstance(drawing_component, str) or len(drawing_component) != 1
                    or 0xD800 <= ord(drawing_component) <= 0xDFFF
                    or drawing_component not in text):
                raise ValueError(
                    f"{claim}: reviewed wording does not establish an exact component from the pinned drawing"
                )
            if part.get("canonical") not in (None, drawing_component):
                raise ValueError(
                    f"{claim}: selected canonical component conflicts with exact drawing attributes "
                    f"({drawing_component!r})"
                )
            part["canonical"] = drawing_component

        evidence, references = reviewed_compact_evidence(research, claim)
        drawing = compact_selector(evidence, references, claim, "exact-component-occurrence",
                                   "kanjivg-", field="subject.occurrence")
        if references[drawing["reference"]]["snapshotHash"] != record["sourceSHA256"]:
            raise ValueError(f"compact selection drawing differs from its reviewed source: {claim}")
        if kind == "semantic-function":
            role = "Meaning"
            label_match = re.search(r"\bmeans\s+([^.;]+?)(?:\s+in\b|[.;]|$)", text, re.IGNORECASE)
            if label_match is None:
                label_match = re.search(r"\bmeaning\s+([^.;]+?)(?:[.;]|$)", text, re.IGNORECASE)
            if label_match is None:
                raise ValueError(f"{claim}: reviewed semantic wording must state a compact meaning")
            label = re.sub(r"^(?:a|an|the)\s+", "", label_match[1].strip(), flags=re.IGNORECASE)
        elif kind == "modern-japanese-sound":
            role = "Sound"
            binding = compact_selector(evidence, references, claim, "selected-japanese-on-reading", "kanjidic2-")
            reading = re.fullmatch(
                r"character\[literal='([^']+)'\]/reading_meaning/rmgroup/reading\[@r_type='ja_on' and text\(\)='([^']+)'\]",
                binding["selector"],
            )
            if not reading or reading[1] != literal:
                raise ValueError(f"{claim}: reviewed on reading must identify the selected character")
            label = reading[2]
            example = parse_reading_example_evidence({"evidence": evidence}, references, path,
                                                     occurrence_literal=literal)
            hiragana = "".join(chr(ord(char) - 96) if "ァ" <= char <= "ヶ" else char for char in label)
            if hiragana != example["target_reading"]:
                raise ValueError(f"{claim}: reviewed on reading does not match the exact example ruby")
            part["readingRelationship"] = {
                "component": part["shape"], "readings": [label], "usefulReadings": [label],
                "defaultReading": label, "usefulExamples": [{
                    "word": example["word"], "reading": example["word_reading"],
                    "kanjiReading": example["target_reading"],
                }],
                "source": "Manabi Kanji DB reviewed occurrence: " + claim,
                "sourceSHA256": selection["revision"],
            }
        else:
            raise ValueError(f"unsupported compact role: {kind}")
        content = {"label": label, "explanation": text, "claimID": claim,
                   "claimRevision": selection["revision"], "textRevision": selection["textRevision"]}
        part.update(roles=[role], label=label, explanation=text, roleContent={role: content})


def load_compact_component_selections(project_root: Path) -> list[dict]:
    """Load the stable compact selections plus additive reviewed semantic selections."""
    root = Path(project_root)
    paths = [root / "data/learner/compact-component-selections.json",
             root / "data/learner/semantic-component-selections.json"]
    selections = []
    seen = set()
    for index, path in enumerate(paths):
        if path.is_symlink():
            raise ValueError(f"{path}: selection data must not be a symlink")
        if not path.exists() and index == 1:
            continue
        if not path.is_file():
            raise ValueError(f"{path}: selection data must be a regular file")
        rows = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError(f"{path}: selections must be a list")
        for row_index, row in enumerate(rows):
            validate_compact_selection(row, f"{path}[{row_index}]")
            if row["claim"] in seen:
                raise ValueError(f"{path}: duplicate compact selection for {row['claim']}")
            seen.add(row["claim"])
            selections.append(row)
    return selections


def component_identity(part):
    return part.get("canonical") or part["shape"]


def ranked_members(preferred, members):
    retained = dict.fromkeys(literal for literal in preferred if literal in members)
    return [*retained, *sorted(members - retained.keys())]


def connect_component_roles(records):
    """Rebuild role families from final card roles and canonical identities."""
    learner_roles = ("Meaning", "Sound", "Picture")
    members = defaultdict(set)
    positional_person_members = set()
    for literal, record in records.items():
        for part in record["components"]:
            for role in part["roles"]:
                if role in learner_roles:
                    identity = component_identity(part)
                    members[identity, role].add(literal)
                    if part["shape"] == "亻" and identity == "人" and role == "Meaning":
                        positional_person_members.add(literal)

    for literal, record in records.items():
        previous = {entry["role"]: entry["characters"] for entry in record.get("usedAsComponent", [])}
        usages = []
        for role in learner_roles:
            characters = members[literal, role] - {literal}
            # Preserve reverse lookup from the positional person radical card.
            if literal == "亻" and role == "Meaning":
                characters.update(positional_person_members - {literal})
            if characters:
                usages.append({"role": role, "characters": ranked_members(previous.get(role, []), characters)})
        if usages or "usedAsComponent" in record:
            record["usedAsComponent"] = usages
        for part in record["components"]:
            related = set()
            previous = part.get("relatedByRole", {})
            by_role = {}
            for role in learner_roles:
                if role not in part["roles"]:
                    continue
                characters = members[component_identity(part), role] - {literal}
                by_role[role] = ranked_members(previous.get(role, []), characters)
                related.update(characters)
            if by_role or "relatedByRole" in part:
                part["relatedByRole"] = by_role
            part["related"] = ranked_members(part.get("related", []), related)


def connect_new_shapes(records, new_drawings):
    """Extend the donor's ranked visual lists to every newly recovered occurrence."""
    new_members = defaultdict(list)
    existing_members = defaultdict(list)
    ranked_examples = {}
    for literal in sorted(records, key=ord):
        for part in records[literal]["components"]:
            shape = part["shape"]
            if literal in new_drawings:
                new_members[shape].append(literal)
            else:
                existing_members[shape].append(literal)
                if shape not in ranked_examples and part["visibleRelated"]:
                    ranked_examples[shape] = [literal, *part["visibleRelated"]]
    for literal, record in records.items():
        for part in record["components"]:
            shape = part["shape"]
            if shape not in new_members:
                continue
            neighbors = list(part["visibleRelated"])
            if literal in new_drawings:
                neighbors.extend(ranked_examples.get(shape, []))
                neighbors.extend(existing_members[shape])
            neighbors.extend(new_members[shape])
            part["visibleRelated"] = [other for other in dict.fromkeys(neighbors) if other != literal]


def _minimal_formation_evidence(record: dict) -> list[dict]:
    """Keep only formationEvidence entries needed by supported_meaning_preview verification."""
    raw_fe = record.get("formationEvidence") or []
    if not raw_fe or record.get("conflict"):
        return []
    peer = record.get("character")
    needed: set[tuple[str, str]] = set()
    for part in record.get("components") or []:
        if not part.get("strokes") or part.get("roles") != ["Meaning"]:
            continue
        label = family_preview_clue(peer, part, "Meaning")
        if label and supported_meaning_preview(peer, record, part, label):
            needed.add((part["shape"], label))
    if not needed:
        return []
    kept = []
    for ev in raw_fe:
        if ev.get("status") != "supported" or ev.get("character") != peer:
            continue
        matched_claims = []
        for claim in ev.get("claims") or []:
            source = claim.get("source") or {}
            rev = source.get("revisionID")
            if type(rev) is not int or rev <= 0:
                continue
            url = f"https://en.wiktionary.org/w/index.php?title={quote(peer)}&oldid={rev}#Glyph_origin"
            if (claim.get("changed") is False and "Meaning" in (claim.get("roles") or [])
                    and claim.get("sourceGlossStatus") == "plain"
                    and (claim.get("shape"), claim.get("sourceGloss")) in needed
                    and source.get("character") == peer and ev.get("sourceURL") == url):
                matched_claims.append({
                    "shape": claim["shape"],
                    "changed": False,
                    "roles": ["Meaning"],
                    "sourceGlossStatus": "plain",
                    "sourceGloss": claim["sourceGloss"],
                    "source": {"character": peer, "revisionID": rev},
                })
        if matched_claims:
            kept.append({
                "status": "supported",
                "character": peer,
                "sourceURL": ev["sourceURL"],
                "claims": matched_claims,
            })
    return kept


def _round_svg_path(path: str) -> str:
    return _SVG_DEC_RE.sub(lambda m: f"{float(m.group(1)):.1f}".rstrip("0").rstrip("."), path)


def _strip_explainer_nulls(value, *, keep_label: bool = False):
    if isinstance(value, dict):
        return {
            k: _strip_explainer_nulls(v)
            for k, v in value.items()
            if v is not None or (keep_label and k == "label")
        }
    if isinstance(value, list):
        return [_strip_explainer_nulls(v) for v in value]
    return value


def _compact_explainer_record(record: dict) -> dict:
    """Trim build-only formationEvidence, round 0.01px SVG decimals, strip safe nulls, and cap inline neighbor lists."""
    out = {k: _strip_explainer_nulls(v) for k, v in record.items() if k != "formationEvidence" and v is not None}
    minimal_fe = _minimal_formation_evidence(record)
    if minimal_fe:
        out["formationEvidence"] = minimal_fe
    for k in ("historicalForms", "histories"):
        if out.get(k) == []:
            out.pop(k, None)
    strokes = out.get("strokes")
    if isinstance(strokes, list) and strokes:
        out["strokes"] = [
            {**st, "path": _round_svg_path(st["path"])} if isinstance(st, dict) and isinstance(st.get("path"), str) else st
            for st in strokes
        ]
    comps = record.get("components")
    if isinstance(comps, list) and comps:
        compact_comps = []
        for comp in comps:
            if not isinstance(comp, dict):
                compact_comps.append(comp)
                continue
            c = _strip_explainer_nulls(comp, keep_label=True)
            if isinstance(c.get("visibleRelated"), list) and len(c["visibleRelated"]) > MAX_INLINE_RELATED:
                c["visibleRelated"] = c["visibleRelated"][:MAX_INLINE_RELATED]
            if isinstance(c.get("related"), list) and len(c["related"]) > MAX_INLINE_RELATED:
                c["related"] = c["related"][:MAX_INLINE_RELATED]
            if isinstance(c.get("relatedByRole"), dict):
                c["relatedByRole"] = {
                    role: (vals[:MAX_INLINE_RELATED] if isinstance(vals, list) else vals)
                    for role, vals in c["relatedByRole"].items()
                }
            compact_comps.append(c)
        out["components"] = compact_comps
    return out


def write_block(conn, block_id, entries):
    raw = bytearray()
    positions = []
    for scalar, record in entries:
        data = json.dumps(_compact_explainer_record(record), ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
        positions.append((scalar, block_id, len(raw), len(data)))
        raw.extend(data)
    deflater = zlib.compressobj(level=9, wbits=-15)
    compressed = deflater.compress(raw) + deflater.flush()
    conn.execute("INSERT INTO explainer_block VALUES (?,?,?)", (block_id, len(raw), compressed))
    conn.executemany("INSERT INTO explainer_glyph VALUES (?,?,?,?)", positions)


def import_explainer(conn: sqlite3.Connection, research: sqlite3.Connection, root: Path,
                     donor_path: Path, kanjivg_path: Path, literals: set[str],
                     ranked_characters: set[str] | None = None, *, priority_characters=(), vocabulary=None) -> dict:
    """Both inputs are content addressed; the completed file has no runtime archive dependency."""
    with donor_path.open("rb") as donor:
        if hashlib.file_digest(donor, "sha256").hexdigest() != DONOR_SHA256:
            raise ValueError("unexpected explainer donor digest")
        donor.seek(0)
        with ZipFile(donor) as archive:
            records = donor_records(archive)
            # Preserve source/asset notices, the font and redistribution evidence.
            # The old compressed corpus would duplicate the new indexed payload.
            for name in sorted(archive.namelist()):
                if name in DONOR_SKIP_ASSETS or (name.startswith("provenance/HistoricalForms/") and name.endswith(".svg")):
                    continue
                conn.execute("INSERT INTO asset VALUES (?,?)", (name, archive.read(name)))
    holds = {}
    decisions, addendum = load_donor_review_decisions(root)
    claim_holds = decisions["holds"] + addendum["claimHolds"]
    reviewed_claim_ids = {item["id"] for item in claim_holds}
    for item in claim_holds:
        row = research.execute("SELECT kind,subject_type,subject_id,status FROM claim WHERE id=?",
                               (item["id"],)).fetchone()
        if row is None:
            raise ValueError("unknown donor editorial decision: " + item["id"])
        if row[3] != "approved":
            holds.setdefault(item["literal"], []).append((*row[:3], item["id"]))
    stories = {}
    for literal, claim_id, text in research.execute("""
        SELECT c.subject_literal,c.id,c.text FROM current_approved_claim c
        JOIN story s ON s.claim_id=c.id
        WHERE c.locale='en' AND c.kind='mnemonic' AND s.fictional=1
        ORDER BY c.subject_literal,c.id
    """):
        if literal in stories:
            raise ValueError(f"multiple English memory aids require selection for {literal}")
        bindings = research.execute("""
            SELECT o.group_id,o.visible_form,e.selector
            FROM story_occurrence b JOIN occurrence o USING(structure_id,occurrence_id)
            LEFT JOIN claim_evidence e ON e.claim_id=b.claim_id
                AND e.claim_field='story.occurrences[' || b.ordinal || ']'
                AND e.support_type='exact-component-occurrence'
            WHERE b.claim_id=? ORDER BY b.ordinal
        """, (claim_id,)).fetchall()
        stories[literal] = text, bindings

    original = set(records)
    seen = set()
    repairs = []
    for literal, data in verified_drawings(kanjivg_path, original | literals):
        if literal in original:
            record = records[literal]
            if record["sourceSHA256"] != hashlib.sha256(data).hexdigest():
                raise ValueError(f"donor geometry source changed for {literal}")
            # Recover the five records whose parser dropped namespaced attributes.
            if record["groups"][0]["attributes"].get("element") != literal:
                fixed = read_geometry(literal, data)
                if record["strokes"] != fixed["strokes"] or record["components"]:
                    raise ValueError(f"ambiguous geometry repair for {literal}")
                record.update(groups=fixed["groups"], components=fixed["components"])
                repairs.append(literal)
        else:
            record = read_geometry(literal, data)
            record.update(explanation=None, example=None, history=None, conflict=None,
                          formationEvidence=[], historicalForms=[])
            records[literal] = record
        seen.add(literal)
    if original - seen:
        raise ValueError("missing pinned geometry for existing explainer: " + "".join(sorted(original-seen)))

    for literal, (ids, _, _) in ADAPTED_DRAWINGS.items():
        if literal not in literals:
            continue
        if literal in records:
            raise ValueError(f"unexpected inventory for adapted drawing {literal}")
        row = conn.execute("SELECT ids FROM japanese_structure WHERE scalar=? AND status='complete'",
                           (ord(literal),)).fetchone()
        if row != (ids,):
            raise ValueError(f"adapted drawing lacks matching Japanese structure for {literal}")
        record = adapted_geometry(root, literal)
        record.update(explanation=None, example=None, history=None, conflict=None,
                      formationEvidence=[], historicalForms=[])
        records[literal] = record

    connect_new_shapes(records, (records.keys() - original) | set(repairs))
    selections = load_compact_component_selections(root)
    apply_compact_selections(records, research, selections, project_root=root,
                             component_holds=addendum["componentHolds"])
    entries = []
    block_id = 0
    applied_stories = 0
    apply_editorial_holds(records, holds, DONOR_SHA256, reviewed_claim_ids)
    visual_names = project_names(records, conn, addendum["componentHolds"])
    connect_component_roles(records)
    history_selections = load_history_selections(root)
    apply_history_selections(records, research, history_selections, include_claim_id=True)
    vocabulary_counts = learner_vocabulary.project(records, vocabulary) if vocabulary is not None else {}
    previews = select_family_previews(records, ranked_characters or set(), priority_characters=priority_characters)
    try:
        radical_by_scalar = dict(conn.execute("SELECT scalar, radical_number FROM kanjidic_classical_radical").fetchall())
    except sqlite3.OperationalError:
        radical_by_scalar = {}

    def _block_sort_key(item):
        lit, rec = item
        sc = ord(lit)
        comps = rec.get("components") or []
        lead = component_identity(comps[0]) if comps else ""
        return (radical_by_scalar.get(sc, 999), lead, sc)

    for literal, record in sorted(records.items(), key=_block_sort_key):
        record.pop("memoryAid", None)
        if literal in stories:
            text, bindings = stories[literal]
            if story_matches_drawing(record, bindings):
                record["memoryAid"] = text
                applied_stories += 1
        for part in record["components"]:
            conn.executemany("INSERT INTO component_membership VALUES (?,?,?,?,?)",
                             [(ord(literal), part["id"], part["shape"], component_identity(part), role)
                              for role in part["roles"]])
        entries.append((ord(literal), record))
        if len(entries) == BLOCK_GLYPHS:
            write_block(conn, block_id, entries)
            entries = []
            block_id += 1
    if entries:
        write_block(conn, block_id, entries)
    return {**vocabulary_counts, **previews, "classicalRadicalIndexVersion": 1, "projectedVisualNames": visual_names,
            "glyphs": len(records), "originalExplainerGlyphs": len(original),
            "newDrawings": len(records.keys() - original), "dictionaryWithoutDrawing": len(literals - records.keys()), "namespaceRepairs": sorted(repairs), "donorSHA256": DONOR_SHA256,
            "kanjivgRevision": KANJIVG_REVISION, "memoryAids": applied_stories,
            "unmappedMemoryAids": len(stories) - applied_stories}
