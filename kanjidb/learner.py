"""Build the offline learner SQLite release without a Reader checkout."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from contextlib import closing
from urllib.request import urlopen

from . import database, learner_explainer, learner_geometry, learner_kanjidic
from .learner_metadata import ASSET_NAME, release_metadata
from .learner_kanjidic import compact_json

APPLICATION_ID = 0x4D4B4442  # MKDB
SCHEMA_VERSION = 1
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


def approved_projection(conn, review):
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
            UNION SELECT reference_id FROM written_form_pair
            UNION SELECT official_reference_id FROM written_form_pair
        ) ORDER BY r.id""",
        "official_joyo_appendix_reading": "SELECT * FROM official_joyo_appendix_reading ORDER BY spelling,reading,jmdict_entry_id",
        "joyo_appendix_character": "SELECT * FROM joyo_appendix_character ORDER BY reading_id,spelling_offset",
        "written_form_pair": "SELECT * FROM written_form_pair ORDER BY new_form,old_form",
    }
    for table, query in queries.items():
        cursor = review.execute(query)
        columns = [col[0] for col in cursor.description]
        conn.execute(f"CREATE TABLE {table} ({','.join(columns)})")
        conn.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in columns)})", cursor)
    conn.executescript("""
        CREATE UNIQUE INDEX claim_locale ON approved_claim(id,locale);
        CREATE INDEX claim_character ON approved_claim(subject_literal,kind,locale);
        CREATE INDEX role_character ON approved_component_role(character_literal,role_kind);
        CREATE INDEX role_component ON approved_component_role(visible_form,role_kind);
        CREATE INDEX reading_example_character ON approved_reading_example(character_literal,word);
        CREATE INDEX evidence_claim ON claim_evidence(claim_id);
        CREATE INDEX reference_id ON reference(id);
        CREATE UNIQUE INDEX story_identity ON story(claim_id);
        CREATE UNIQUE INDEX story_binding ON story_occurrence(claim_id,ordinal);
        CREATE INDEX appendix_glyph ON joyo_appendix_character(character_literal,reading_id);
        CREATE INDEX form_pair ON written_form_pair(new_form,old_form);
    """)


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
            conn.executescript(f"PRAGMA page_size=4096; PRAGMA foreign_keys=ON; PRAGMA application_id={APPLICATION_ID}; PRAGMA user_version={SCHEMA_VERSION};")
            conn.executescript(learner_kanjidic.SCHEMA + learner_explainer.SCHEMA)
            literals = learner_kanjidic.import_baseline(conn, paths["kanjidic2.xml.gz"], policy["records"])
            conn.execute("INSERT INTO asset VALUES (?,?)", (ASSET_NAME, release_metadata(root, literals)))
            approved_projection(conn, review)
            info = learner_explainer.import_explainer(conn, review, root, paths["kanji-explanations.zip"],
                                                      paths["kanjivg.tar.gz"], literals)
            info.update(inputHashes={k: pin[0] for k, pin in INPUTS.items()}, dictionaryCharacters=len(literals))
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
            generation = digest(staged)
            manifest = compact_json({"generation": generation, "formatVersion": SCHEMA_VERSION, **info}).encode()
            conn.execute("INSERT INTO asset VALUES ('manifest.json',?)", (manifest,))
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
            conn.commit()
        os.replace(staged, output)
    return digest(output)
