"""Project the pinned Manabi explainer and approved editorial work into indexed blocks."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import struct
import zlib
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import yaml

from .learner_geometry import KANJIVG_REVISION, read_geometry, verified_drawings

DONOR_SHA256 = "707c16fb4fbf0ce4301052bdee86bf7effcd349c5006e7fd935e97062296134d"
BLOCK_GLYPHS = 32
# The approved editorial correction supersedes this exact selector in the
# content-addressed donor. Keep other Wiktionary lessons available.
SUPERSEDED_DONOR_ORIGINS = {
    (DONOR_SHA256, "胃", "donor-e627ef97818b01104da7ad5a"):
        "https://en.wiktionary.org/w/index.php?title=%E8%83%83&oldid=92754596#Glyph_origin",
}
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
    if not bindings:
        return False
    for group_id, form, selector in bindings:
        group = groups.get(group_id)
        if not group or group["attributes"].get("element") != form:
            return False
        # The review selector orders IDs lexically. Drawing order stays in the glyph record.
        stroke_ids = sorted(record["strokes"][i]["id"] for i in group["strokes"])
        if selector != f"{group_id}; strokes={','.join(stroke_ids)}":
            return False
    return True


def apply_compact_selections(records, research, selections):
    """A reviewed role is eligible for details; short card clues are selected separately."""
    selected_families = defaultdict(set)
    for selection in selections:
        record = records.get(selection["character"])
        if record is None:
            continue
        row = research.execute("""
            SELECT r.text FROM approved_component_role r
            JOIN current_approved_claim c ON c.id=r.claim_id AND c.locale=r.locale
            WHERE r.claim_id=? AND c.revision=? AND r.character_literal=? AND r.occurrence_id=?
              AND r.visible_form=? AND r.role_kind=? AND r.locale='en'
        """, (selection["claim"], selection["revision"], selection["character"], selection["group"],
              selection["form"], selection["kind"])).fetchone()
        if row is None:
            continue  # A withdrawn or revised claim needs a new compact selection.
        part = next((p for p in record["components"] if p["id"] == selection["group"]), None)
        if part is None or part["shape"] != selection["form"] or not part["strokes"]:
            raise ValueError(f"compact selection does not match drawing: {selection['claim']}")
        if part["roles"] != ["Part"]:
            raise ValueError(f"compact selection would overwrite an existing role: {selection['claim']}")
        if selection["kind"] == "semantic-function":
            role, label = "Meaning", selection["label"]
        elif selection["kind"] == "modern-japanese-sound":
            role, label = "Sound", selection["reading"]
            part["readingRelationship"] = {
                "component": part["shape"], "readings": [label], "usefulReadings": [label],
                "defaultReading": label, "usefulExamples": [selection["example"]],
                "source": "Manabi Kanji DB reviewed occurrence: " + selection["claim"],
                "sourceSHA256": selection["revision"],
            }
        else:
            raise ValueError(f"unsupported compact role: {selection['kind']}")
        part.update(roles=[role], label=label, explanation=row[0],
                    roleContent={role: {"label": label, "explanation": row[0]}})

        canonical = selection.get("canonical") or part.get("canonical") or part["shape"]
        if canonical != part["shape"]:
            if not any(group["id"] == part["id"] and group["attributes"].get("original") == canonical
                       for group in record["groups"]):
                raise ValueError(f"canonical identity does not match drawing: {selection['claim']}")
            part["canonical"] = canonical
        selected_families[canonical, role].add(record["character"])
    return selected_families


def connect_selected_families(records, selected_families):
    """Project reviewed roles onto the lists used by both ends of Reader navigation."""
    occurrences = defaultdict(list)
    for literal, record in sorted(records.items()):
        for part in record["components"]:
            identity = part.get("canonical") or part["shape"]
            for role in part["roles"]:
                if (identity, role) in selected_families:
                    occurrences[identity, role].append((literal, part))

    for (identity, role), parts in occurrences.items():
        members = list(dict.fromkeys(literal for literal, _ in parts))
        added = [literal for literal in members if literal in selected_families[identity, role]]
        head = records.get(identity)
        if head is not None:
            uses = head.get("usedAsComponent") or []
            use = next((item for item in uses if item["role"] == role), None)
            if use is None:
                use = {"role": role, "characters": members.copy()}
                uses.append(use)
            ranked = [literal for literal in use["characters"] if literal in members]
            members = list(dict.fromkeys(ranked + members))
            use["characters"] = list(dict.fromkeys(use["characters"] + added))
            head["usedAsComponent"] = uses
        for literal, part in parts:
            # Preserve ranked donor choices between existing occurrences.
            candidates = members if literal in added else added
            peers = [other for other in candidates if other != literal]
            by_role = part.setdefault("relatedByRole", {})
            by_role[role] = list(dict.fromkeys(by_role.get(role, []) + peers))
            part["related"] = list(dict.fromkeys(part["related"] + peers))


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


def write_block(conn, block_id, entries):
    raw = bytearray()
    positions = []
    for scalar, record in entries:
        data = json.dumps(record, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
        positions.append((scalar, block_id, len(raw), len(data)))
        raw.extend(data)
    deflater = zlib.compressobj(level=9, wbits=-15)
    compressed = deflater.compress(raw) + deflater.flush()
    conn.execute("INSERT INTO explainer_block VALUES (?,?,?)", (block_id, len(raw), compressed))
    conn.executemany("INSERT INTO explainer_glyph VALUES (?,?,?,?)", positions)


def import_explainer(conn: sqlite3.Connection, research: sqlite3.Connection, root: Path,
                     donor_path: Path, kanjivg_path: Path, literals: set[str]) -> dict:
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
                if name not in {"explanations.bin.deflate", "manifest.json", "README.md", "coverage.json"}:
                    conn.execute("INSERT INTO asset VALUES (?,?)", (name, archive.read(name)))
    holds = {}
    decisions = yaml.safe_load((root / "data/coverage/donor-claim-review.yaml").read_text())
    reviewed_claim_ids = {item["id"] for item in decisions["holds"]}
    for item in decisions["holds"]:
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

    connect_new_shapes(records, (records.keys() - original) | set(repairs))
    selections = json.loads((root / "data/learner/compact-component-selections.json").read_text())
    selected_families = apply_compact_selections(records, research, selections)
    entries = []
    block_id = 0
    applied_stories = 0
    apply_editorial_holds(records, holds, DONOR_SHA256, reviewed_claim_ids)
    connect_selected_families(records, selected_families)
    for literal, record in sorted(records.items(), key=lambda item: ord(item[0])):
        if literal in stories:
            text, bindings = stories[literal]
            if story_matches_drawing(record, bindings):
                record["memoryAid"] = text
                applied_stories += 1
        for part in record["components"]:
            conn.executemany("INSERT INTO component_membership VALUES (?,?,?,?,?)",
                             [(ord(literal), part["id"], part["shape"], part.get("canonical") or part["shape"], role)
                              for role in part["roles"]])
        entries.append((ord(literal), record))
        if len(entries) == BLOCK_GLYPHS:
            write_block(conn, block_id, entries)
            entries = []
            block_id += 1
    if entries:
        write_block(conn, block_id, entries)
    return {"glyphs": len(records), "originalExplainerGlyphs": len(original),
            "newDrawings": len(records.keys() - original), "dictionaryWithoutDrawing": len(literals - records.keys()), "namespaceRepairs": sorted(repairs), "donorSHA256": DONOR_SHA256,
            "kanjivgRevision": KANJIVG_REVISION, "memoryAids": applied_stories,
            "unmappedMemoryAids": len(stories) - applied_stories}
