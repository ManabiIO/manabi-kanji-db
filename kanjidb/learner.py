"""Build the offline learner SQLite release without a Reader checkout."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import zlib
from collections import defaultdict
from contextlib import closing
from urllib.request import urlopen

from . import (
    codh_catalogue, codh_history, database, joyo_main_table, learner_explainer, learner_geometry, learner_kanjidic,
    learner_priority, learner_provenance, learner_structure, learner_vocabulary, word_context,
)
from .learner_metadata import (
    ASSET_NAME, COMPOUND_EVIDENCE_ASSET, project_compound_readings, release_metadata,
)
from .learner_kanjidic import compact_json
from .learner_visual_names import approved_names, eligible_names
from .validation import validate_url

APPLICATION_ID = 0x4D4B4442  # MKDB
SCHEMA_VERSION = 1
# Limits from ManabiDictionaries' KanjidicStore and DebugKanjiExplanationStore.
MAX_LEARNER_DATABASE_BYTES = 64 * 1024 * 1024
MAX_LEARNER_METADATA_BYTES = 256 * 1024
MAX_KANJIDIC_GLYPH_BYTES = 64 * 1024
MAX_KANJIDIC_COMPRESSED_BYTES = MAX_KANJIDIC_GLYPH_BYTES + 1024
MAX_EXPLAINER_BLOCK_BYTES = 2 * 1024 * 1024
MAX_EXPLAINER_GLYPH_BYTES = 200_000
MAX_EXPLAINER_STROKES = 64

INPUTS = {
    "kanjidic2.xml.gz": (learner_kanjidic.SHA256, "https://www.edrdg.org/kanjidic/kanjidic2.xml.gz"),
    "kanjivg.tar.gz": (learner_geometry.KANJIVG_SHA256,
                       f"https://codeload.github.com/KanjiVG/kanjivg/tar.gz/{learner_geometry.KANJIVG_REVISION}"),
    "kanji-explanations.zip": (learner_explainer.DONOR_SHA256,
                               "https://manabi.io/media/dictionaries/kanji/kanji-explanations-"
                               + learner_explainer.DONOR_SHA256 + ".zip"),
}


def source_path(cache, name):
    if name == "kanjidic2.xml.gz":
        return Path(__file__).resolve().parents[1] / "sources" / f"kanjidic2-{learner_kanjidic.VERSION}.xml.gz"
    if name == "kanji-explanations.zip":
        return (Path(__file__).resolve().parents[1] / "sources"
                / f"kanji-explanations-{learner_explainer.DONOR_SHA256}.zip")
    return cache / INPUTS[name][0] / name


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def required_history_selections(root: Path) -> dict[str, dict]:
    selections = json.loads((root / "data/learner/history-selections.json").read_text())
    if not isinstance(selections, list):
        raise ValueError("learner history selections must be a list")
    result = {}
    for selection in selections:
        if not isinstance(selection, dict):
            raise ValueError("learner history selection must be an object")
        character, claim_id = selection.get("character"), selection.get("claim")
        if not isinstance(character, str) or len(character) != 1 or not isinstance(claim_id, str) or not claim_id:
            raise ValueError("learner history selection requires a character and claim ID")
        if character in result:
            raise ValueError(f"duplicate learner history selection for {character}")
        result[character] = selection
    return result


def required_history_claim_ids(root: Path) -> dict[str, str]:
    selections = json.loads((root / "data/learner/history-selections.json").read_text())
    if not isinstance(selections, list):
        raise ValueError("learner history selections must be a list")
    result = {}
    for selection in selections:
        if not isinstance(selection, dict):
            raise ValueError("learner history selection must be an object")
        character, claim_id = selection.get("character"), selection.get("claim")
        if not isinstance(character, str) or len(character) != 1 or not isinstance(claim_id, str) or not claim_id:
            raise ValueError("learner history selection requires a character and claim ID")
        if character in result:
            raise ValueError(f"duplicate learner history selection for {character}")
        result[character] = claim_id
    return result


def required_current_history_selections(root: Path) -> dict[str, dict]:
    result = {}
    for selection in learner_explainer.load_history_selections(root):
        character, claim_id = selection.get("character"), selection.get("claim")
        if not isinstance(character, str) or len(character) != 1 or not isinstance(claim_id, str) or not claim_id:
            raise ValueError("learner history selection requires a character and claim ID")
        if character in result:
            raise ValueError(f"duplicate learner history selection for {character}")
        result[character] = selection
    return result


def required_history_projections(conn, selections):
    projections = {}
    for character, selection in selections.items():
        claim_id = selection["claim"]
        row = conn.execute("""
            SELECT c.text, s.project, r.url FROM approved_claim c
            JOIN claim_evidence e ON e.claim_id=c.id AND e.claim_field='claimText'
            JOIN reference r ON r.id=e.reference_id
            JOIN source s ON s.id=r.source_id
            WHERE c.id=? AND c.subject_literal=? AND c.revision=? AND c.text_revision=? AND r.id=?
              AND c.subject_type='character' AND c.kind='historical-origin' AND c.locale='en'
              AND c.target_language='ja' AND c.status='approved' AND c.review_state='approved'
              AND c.review_claim_revision=c.revision AND trim(e.selector) <> ''
        """, (claim_id, character, selection["revision"], selection["textRevision"], selection["reference"])).fetchone()
        if row is None or any(not isinstance(value, str) or not value.strip() for value in row):
            raise ValueError(f"reviewed history for {character} lacks its approved claim and citation: {claim_id}")
        text, title, url = row
        validate_url(url, Path("learner SQLite"), f"reviewedHistory.{character}.sourceURL")
        projections[character] = {"claimID": claim_id, "text": text, "sourceTitle": title, "sourceURL": url}
    return projections


def required_current_history_claim_ids(root: Path) -> dict[str, str]:
    return {character: selection["claim"]
            for character, selection in required_current_history_selections(root).items()}


def fetch_inputs(cache: Path):
    """Only acquisition touches the network. Never replace an existing pinned copy."""
    for name, (expected, url) in INPUTS.items():
        destination = source_path(cache, name)
        if destination.exists():
            if digest(destination) != expected:
                raise ValueError(f"corrupt cached input: {destination}")
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as work:
            staged = Path(work) / name
            with urlopen(url, timeout=90) as response, staged.open("xb") as output:
                while chunk := response.read(1024 * 1024):
                    output.write(chunk)
            if digest(staged) != expected:
                raise ValueError(f"{url} no longer serves the pinned {name}; restore the exact bytes at {destination}")
            os.replace(staged, destination)


# Each metadata citation field identifies the table and column it links to.
CITATION_TARGETS = {
    "assetReferences": ("reference", "id"),
    "compoundReadingReferences": ("reference", "id"),
    "displayNameReferences": ("reference", "id"),
    "meaningReferences": ("reference", "id"),
    "positionReferences": ("reference", "id"),
    "readingEvidence": ("approved_reading_example", "claim_id"),
    "claimEvidence": ("approved_claim", "id"),
}


def metadata_citations(value, location="learner-metadata.json"):
    if isinstance(value, dict):
        for field, child in value.items():
            child_location = f"{location}.{field}"
            if field not in CITATION_TARGETS:
                yield from metadata_citations(child, child_location)
                continue
            if not isinstance(child, list) or not child or any(not isinstance(ref, str) or not ref for ref in child):
                raise ValueError(f"expected citation IDs at {child_location}")
            for ref in child:
                yield field, ref, child_location
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from metadata_citations(child, f"{location}[{index}]")


def verify_compound_evidence(conn, metadata):
    usage = metadata.get("compoundReadingUsage", {})
    required = any("evidenceAsset" in reading or "evidenceID" in reading
                   for readings in usage.values() for reading in readings)
    row = conn.execute("SELECT data FROM asset WHERE name=?", (COMPOUND_EVIDENCE_ASSET,)).fetchone()
    if not row and not required:
        return  # Earlier metadata editions predate the independent evidence asset.
    if not row:
        raise ValueError(f"missing {COMPOUND_EVIDENCE_ASSET}")
    evidence = json.loads(row[0])
    if evidence["version"] != 3 or project_compound_readings(evidence, set(evidence["characters"])) != usage:
        raise ValueError("compound-reading evidence does not match the shipped qualifiers")


def verify_metadata_citations(conn, citations):
    # References must also resolve to their attribution and license in source.
    available = {}
    for table, column in set(CITATION_TARGETS.values()):
        query = (f"SELECT {column} FROM {table}" if table != "reference" else
                 "SELECT r.id FROM reference r JOIN source s ON s.id=r.source_id")
        available[table, column] = {row[0] for row in conn.execute(query)}
    for field, ref, location in citations:
        if ref not in available[CITATION_TARGETS[field]]:
            raise ValueError(f"unresolved learner citation {ref!r} at {location}")


def approved_projection(conn, review, metadata_references=()):
    # Use the research builder's eligibility views and preserve the exact claims,
    # bindings and citations. Unreviewed candidates never enter this export.
    queries = {
        "approved_claim": "SELECT * FROM current_approved_claim ORDER BY id,locale",
        "approved_reading_example": "SELECT * FROM approved_reading_example ORDER BY claim_id,locale",
        "approved_component_role": "SELECT * FROM approved_component_role ORDER BY claim_id,locale",
        "story": """SELECT s.* FROM story s
            WHERE s.claim_id IN (SELECT id FROM current_approved_claim) ORDER BY s.claim_id""",
        "story_occurrence": """SELECT b.*, o.visible_form, o.group_id
            FROM story_occurrence b JOIN occurrence o USING(structure_id,occurrence_id)
            WHERE b.claim_id IN (SELECT id FROM current_approved_claim) ORDER BY b.claim_id,b.ordinal""",
        "claim_evidence": "SELECT e.* FROM claim_evidence e WHERE e.claim_id IN (SELECT id FROM current_approved_claim) ORDER BY e.claim_id,e.reference_id,e.claim_field,e.support_type,e.selector",
        "source": "SELECT * FROM source ORDER BY id",
        "reference": """SELECT r.* FROM reference r WHERE r.id IN (
            SELECT e.reference_id FROM claim_evidence e JOIN current_approved_claim c ON c.id=e.claim_id
            UNION SELECT s.target_reference_id FROM story s JOIN current_approved_claim c ON c.id=s.claim_id
            UNION SELECT jmdict_reference_id FROM approved_reading_example
            UNION SELECT furigana_reference_id FROM approved_reading_example
            UNION SELECT reference_id FROM official_joyo_appendix_reading
            UNION SELECT jmdict_reference_id FROM official_joyo_appendix_reading
            UNION SELECT reference_id FROM official_joyo_main_table_entry
            UNION SELECT index_reference_id FROM official_joyo_main_table_entry
            UNION SELECT reference_id FROM written_form_pair
            UNION SELECT official_reference_id FROM written_form_pair
            UNION SELECT value FROM json_each(?)
        ) ORDER BY r.id""",
        "official_joyo_appendix_reading": "SELECT * FROM official_joyo_appendix_reading ORDER BY spelling,reading,jmdict_entry_id",
        "joyo_appendix_character": "SELECT * FROM joyo_appendix_character ORDER BY reading_id,spelling_offset",
        joyo_main_table.ENTRY_TABLE: "SELECT * FROM official_joyo_main_table_entry ORDER BY source_row",
        joyo_main_table.READING_TABLE: ("SELECT r.* FROM official_joyo_main_table_reading r "
                                       "JOIN official_joyo_main_table_entry e USING(character_literal) "
                                       "ORDER BY e.source_row,r.reading_ordinal"),
        "written_form_pair": "SELECT * FROM written_form_pair ORDER BY new_form,old_form",
    }
    learner_provenance.write_normalized_provenance(conn, review, queries, metadata_references)
    # Narrow lookup tables use WITHOUT ROWID covering PKs to avoid duplicate secondary index copies.
    without_rowid_pks = {
        "source": "PRIMARY KEY(id)",
        "joyo_appendix_character": "PRIMARY KEY(character_literal,reading_id,spelling_offset)",
        joyo_main_table.ENTRY_TABLE: "PRIMARY KEY(character_literal)",
        "written_form_pair": "PRIMARY KEY(id)",
    }
    for table, query in queries.items():
        if table in learner_provenance.PROVENANCE_TABLES:
            continue
        cursor = review.execute(query)
        columns = [col[0] for col in cursor.description]
        pk = without_rowid_pks.get(table)
        if pk:
            conn.execute(f"CREATE TABLE {table} ({','.join(columns)},{pk}) WITHOUT ROWID")
        else:
            conn.execute(f"CREATE TABLE {table} ({','.join(columns)})")
        conn.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in columns)})", cursor)
    conn.executescript("""
        CREATE INDEX role_character ON approved_component_role(character_literal,role_kind);
        CREATE INDEX role_component ON approved_component_role(visible_form,role_kind);
        CREATE INDEX reading_example_character ON approved_reading_example(character_literal,word);
        CREATE INDEX appendix_reading_id ON official_joyo_appendix_reading(id);
        CREATE INDEX form_pair ON written_form_pair(new_form,old_form);
        CREATE INDEX form_pair_old ON written_form_pair(old_form,new_form);
    """ + joyo_main_table.READING_INDEX_DDL)


def build_learner(root: Path, output: Path, cache: Path) -> str:
    if output.is_symlink():
        raise ValueError(f"refusing symlink output: {output}")
    paths = {name: source_path(cache, name) for name in INPUTS}
    for name, path in paths.items():
        if not path.is_file():
            raise ValueError(f"missing pinned input {path}; use fetch-learner-inputs first")
    policy = json.loads((root / "data/learner/reading-display.json").read_text())
    if policy["kanjidicSHA256"] != learner_kanjidic.SHA256:
        raise ValueError("reading policy was generated from a different KANJIDIC edition")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".learner-", dir=output.parent) as work:
        folder = Path(work)
        review_path = folder / "review.sqlite"
        database.build(root, review_path)
        staged = folder / "learner.sqlite"
        with closing(sqlite3.connect(staged)) as conn, closing(sqlite3.connect(review_path)) as review:
            conn.executescript(f"PRAGMA page_size=8192; PRAGMA foreign_keys=ON; PRAGMA application_id={APPLICATION_ID}; PRAGMA user_version={SCHEMA_VERSION};")
            conn.executescript(learner_kanjidic.SCHEMA + learner_explainer.SCHEMA
                               + codh_history.SCHEMA + codh_catalogue.SCHEMA
                               + learner_priority.SCHEMA + learner_structure.SCHEMA + word_context.schema(learner=True)
                               + word_context.spelling_schema(learner=True))
            ranked_characters = set()
            literals = learner_kanjidic.import_baseline(
                conn, paths["kanjidic2.xml.gz"], policy["records"], ranked_characters=ranked_characters
            )
            metadata = release_metadata(root, literals)
            conn.execute("INSERT INTO asset VALUES (?,?)", (ASSET_NAME, metadata))
            citations = list(metadata_citations(json.loads(metadata)))
            evidence = json.loads((root / "data/compound-reading-usage.json").read_text())
            if evidence["version"] == 3:
                evidence["characters"] = {key: value for key, value in evidence["characters"].items() if key in literals}
                conn.execute("INSERT INTO asset VALUES (?,?)", (COMPOUND_EVIDENCE_ASSET, compact_json(evidence).encode()))
            references = {ref for field, ref, _ in citations if CITATION_TARGETS[field][0] == "reference"}
            references.add(codh_history.REFERENCE_ID)
            references.update(learner_vocabulary.NONJOYO_SOURCES)
            references.add(learner_vocabulary.RECALL_JMDICT)
            references.update(learner_vocabulary.PRIORITY_SOURCES)
            references.update(word_context.REFERENCES)
            references.update(codh_catalogue.reference_ids())
            references.update((learner_priority.REFERENCE_ID, learner_structure.REFERENCE_ID))
            approved_projection(conn, review, references)
            official = joyo_main_table.verify_projection(conn)
            codh_history.verify_source_binding(conn)
            historical = codh_history.build_historical_references(conn, root)
            catalogue = codh_catalogue.build_catalogue(conn, root)
            learner_priority.verify_source_binding(conn)
            priority = learner_priority.build_priority(conn, root, extended=True)
            learner_structure.verify_source_binding(conn)
            structure = learner_structure.build_structure(conn, root)
            verify_metadata_citations(conn, citations)
            priority_characters = {chr(scalar) for scalar, in conn.execute("SELECT scalar FROM learner_priority_character")}
            info = learner_explainer.import_explainer(
                conn, review, root, paths["kanji-explanations.zip"], paths["kanjivg.tar.gz"], literals,
                ranked_characters, priority_characters=priority_characters,
                vocabulary=learner_vocabulary.install(conn, root),
            )
            info.update(inputHashes={k: pin[0] for k, pin in INPUTS.items()}, dictionaryCharacters=len(literals))
            info.update(official | historical | catalogue | priority | structure)
            info.update(word_context.install(conn, review))
            conn.execute("INSERT INTO metadata VALUES ('explainer',?)", (compact_json(info),))
            for path in sorted((root / "source-notices").rglob("*")):
                if path.is_file():
                    conn.execute("INSERT INTO asset VALUES (?,?)", (path.relative_to(root).as_posix(), path.read_bytes()))
            for name in ("LICENSE-DATA", "LICENSE-CODE"):
                conn.execute("INSERT INTO asset VALUES (?,?)", (name, (root / name).read_bytes()))
            notice = (root / "source-notices/learner-dictionary.txt").read_text().encode()
            existing = conn.execute("SELECT data FROM asset WHERE name='NOTICE.txt'").fetchone()[0]
            conn.execute("UPDATE asset SET data=? WHERE name='NOTICE.txt'", (notice + b"\n\n" + existing,))
            conn.commit()
            conn.execute("ANALYZE")
            conn.execute("VACUUM")
            generation = digest(staged)
            manifest = compact_json({"generation": generation, "formatVersion": SCHEMA_VERSION, **info}).encode()
            conn.execute("INSERT INTO asset VALUES ('manifest.json',?)", (manifest,))
            verify_integrity(conn)
            conn.commit()
        os.replace(staged, output)
    return digest(output)


def verify_integrity(conn):
    integrity_rows = conn.execute("PRAGMA integrity_check").fetchmany(10)
    foreign_key_row = conn.execute("PRAGMA foreign_key_check").fetchone()
    if integrity_rows != [("ok",)] or foreign_key_row:
        page_size = conn.execute("PRAGMA page_size").fetchone()[0]
        page_count = conn.execute("PRAGMA page_count").fetchone()[0]
        raise ValueError(
            "learner database failed integrity checks: "
            f"sqlite={sqlite3.sqlite_version}, page_size={page_size}, page_count={page_count}, "
            f"integrity_check={integrity_rows!r}, foreign_key_check={foreign_key_row!r}"
        )


def verify_optional_projections(
    conn, root, *, require_visual_names=False, require_official_joyo_examples=False,
    require_historical_references=False, require_historical_catalogue=False,
    require_priority_cohort=False, require_japanese_structure=False, require_word_contexts=False,
    require_word_spellings=False,
):
    """Check additive data when present and require each current projection on request."""
    row = conn.execute("SELECT data FROM asset WHERE name='manifest.json'").fetchone()
    if row is None:
        raise ValueError("learner snapshot lacks its manifest")
    manifest = json.loads(row[0])

    radical_tables = {"kanjidic_classical_radical": "table", "kanjidic_by_classical_radical": "index"}
    installed = dict(conn.execute(
        "SELECT name,type FROM sqlite_schema WHERE name IN (?,?)", tuple(radical_tables)
    ))
    visual_version = manifest.get("classicalRadicalIndexVersion")
    visual_count = manifest.get("projectedVisualNames")
    visual_fields = {"classicalRadicalIndexVersion", "projectedVisualNames"}
    visual = {}
    if installed or visual_fields.intersection(manifest) or require_visual_names:
        if (installed != radical_tables or type(visual_version) is not int or visual_version != 1
                or type(visual_count) is not int or visual_count < int(require_visual_names)):
            raise ValueError("learner classical radical and visual-name projection is missing or incomplete")
        columns = conn.execute("PRAGMA index_info(kanjidic_by_classical_radical)").fetchall()
        if [name for _, _, name in columns] != ["radical_number", "scalar"]:
            raise ValueError("learner classical radical lookup index is incorrect")
        visual["projectedVisualNames"] = visual_count

    official = joyo_main_table.verify_projection(
        conn, required=require_official_joyo_examples or any(key in manifest for key in joyo_main_table.COUNT_FIELDS)
    )
    if official and conn.execute("""
        SELECT 1 FROM official_joyo_main_table_entry e
        LEFT JOIN kanjidic_glyph d ON d.scalar=unicode(e.character_literal)
        WHERE d.scalar IS NULL LIMIT 1
    """).fetchone():
        raise ValueError("learner official Jōyō main-table character is missing from the dictionary")
    historical = codh_history.verify_historical_references(
        conn, root, required=require_historical_references or any(key in manifest for key in codh_history.COUNT_FIELDS)
    )
    if historical:
        codh_history.verify_source_binding(conn)
    catalogue = codh_catalogue.verify_catalogue(
        conn, root, required=require_historical_catalogue or any(key in manifest for key in codh_catalogue.COUNT_FIELDS)
    )
    priority = learner_priority.verify_priority(
        conn, root, required=require_priority_cohort or any(key in manifest for key in learner_priority.COUNT_FIELDS),
        extended=manifest.get("priorityFrequentNonJoyoCharacters") == learner_priority.EXTENDED_NON_JOYO,
    )
    if priority.get("priorityFrequentNonJoyoCharacters") == learner_priority.EXTENDED_NON_JOYO:
        learner_priority.verify_card_coverage(conn)
    structure = learner_structure.verify_structure(
        conn, root,
        required=require_japanese_structure or any(key in manifest for key in learner_structure.COUNT_FIELDS),
    )
    if structure:
        learner_structure.verify_source_binding(conn)
    spellings = word_context.verify_spellings(
        conn, root, required=require_word_spellings or word_context.SPELLING_COUNT in manifest
    )
    contexts = word_context.verify(
        conn, root, required=require_word_contexts or bool(spellings)
        or any(key in manifest for key in word_context.COUNT_FIELDS)
    )
    counts = official | historical | catalogue | priority | structure | contexts | spellings
    if any(type(manifest.get(key)) is not int or manifest[key] != count for key, count in counts.items()):
        raise ValueError("learner source projection counts differ from the manifest")
    return visual | counts


def verify_learner(
    path: Path, expected_sha256: str, *, require_current_history_ids=False, require_visual_names=False,
    require_official_joyo_examples=False, require_historical_references=False, require_historical_catalogue=False,
    require_priority_cohort=False, require_japanese_structure=False, require_word_contexts=False,
    require_word_spellings=False,
) -> dict[str, int]:
    """Qualify the exact standalone file a learner will open, without writing to it."""
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
        raise ValueError("expected a complete learner SHA-256")
    path = path.resolve(strict=True)
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = path.with_name(path.name + suffix)
        if os.path.lexists(sidecar):
            raise ValueError(f"{path}: standalone learner SQLite has a sidecar: {sidecar.name}")
    if not 0 < path.stat().st_size < MAX_LEARNER_DATABASE_BYTES:
        raise ValueError(f"{path}: learner database size must be greater than zero and smaller than "
                         f"{MAX_LEARNER_DATABASE_BYTES} bytes")
    actual = digest(path)
    if actual != expected_sha256.lower():
        raise ValueError(f"{path}: learner checksum mismatch, expected {expected_sha256}, got {actual}")

    # The released database is standalone. Qualify the hashed main file without
    # letting an adjacent journal or WAL change what SQLite reads.
    uri = path.as_uri() + "?mode=ro&immutable=1"
    try:
        with closing(sqlite3.connect(uri, uri=True)) as conn:
            if (conn.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID
                    or conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION):
                raise ValueError(f"{path}: unexpected learner SQLite identity or schema version")
            verify_integrity(conn)
            row = conn.execute("""
                SELECT CASE WHEN typeof(data) IN ('blob', 'text')
                                 AND length(CAST(data AS BLOB)) BETWEEN 1 AND ?
                            THEN CAST(data AS BLOB) END
                FROM asset WHERE name=?
            """, (MAX_LEARNER_METADATA_BYTES, ASSET_NAME)).fetchone()
            if row is None:
                raise ValueError(f"{path}: missing {ASSET_NAME}")
            if row[0] is None:
                raise ValueError(f"{path}: {ASSET_NAME} must contain 1 to {MAX_LEARNER_METADATA_BYTES} bytes")
            metadata = json.loads(row[0])
            result = verify_radical_features(metadata)
            citations = list(metadata_citations(metadata))
            verify_compound_evidence(conn, metadata)
            verify_metadata_citations(conn, citations)
            root = Path(__file__).resolve().parents[1]
            optional = verify_optional_projections(
                conn, root, require_visual_names=require_visual_names,
                require_official_joyo_examples=require_official_joyo_examples,
                require_historical_references=require_historical_references,
                require_historical_catalogue=require_historical_catalogue,
                require_priority_cohort=require_priority_cohort,
                require_japanese_structure=require_japanese_structure, require_word_contexts=require_word_contexts,
                require_word_spellings=require_word_spellings,
            )
            history_projections = None
            if require_current_history_ids:
                history_projections = required_history_projections(conn, required_current_history_selections(root))
            lookup = verify_lookup_payloads(
                conn, require_strokes=True, require_generation=True,
                required_history_projections=history_projections,
                require_priority_stories=require_priority_cohort and (
                    optional.get("priorityFrequentNonJoyoCharacters") == learner_priority.EXTENDED_NON_JOYO
                ),
            )
            return {**result, "metadataCitations": len(citations), **lookup, **optional}
    except (sqlite3.DatabaseError, AttributeError, KeyError, TypeError) as exc:
        raise ValueError(f"{path}: cannot qualify learner SQLite: {exc}") from exc


def lookup_payload_rows(conn, table, key, max_compressed):
    # Avoid materializing the compressed column in Python if Reader would reject it.
    return conn.execute(f"""
        SELECT {key}, decoded_size,
               CASE WHEN typeof(payload) IN ('blob', 'text')
                         AND length(CAST(payload AS BLOB)) BETWEEN 1 AND ?
                    THEN CAST(payload AS BLOB) END
        FROM {table}
    """, (max_compressed,))


def decode_lookup_payload(payload, size, label, *, max_decoded):
    if type(size) is not int or not 0 < size <= max_decoded:
        raise ValueError(f"invalid decoded size for {label}: expected 1 to {max_decoded} bytes")
    if payload is None:
        raise ValueError(f"invalid compressed size or storage type for {label}")
    try:
        stream = zlib.decompressobj(-15)
        raw = stream.decompress(payload, size + 1)
    except zlib.error as exc:
        raise ValueError(f"invalid DEFLATE payload for {label}") from exc
    if len(raw) > size:
        raise ValueError(f"DEFLATE payload exceeds declared size for {label}: {size} bytes")
    if not stream.eof or stream.unused_data:
        raise ValueError(f"invalid DEFLATE payload for {label}")
    if len(raw) != size:
        raise ValueError(f"incorrect decoded length for {label}: {len(raw)} != {size}")
    return raw


def verify_lookup_payloads(conn, *, require_strokes=False, require_generation=False,
                           required_history_claim_ids=None, required_history_projections=None,
                           require_priority_stories=False):
    """Read the same indexed records and compressed bytes as the consumer."""
    if required_history_projections is not None:
        required_history_claim_ids = {character: history["claimID"]
                                      for character, history in required_history_projections.items()}
    row = conn.execute("SELECT data FROM asset WHERE name='manifest.json'").fetchone()
    if row is None:
        raise ValueError("learner snapshot lacks its manifest")
    manifest = json.loads(row[0])
    if manifest.get("formatVersion") != SCHEMA_VERSION:
        raise ValueError("learner snapshot manifest has the wrong format version")
    if require_generation:
        generation = manifest.get("generation")
        if not isinstance(generation, str) or not re.fullmatch(r"[0-9a-f]{64}", generation):
            raise ValueError("learner snapshot manifest generation must be 64 lowercase hexadecimal characters")
    counts = {}
    for field, table in (("dictionaryCharacters", "kanjidic_glyph"), ("glyphs", "explainer_glyph")):
        expected = manifest.get(field)
        actual = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        if type(expected) is not int or expected <= 0 or actual != expected:
            raise ValueError(f"learner manifest {field} does not match {table}: {expected!r} != {actual}")
        counts[field] = actual

    version = manifest.get("classicalRadicalIndexVersion")
    if version is not None and (type(version) is not int or version != 1):
        raise ValueError("unsupported learner classical radical index version")
    expected_families = {}
    expected_readings = set()
    ranked = set()
    check_previews = any(field in manifest for field in learner_explainer.PREVIEW_FIELDS.values())
    priority = set()
    if check_previews or require_priority_stories:
        priority = {chr(scalar) for scalar, in conn.execute("SELECT scalar FROM learner_priority_character")}
    preview_options = defaultdict(list)
    family_links = {}
    for scalar, size, payload in lookup_payload_rows(conn, "kanjidic_glyph", "scalar", MAX_KANJIDIC_COMPRESSED_BYTES):
        character = chr(scalar)
        record = json.loads(decode_lookup_payload(
            payload, size, f"dictionary glyph {character}", max_decoded=MAX_KANJIDIC_GLYPH_BYTES
        ))
        if record.get("literal") != character:
            raise ValueError(f"dictionary glyph does not match its index for {character}")
        expected_readings.update(kanjidic_reading_rows(record, scalar))
        if check_previews and (record.get("misc") or {}).get("frequency") is not None:
            ranked.add(character)
        if version is not None:
            expected_families[character] = learner_kanjidic.classical_radical(record)
    names = {}
    if version is not None:
        actual = {chr(scalar): number for scalar, number in conn.execute(
            "SELECT scalar, radical_number FROM kanjidic_classical_radical"
        )}
        if actual != expected_families:
            raise ValueError("classical radical index differs from dictionary payloads")
        names = approved_names(conn)
    projected_names = 0

    actual_readings = set(conn.execute("SELECT reading,kind,scalar FROM kanjidic_reading"))
    if actual_readings != expected_readings:
        missing = sorted(expected_readings - actual_readings)
        extra = sorted(actual_readings - expected_readings)
        raise ValueError(
            "learner reading index differs from dictionary payload: "
            f"missing={format_reading_difference(missing)}; extra={format_reading_difference(extra)}"
        )

    vocabulary = learner_vocabulary.verification_inputs(conn, manifest)
    inherited_examples = {}
    coverage = set() if any(key in manifest for key in word_context.COUNT_FIELDS) else None
    confirmed_examples = set()
    story_fields = {"memoryAids", "unmappedMemoryAids"}
    check_stories = bool(story_fields.intersection(manifest)) or conn.execute(
        "SELECT 1 FROM sqlite_schema WHERE type IN ('table', 'view') AND name='story'"
    ).fetchone() is not None
    stories = learner_explainer.approved_memory_aids(conn) if check_stories else {}
    displayed_stories = 0
    membership = set(conn.execute("SELECT scalar,group_id,form,canonical,role FROM component_membership"))
    membership_count = len(membership)
    seen_history_claim_ids = set()
    for block_id, size, payload in lookup_payload_rows(conn, "explainer_block", "id", MAX_EXPLAINER_BLOCK_BYTES):
        block = decode_lookup_payload(payload, size, f"explainer block {block_id}", max_decoded=MAX_EXPLAINER_BLOCK_BYTES)
        end = 0
        for scalar, offset, length in conn.execute("""
            SELECT scalar,byte_offset,byte_length FROM explainer_glyph WHERE block_id=? ORDER BY byte_offset
        """, (block_id,)):
            if offset != end or not 0 < length <= MAX_EXPLAINER_GLYPH_BYTES or offset + length > len(block):
                raise ValueError(f"invalid learner glyph range for U+{scalar:04X} in block {block_id}")
            end = offset + length
            record = json.loads(block[offset:end])
            if record.get("character") != chr(scalar):
                raise ValueError(f"explainer glyph does not match its index for U+{scalar:04X}")
            expected_history_claim_id = (required_history_claim_ids or {}).get(chr(scalar))
            if expected_history_claim_id is not None:
                history = record.get("reviewedHistory")
                if not isinstance(history, dict) or history.get("claimID") != expected_history_claim_id:
                    raise ValueError(
                        f"reviewed history claim identity mismatch for {chr(scalar)}: "
                        f"expected {expected_history_claim_id!r}"
                    )
                expected_history = (required_history_projections or {}).get(chr(scalar), {})
                for field, value in expected_history.items():
                    if history.get(field) != value:
                        raise ValueError(f"reviewed history {field} does not match approved evidence for {chr(scalar)}")
                seen_history_claim_ids.add(chr(scalar))
            strokes = record.get("strokes")
            if strokes is None and require_strokes:
                raise ValueError(f"missing learner strokes for U+{scalar:04X}")
            if strokes is not None and (not isinstance(strokes, list) or len(strokes) > MAX_EXPLAINER_STROKES):
                raise ValueError(f"invalid learner strokes for U+{scalar:04X}: maximum {MAX_EXPLAINER_STROKES}")
            if coverage is not None and record.get("example") is not None:
                coverage.add(chr(scalar))
            if vocabulary is not None:
                c = chr(scalar)
                if c in vocabulary:
                    if record.get("example") != learner_vocabulary.example(record, vocabulary[c]):
                        raise ValueError(f"incorrect card vocabulary example for {c}")
                    confirmed_examples.add(c)
                elif record.get("example") is not None:
                    inherited_examples[c] = record["example"]
            story = stories.get(chr(scalar))
            expected_text = None
            if story and learner_explainer.story_matches_drawing(record, story[1]):
                expected_text = story[0]
                displayed_stories += 1
            if require_priority_stories and chr(scalar) in priority and not expected_text:
                raise ValueError(f"priority character lacks a mapped memory aid: {chr(scalar)}")
            if record.get("memoryAid") != expected_text:
                raise ValueError(f"memory aid does not match approved text and drawing for {chr(scalar)}")
            if check_previews:
                peer = chr(scalar)
                family_links[peer] = record.get("usedAsComponent") or []
                for key, option in learner_explainer.preview_candidates(peer, record, peer in ranked, peer in priority):
                    preview_options[key].append(option)
            tagged = [part for part in record["components"] if "visualNameClaim" in part]
            if tagged:
                eligible = {part["id"]: (claim, text) for part, claim, text in
                            eligible_names(record, expected_families, names, set())}
                for part in tagged:
                    if eligible.get(part["id"]) != (part["visualNameClaim"], part.get("label")):
                        raise ValueError(f"visual name differs from reviewed label or drawing: {record['character']} {part['id']}")
                projected_names += len(tagged)
            for part in record["components"]:
                indexes = part.get("strokes")
                if indexes is None and require_strokes:
                    raise ValueError(f"missing learner component stroke indexes for U+{scalar:04X} {part['id']}")
                if indexes is not None and (
                    not isinstance(indexes, list) or strokes is None or any(
                        type(index) is not int or not 0 <= index < len(strokes) for index in indexes
                    )
                ):
                    raise ValueError(f"invalid learner component stroke indexes for U+{scalar:04X} {part['id']}")
                for role in part["roles"]:
                    member = (scalar, part["id"], part["shape"], learner_explainer.component_identity(part), role)
                    if member not in membership:
                        raise ValueError(f"missing learner component membership for U+{scalar:04X} {part['id']} {role}")
                    membership.remove(member)
        if not end or end != len(block):
            raise ValueError(f"unindexed bytes in learner explainer block {block_id}")
    if version is not None and (type(manifest.get("projectedVisualNames")) is not int
                                or projected_names != manifest["projectedVisualNames"]):
        raise ValueError("projected visual-name count differs from the manifest")
    if coverage is not None:
        word_context.verify_coverage(conn, coverage)
    if vocabulary is not None:
        if confirmed_examples != vocabulary.keys():
            raise ValueError("missing card vocabulary glyph")
        totals = learner_vocabulary.counts(inherited_examples, vocabulary)
        if any(manifest[k] != v for k, v in totals.items()):
            raise ValueError("card vocabulary counts differ from the manifest")
        counts.update(totals)
    if check_stories:
        story_counts = {"memoryAids": displayed_stories, "unmappedMemoryAids": len(stories) - displayed_stories}
        if any(type(manifest.get(k)) is not int or manifest[k] != v for k, v in story_counts.items()):
            raise ValueError("learner memory aid counts differ from the manifest")
        counts.update(story_counts)
    missing_history_claim_ids = set(required_history_claim_ids or {}) - seen_history_claim_ids
    if missing_history_claim_ids:
        missing = " ".join(sorted(missing_history_claim_ids))
        raise ValueError(f"learner snapshot lacks selected reviewed history cards: {missing}")
    if membership:
        scalar, group, _, _, role = min(membership)
        raise ValueError(f"stale learner component membership for U+{scalar:04X} {group} {role}")
    if check_previews:
        counts.update(verify_family_previews(conn, manifest, family_links, preview_options, actual_readings))
    return {**counts, "componentMemberships": membership_count}


def verify_family_previews(conn, manifest, families, options, readings):
    """Reconcile every reverse family and selected clue with the final receiving cards."""
    members = defaultdict(set)
    for scalar, shape, canonical, role in conn.execute(
        "SELECT scalar,form,canonical,role FROM component_membership WHERE role IN ('Sound','Meaning','Picture')"
    ):
        peer = chr(scalar)
        if canonical in families and canonical != peer:
            members[canonical, role].add(peer)
        if shape == "亻" and canonical == "人" and role == "Meaning" and "亻" in families and peer != "亻":
            members["亻", role].add(peer)

    counts = dict.fromkeys(learner_explainer.PREVIEW_FIELDS.values(), 0)
    for literal, uses in families.items():
        for use in uses:
            role = use["role"]
            expected = members.pop((literal, role), None)
            peers = use["characters"]
            if (not isinstance(peers, list) or not expected or len(peers) != len(expected)
                    or set(peers) != expected):
                raise ValueError(f"incorrect {role} family members for {literal}")
            best = learner_explainer.best_preview(literal, use, options)
            actual = ((use.get("previewCharacter"), use.get("previewClue"))
                      if "previewCharacter" in use or "previewClue" in use else None)
            if actual != best:
                raise ValueError(f"incorrect {role} family preview for {literal}")
            if best:
                peer, clue = best
                if role == "Sound" and (clue, "ja_on", ord(peer)) not in readings:
                    raise ValueError(f"sound preview for {literal} lacks an on-reading for {peer}")
                counts[learner_explainer.PREVIEW_FIELDS[role]] += 1
    if members:
        literal, role = min(members)
        raise ValueError(f"missing {role} family for {literal}")
    if any(type(manifest.get(k)) is not int or manifest[k] != v for k, v in counts.items()):
        raise ValueError("learner family preview counts differ from the manifest")
    return counts


def kanjidic_reading_rows(record, scalar):
    """Return the reverse-index rows derived from one lossless dictionary record."""
    result = set()

    def add(values, kind, location):
        if not isinstance(values, list):
            raise ValueError(f"invalid {location} readings for U+{scalar:04X}")
        for value in values:
            if not isinstance(value, str) or not value:
                raise ValueError(f"invalid {location} reading for U+{scalar:04X}")
            result.add((value, kind, scalar))

    reading_meaning = record.get("readingMeaning")
    if reading_meaning is not None:
        if not isinstance(reading_meaning, dict):
            raise ValueError(f"invalid reading meaning for U+{scalar:04X}")
        groups = reading_meaning.get("groups", [])
        if not isinstance(groups, list):
            raise ValueError(f"invalid reading groups for U+{scalar:04X}")
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("readings", []), list):
                raise ValueError(f"invalid reading group for U+{scalar:04X}")
            for reading in group.get("readings", []):
                if not isinstance(reading, dict):
                    raise ValueError(f"invalid reading entry for U+{scalar:04X}")
                kind = reading.get("type")
                if kind in ("ja_on", "ja_kun"):
                    add([reading.get("value")], kind, kind)
        add(reading_meaning.get("nanori", []), "nanori", "nanori")

    add(record.get("additionalOnyomi", []), "ja_on", "additionalOnyomi")
    add(record.get("additionalKunyomi", []), "ja_kun", "additionalKunyomi")
    return result


def format_reading_difference(rows):
    if not rows:
        return "[]"
    reading, kind, scalar = rows[0]
    suffix = f" (and {len(rows) - 1} more)" if len(rows) > 1 else ""
    return f"[{reading!r}, {kind!r}, U+{scalar:04X}]{suffix}"


def verify_radical_features(metadata):
    expected_families = {str(number) for number in range(1, 215)}
    forms = metadata.get("radicalForms", {})
    details = metadata.get("radicalDetails", {})
    if set(forms) != expected_families or set(details) != expected_families:
        raise ValueError("learner snapshot must have all 214 radical families and their display details")
    art = []
    examples = 0
    fields = ("glyph", "canonicalGlyph", "reading", "displayName")
    for number, entries in forms.items():
        detail_entries = details[number]
        identities = [tuple(item.get(key) for key in fields) for item in entries]
        detail_identities = [tuple(item.get(key) for key in fields) for item in detail_entries]
        if (not identities or any(not glyph or not reading for glyph, _, reading, _ in identities)
                or identities != detail_identities):
            raise ValueError(f"learners see inconsistent radical display forms in family {number}")
        if not detail_entries[0].get("meaning") or not detail_entries[0].get("meaningReferences"):
            raise ValueError(f"learner snapshot lacks a cited gloss for radical family {number}")
        if not entries[0].get("examples"):
            raise ValueError(f"learner snapshot lacks examples for radical family {number}")
        examples += len(entries[0]["examples"])
        art.extend(item for entry in entries for item in entry.get("historicalForms", []))
    head = forms["47"][0]
    if head["glyph"] != "川" or not any(
        item.get("assetID") == "commons-u5ddd-oracle-sinica-svg" and item.get("status") == "approved"
        and item.get("paths") and item.get("assetReferences") for item in head.get("historicalForms", [])
    ):
        raise ValueError("learner snapshot lacks the approved, cited historical drawing for 川")
    return {"radicalFamilies": len(forms), "radicalExamples": examples, "historicalDrawings": len(art)}
