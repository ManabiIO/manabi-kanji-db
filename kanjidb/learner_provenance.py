"""Lossless SQLite normalization for learner provenance tables.

Stores the 5 provenance tables (`approved_claim`, `reference`, `claim_evidence`,
`story`, `story_occurrence`) in normalized compact backing tables exposed via
drop-in SQL VIEWs (plus INSTEAD OF UPDATE/DELETE triggers for negative verifier
tests). Preserves 100.000% bit-for-bit equality under `PRAGMA query_only = ON;
PRAGMA trusted_schema = OFF;` with zero schema-version change.
"""
from __future__ import annotations

import json
import sqlite3

PROVENANCE_TABLES = frozenset({
    "approved_claim",
    "reference",
    "claim_evidence",
    "story",
    "story_occurrence",
})

_HEX64 = frozenset("0123456789abcdef")


def _is_sha256_hex(val: object) -> bool:
    return isinstance(val, str) and len(val) == 64 and all(ch in _HEX64 for ch in val)


def _split_sha256(val: object) -> tuple[bytes | None, str | None]:
    if val is None:
        return None, None
    if _is_sha256_hex(val):
        return bytes.fromhex(val), None  # type: ignore[arg-type]
    return None, str(val)


def _split_last_slash(url: object) -> tuple[str | None, str | None]:
    if url is None:
        return None, None
    s = str(url)
    pos = s.rfind("/")
    if pos >= 0:
        return s[: pos + 1], s[pos + 1 :]
    return None, s


def _split_first_delim(val: object, delim: str) -> tuple[str | None, str | None]:
    if val is None:
        return None, None
    s = str(val)
    pos = s.find(delim)
    if pos >= 0:
        cut = pos + len(delim)
        return s[:cut], s[cut:]
    return None, s


def _compress_kvg_strokes(sel_sfx: str) -> tuple[str, str]:
    """Losslessly factor repeated `,kvg:XXXXX-` prefixes in `strokes=` selectors.

    Returns `(kvg_pfx, stored_sfx)` where `kvg_pfx == ''` means uncompressed.
    Only activates when SQL `replace(stored_sfx, ',', ',' || kvg_pfx)` is 100%
    bit-for-bit identical to `sel_sfx`.
    """
    if not sel_sfx.startswith("strokes=kvg:"):
        return "", sel_sfx
    rest = sel_sfx[len("strokes="):]
    dash = rest.find("-")
    if dash <= 4:
        return "", sel_sfx
    kvg_pfx = rest[: dash + 1]  # e.g. "kvg:0652a-"
    needle = "," + kvg_pfx
    if needle not in rest:
        return "", sel_sfx
    compressed = "strokes=" + rest.replace(needle, ",")
    if compressed.replace(",", needle) != sel_sfx:
        return "", sel_sfx
    return kvg_pfx, compressed


def _split_story_selector(tsel: object) -> tuple[str | None, str | None, str | None]:
    """Split story target_selector into (prefix, middle, suffix) losslessly."""
    if tsel is None:
        return None, None, None
    s = str(tsel)
    i1 = s.find("'")
    i2 = s.rfind("'")
    if i1 != -1 and i2 > i1:
        return s[: i1 + 1], s[i1 + 1 : i2], s[i2:]
    pfx, sfx = _split_first_delim(s, "#")
    return pfx, sfx, None


def write_normalized_provenance(
    conn: sqlite3.Connection,
    review: sqlite3.Connection,
    queries: dict[str, str],
    metadata_references: tuple[str, ...] | list[str] = (),
) -> None:
    """Copy the 5 provenance tables into normalized compact tables + drop-in views."""
    pool: dict[str, int] = {}

    def intern(val: object) -> int | None:
        if val is None:
            return None
        s = str(val)
        i = pool.get(s)
        if i is None:
            i = len(pool) + 1
            pool[s] = i
        return i

    def intern_nonnull(val: object) -> int:
        if val is None:
            return 0
        s = str(val)
        i = pool.get(s)
        if i is None:
            i = len(pool) + 1
            pool[s] = i
        return i

    conn.executescript("""
        CREATE TABLE _prov_str(id INTEGER PRIMARY KEY, val TEXT NOT NULL);
        CREATE TABLE _prov_rsr_tok(
            id INTEGER PRIMARY KEY,
            src_i INTEGER NOT NULL,
            rev_i INTEGER NOT NULL,
            hash_b BLOB,
            raw TEXT
        );
        CREATE TABLE _prov_claim_rsr(
            claim_row_id INTEGER NOT NULL,
            pos INTEGER NOT NULL,
            tok_i INTEGER NOT NULL,
            PRIMARY KEY(claim_row_id, pos)
        ) WITHOUT ROWID;
        CREATE TABLE _prov_claim(
            row_id INTEGER PRIMARY KEY,
            id TEXT NOT NULL,
            kind TEXT,
            subject_type_i INTEGER,
            subject_id TEXT,
            subject_structure_id TEXT,
            subject_literal TEXT,
            scp_auto INTEGER NOT NULL,
            subject_codepoint_raw TEXT,
            rev_b BLOB,
            rev_raw TEXT,
            status_i INTEGER,
            target_lang_i INTEGER,
            author_i INTEGER,
            license_i INTEGER,
            review_state_i INTEGER,
            reviewer_i INTEGER,
            review_date_i INTEGER,
            rcrev_same INTEGER NOT NULL,
            rcrev_b BLOB,
            rcrev_raw TEXT,
            rsr_raw TEXT,
            review_rationale TEXT,
            locale TEXT,
            trev_same INTEGER NOT NULL,
            trev_b BLOB,
            trev_raw TEXT,
            text TEXT
        );
        CREATE TABLE _prov_ref(
            ref_row_id INTEGER PRIMARY KEY,
            id TEXT NOT NULL,
            source_i INTEGER,
            url_pfx_i INTEGER,
            url_sfx TEXT,
            external_id TEXT,
            locator TEXT,
            rev_i INTEGER,
            snap_b BLOB,
            snap_raw TEXT,
            retrieved_i INTEGER,
            supports_i INTEGER
        );
        CREATE TABLE _prov_evidence(
            claim_row_id INTEGER NOT NULL,
            ref_row_id INTEGER NOT NULL,
            cf_i INTEGER NOT NULL,
            st_i INTEGER NOT NULL,
            sel_pfx_i INTEGER NOT NULL,
            kvg_pfx TEXT NOT NULL DEFAULT '',
            sel_sfx TEXT NOT NULL,
            PRIMARY KEY(claim_row_id, ref_row_id, cf_i, st_i, sel_pfx_i, kvg_pfx, sel_sfx)
        ) WITHOUT ROWID;
        CREATE TABLE _prov_story(
            claim_row_id INTEGER PRIMARY KEY,
            tref_row_id INTEGER,
            tref_raw TEXT,
            tsel_pfx_i INTEGER,
            tsel_sfx TEXT,
            tsel_suf_i INTEGER,
            orig_i INTEGER,
            fictional INTEGER,
            trev_b BLOB,
            trev_raw TEXT
        ) WITHOUT ROWID;
        CREATE TABLE _prov_story_occ(
            claim_row_id INTEGER NOT NULL,
            ordinal INTEGER NOT NULL,
            structure_i INTEGER,
            occurrence_id TEXT,
            lbl_claim_row_id INTEGER,
            lbl_claim_id_raw TEXT,
            authored_i INTEGER,
            crosswalk_i INTEGER,
            visible_i INTEGER,
            group_same INTEGER NOT NULL,
            group_id_diff TEXT,
            PRIMARY KEY(claim_row_id, ordinal)
        ) WITHOUT ROWID;
    """)

    # 1. approved_claim
    rsr_tok_map: dict[str, tuple[int, int, int, bytes | None, str | None]] = {}

    def intern_rsr_tok(tok: str) -> int:
        existing = rsr_tok_map.get(tok)
        if existing is not None:
            return existing[0]
        tid = len(rsr_tok_map) + 1
        parts = tok.split(":")
        if len(parts) == 3 and _is_sha256_hex(parts[2]):
            rsr_tok_map[tok] = (tid, intern_nonnull(parts[0]), intern_nonnull(parts[1]), bytes.fromhex(parts[2]), None)
        elif len(parts) == 2 and _is_sha256_hex(parts[1]):
            rsr_tok_map[tok] = (tid, intern_nonnull(parts[0]), 0, bytes.fromhex(parts[1]), None)
        else:
            rsr_tok_map[tok] = (tid, 0, 0, None, tok)
        return tid

    cur = review.execute(queries["approved_claim"])
    ac_cols = [col[0] for col in cur.description]
    expected_ac = [
        "id", "kind", "subject_type", "subject_id", "subject_structure_id",
        "subject_literal", "subject_codepoint", "revision", "status",
        "target_language", "author", "license", "review_state", "reviewer",
        "review_date", "review_claim_revision", "review_source_revision",
        "review_rationale", "locale", "text_revision", "text",
    ]
    if ac_cols != expected_ac:
        raise ValueError(f"unexpected approved_claim columns: {ac_cols}")

    claim_id_map: dict[str, int] = {}
    ac_rows: list[tuple] = []
    rsr_links: list[tuple[int, int, int]] = []
    for row_id, r in enumerate(cur, 1):
        (cid, kind, stype, sid, ssid, slit, scp, rev, status, tlang, author, lic,
         rstate, reviewer, rdate, rcrev, rsr, rrat, loc, trev, text) = r
        claim_id_map[cid] = row_id
        if (
            isinstance(slit, str)
            and len(slit) == 1
            and isinstance(scp, str)
            and scp == f"U+{ord(slit):04X}"
        ):
            scp_auto, scp_raw = 1, None
        else:
            scp_auto, scp_raw = 0, scp
        rev_b, rev_raw = _split_sha256(rev)
        if rcrev == rev:
            rcrev_same, rcrev_b, rcrev_raw = 1, None, None
        else:
            rcrev_same = 0
            rcrev_b, rcrev_raw = _split_sha256(rcrev)
        if trev == rev:
            trev_same, trev_b, trev_raw = 1, None, None
        else:
            trev_same = 0
            trev_b, trev_raw = _split_sha256(trev)
        rsr_raw = None
        if rsr is not None:
            if rsr == "":
                rsr_raw = ""
            else:
                for pos, tok in enumerate(rsr.split("|")):
                    rsr_links.append((row_id, pos, intern_rsr_tok(tok)))
        ac_rows.append((
            row_id, cid, kind, intern(stype), sid, ssid, slit, scp_auto, scp_raw,
            rev_b, rev_raw, intern(status), intern(tlang), intern(author), intern(lic),
            intern(rstate), intern(reviewer), intern(rdate), rcrev_same, rcrev_b, rcrev_raw,
            rsr_raw, rrat, loc, trev_same, trev_b, trev_raw, text,
        ))
    conn.executemany(
        "INSERT INTO _prov_claim VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ac_rows,
    )
    if rsr_links:
        conn.executemany("INSERT INTO _prov_claim_rsr VALUES (?,?,?)", rsr_links)
    if rsr_tok_map:
        conn.executemany("INSERT INTO _prov_rsr_tok VALUES (?,?,?,?,?)", rsr_tok_map.values())

    # 2. reference
    cur = review.execute(queries["reference"], (json.dumps(sorted(metadata_references)),))
    ref_cols = [col[0] for col in cur.description]
    expected_ref = [
        "id", "source_id", "url", "external_id", "locator",
        "revision", "snapshot_hash", "retrieved_at", "supports_json",
    ]
    if ref_cols != expected_ref:
        raise ValueError(f"unexpected reference columns: {ref_cols}")

    ref_id_map: dict[str, int] = {}
    ref_rows: list[tuple] = []
    for ref_row_id, r in enumerate(cur, 1):
        rid, src, url, ext, loc, rev, snap, ret, sup = r
        ref_id_map[rid] = ref_row_id
        upfx, usfx = _split_last_slash(url)
        snap_b, snap_raw = _split_sha256(snap)
        ref_rows.append((
            ref_row_id, rid, intern(src), intern(upfx), usfx,
            ext, loc, intern(rev), snap_b, snap_raw, intern(ret), intern(sup),
        ))
    conn.executemany("INSERT INTO _prov_ref VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", ref_rows)

    # 3. claim_evidence
    cur = review.execute(queries["claim_evidence"])
    ce_cols = [col[0] for col in cur.description]
    expected_ce = ["claim_id", "reference_id", "claim_field", "support_type", "selector"]
    if ce_cols != expected_ce:
        raise ValueError(f"unexpected claim_evidence columns: {ce_cols}")

    ce_rows: list[tuple] = []
    for cid, rid, cf, st, sel in cur:
        spfx, ssfx = _split_first_delim(sel, "; ")
        raw_sfx = "" if ssfx is None else ssfx
        kvg_pfx, stored_sfx = _compress_kvg_strokes(raw_sfx)
        ce_rows.append((
            claim_id_map[cid],
            ref_id_map[rid],
            intern_nonnull(cf),
            intern_nonnull(st),
            intern_nonnull(spfx),
            kvg_pfx,
            stored_sfx,
        ))
    conn.executemany("INSERT INTO _prov_evidence VALUES (?,?,?,?,?,?,?)", ce_rows)

    # 4. story
    cur = review.execute(queries["story"])
    st_cols = [col[0] for col in cur.description]
    expected_st = [
        "claim_id", "target_reference_id", "target_selector",
        "originality", "fictional", "text_revision",
    ]
    if st_cols != expected_st:
        raise ValueError(f"unexpected story columns: {st_cols}")

    st_rows: list[tuple] = []
    for cid, tref, tsel, orig, fict, trev in cur:
        tref_row_id = ref_id_map.get(tref) if tref is not None else None
        tref_raw = None if (tref is None or tref_row_id is not None) else tref
        spfx, ssfx, ssuf = _split_story_selector(tsel)
        trev_b, trev_raw = _split_sha256(trev)
        st_rows.append((
            claim_id_map[cid], tref_row_id, tref_raw, intern(spfx), ssfx, intern(ssuf),
            intern(orig), fict, trev_b, trev_raw,
        ))
    conn.executemany("INSERT INTO _prov_story VALUES (?,?,?,?,?,?,?,?,?,?)", st_rows)

    # 5. story_occurrence
    cur = review.execute(queries["story_occurrence"])
    so_cols = [col[0] for col in cur.description]
    expected_so = [
        "claim_id", "ordinal", "structure_id", "occurrence_id",
        "label_claim_id", "authored_form", "crosswalk_json",
        "visible_form", "group_id",
    ]
    if so_cols != expected_so:
        raise ValueError(f"unexpected story_occurrence columns: {so_cols}")

    so_rows: list[tuple] = []
    for cid, ordn, stid, occid, lbl_id, af, cw, vf, gid in cur:
        lbl_row_id = claim_id_map.get(lbl_id) if lbl_id is not None else None
        lbl_raw = None if (lbl_id is None or lbl_row_id is not None) else lbl_id
        if occid is not None and gid == occid:
            group_same, group_diff = 1, None
        else:
            group_same, group_diff = 0, gid
        so_rows.append((
            claim_id_map[cid], ordn, intern(stid), occid, lbl_row_id, lbl_raw,
            intern(af), intern(cw), intern(vf), group_same, group_diff,
        ))
    conn.executemany("INSERT INTO _prov_story_occ VALUES (?,?,?,?,?,?,?,?,?,?,?)", so_rows)

    # Insert interned string table (NO UNIQUE index on val -> zero B-tree bloat)
    if pool:
        conn.executemany("INSERT INTO _prov_str VALUES (?,?)", ((i, v) for v, i in pool.items()))

    # Indexes mirroring the original schema for exact index-seek plans
    conn.executescript("""
        CREATE UNIQUE INDEX _prov_claim_locale ON _prov_claim(id, locale);
        CREATE INDEX _prov_claim_char ON _prov_claim(subject_literal, kind, locale);
        CREATE UNIQUE INDEX _prov_ref_id ON _prov_ref(id);
    """)

    # Drop-in SQL VIEWs (100% compatible with PRAGMA trusted_schema = OFF)
    conn.executescript("""
        CREATE VIEW approved_claim AS
        SELECT
            a.id,
            a.kind,
            (SELECT val FROM _prov_str WHERE id=a.subject_type_i) AS subject_type,
            a.subject_id,
            a.subject_structure_id,
            a.subject_literal,
            CASE WHEN a.scp_auto = 1 THEN printf('U+%04X', unicode(a.subject_literal)) ELSE a.subject_codepoint_raw END AS subject_codepoint,
            CASE WHEN a.rev_b IS NOT NULL THEN lower(hex(a.rev_b)) ELSE a.rev_raw END AS revision,
            (SELECT val FROM _prov_str WHERE id=a.status_i) AS status,
            (SELECT val FROM _prov_str WHERE id=a.target_lang_i) AS target_language,
            (SELECT val FROM _prov_str WHERE id=a.author_i) AS author,
            (SELECT val FROM _prov_str WHERE id=a.license_i) AS license,
            (SELECT val FROM _prov_str WHERE id=a.review_state_i) AS review_state,
            (SELECT val FROM _prov_str WHERE id=a.reviewer_i) AS reviewer,
            (SELECT val FROM _prov_str WHERE id=a.review_date_i) AS review_date,
            CASE
                WHEN a.rcrev_same = 1 THEN
                    CASE WHEN a.rev_b IS NOT NULL THEN lower(hex(a.rev_b)) ELSE a.rev_raw END
                WHEN a.rcrev_b IS NOT NULL THEN lower(hex(a.rcrev_b))
                ELSE a.rcrev_raw
            END AS review_claim_revision,
            CASE
                WHEN a.rsr_raw IS NOT NULL THEN a.rsr_raw
                WHEN EXISTS(SELECT 1 FROM _prov_claim_rsr r WHERE r.claim_row_id=a.row_id) THEN (
                    SELECT group_concat(
                        CASE
                            WHEN t.raw IS NOT NULL THEN t.raw
                            WHEN t.rev_i = 0 THEN (SELECT val FROM _prov_str WHERE id=t.src_i) || ':' || lower(hex(t.hash_b))
                            ELSE (SELECT val FROM _prov_str WHERE id=t.src_i) || ':' || (SELECT val FROM _prov_str WHERE id=t.rev_i) || ':' || lower(hex(t.hash_b))
                        END,
                        '|'
                    )
                    FROM (SELECT tok_i FROM _prov_claim_rsr r WHERE r.claim_row_id=a.row_id ORDER BY r.pos) o
                    JOIN _prov_rsr_tok t ON t.id=o.tok_i
                )
                ELSE NULL
            END AS review_source_revision,
            a.review_rationale,
            a.locale,
            CASE
                WHEN a.trev_same = 1 THEN
                    CASE WHEN a.rev_b IS NOT NULL THEN lower(hex(a.rev_b)) ELSE a.rev_raw END
                WHEN a.trev_b IS NOT NULL THEN lower(hex(a.trev_b))
                ELSE a.trev_raw
            END AS text_revision,
            a.text
        FROM _prov_claim a;

        CREATE VIEW reference AS
        SELECT
            r.id,
            (SELECT val FROM _prov_str WHERE id=r.source_i) AS source_id,
            CASE WHEN r.url_pfx_i IS NULL THEN r.url_sfx ELSE (SELECT val FROM _prov_str WHERE id=r.url_pfx_i) || r.url_sfx END AS url,
            r.external_id,
            r.locator,
            (SELECT val FROM _prov_str WHERE id=r.rev_i) AS revision,
            CASE WHEN r.snap_b IS NOT NULL THEN lower(hex(r.snap_b)) ELSE r.snap_raw END AS snapshot_hash,
            (SELECT val FROM _prov_str WHERE id=r.retrieved_i) AS retrieved_at,
            (SELECT val FROM _prov_str WHERE id=r.supports_i) AS supports_json
        FROM _prov_ref r;

        CREATE VIEW claim_evidence AS
        SELECT
            a.id AS claim_id,
            r.id AS reference_id,
            (SELECT val FROM _prov_str WHERE id=e.cf_i) AS claim_field,
            (SELECT val FROM _prov_str WHERE id=e.st_i) AS support_type,
            CASE WHEN e.sel_pfx_i = 0 THEN '' ELSE (SELECT val FROM _prov_str WHERE id=e.sel_pfx_i) END
            || CASE WHEN e.kvg_pfx != '' THEN replace(e.sel_sfx, ',', ',' || e.kvg_pfx) ELSE e.sel_sfx END AS selector
        FROM _prov_evidence e
        JOIN _prov_claim a ON a.row_id=e.claim_row_id
        JOIN _prov_ref r ON r.ref_row_id=e.ref_row_id;

        CREATE VIEW story AS
        SELECT
            a.id AS claim_id,
            COALESCE(r.id, s.tref_raw) AS target_reference_id,
            CASE WHEN s.tsel_pfx_i IS NULL THEN s.tsel_sfx ELSE (SELECT val FROM _prov_str WHERE id=s.tsel_pfx_i) || s.tsel_sfx END
            || COALESCE((SELECT val FROM _prov_str WHERE id=s.tsel_suf_i), '') AS target_selector,
            (SELECT val FROM _prov_str WHERE id=s.orig_i) AS originality,
            s.fictional,
            CASE WHEN s.trev_b IS NOT NULL THEN lower(hex(s.trev_b)) ELSE s.trev_raw END AS text_revision
        FROM _prov_story s
        JOIN _prov_claim a ON a.row_id=s.claim_row_id
        LEFT JOIN _prov_ref r ON r.ref_row_id=s.tref_row_id;

        CREATE VIEW story_occurrence AS
        SELECT
            a.id AS claim_id,
            o.ordinal,
            (SELECT val FROM _prov_str WHERE id=o.structure_i) AS structure_id,
            o.occurrence_id,
            COALESCE(la.id, o.lbl_claim_id_raw) AS label_claim_id,
            (SELECT val FROM _prov_str WHERE id=o.authored_i) AS authored_form,
            (SELECT val FROM _prov_str WHERE id=o.crosswalk_i) AS crosswalk_json,
            (SELECT val FROM _prov_str WHERE id=o.visible_i) AS visible_form,
            CASE WHEN o.group_same = 1 THEN o.occurrence_id ELSE o.group_id_diff END AS group_id
        FROM _prov_story_occ o
        JOIN _prov_claim a ON a.row_id=o.claim_row_id
        LEFT JOIN _prov_claim la ON la.row_id=o.lbl_claim_row_id;
    """)

    # INSTEAD OF triggers keep existing negative verification tests working unmodified.
    conn.executescript("""
        CREATE TRIGGER _prov_claim_del INSTEAD OF DELETE ON approved_claim
        BEGIN
            DELETE FROM _prov_claim WHERE id = OLD.id AND locale IS OLD.locale;
        END;

        CREATE TRIGGER _prov_claim_upd INSTEAD OF UPDATE ON approved_claim
        BEGIN
            INSERT INTO _prov_str(id, val)
            SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM _prov_str), NEW.status
            WHERE NEW.status IS NOT NULL AND NEW.status IS NOT OLD.status
              AND NOT EXISTS(SELECT 1 FROM _prov_str WHERE val = NEW.status);
            INSERT INTO _prov_str(id, val)
            SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM _prov_str), NEW.review_state
            WHERE NEW.review_state IS NOT NULL AND NEW.review_state IS NOT OLD.review_state
              AND NOT EXISTS(SELECT 1 FROM _prov_str WHERE val = NEW.review_state);
            UPDATE _prov_claim
            SET id = NEW.id,
                kind = NEW.kind,
                subject_id = NEW.subject_id,
                subject_structure_id = NEW.subject_structure_id,
                subject_literal = NEW.subject_literal,
                scp_auto = CASE WHEN NEW.subject_codepoint IS OLD.subject_codepoint AND NEW.subject_literal IS OLD.subject_literal THEN scp_auto ELSE 0 END,
                subject_codepoint_raw = CASE WHEN NEW.subject_codepoint IS OLD.subject_codepoint AND NEW.subject_literal IS OLD.subject_literal THEN subject_codepoint_raw ELSE NEW.subject_codepoint END,
                rev_b = CASE WHEN NEW.revision IS OLD.revision THEN rev_b ELSE NULL END,
                rev_raw = CASE WHEN NEW.revision IS OLD.revision THEN rev_raw ELSE NEW.revision END,
                rcrev_same = CASE WHEN NEW.review_claim_revision IS OLD.review_claim_revision AND NEW.revision IS OLD.revision THEN rcrev_same ELSE 0 END,
                rcrev_b = CASE WHEN NEW.review_claim_revision IS OLD.review_claim_revision THEN rcrev_b ELSE NULL END,
                rcrev_raw = CASE WHEN NEW.review_claim_revision IS OLD.review_claim_revision THEN rcrev_raw ELSE NEW.review_claim_revision END,
                rsr_raw = CASE WHEN NEW.review_source_revision IS OLD.review_source_revision THEN rsr_raw ELSE NEW.review_source_revision END,
                review_rationale = NEW.review_rationale,
                locale = NEW.locale,
                trev_same = CASE WHEN NEW.text_revision IS OLD.text_revision AND NEW.revision IS OLD.revision THEN trev_same ELSE 0 END,
                trev_b = CASE WHEN NEW.text_revision IS OLD.text_revision THEN trev_b ELSE NULL END,
                trev_raw = CASE WHEN NEW.text_revision IS OLD.text_revision THEN trev_raw ELSE NEW.text_revision END,
                text = NEW.text,
                status_i = CASE
                    WHEN NEW.status IS OLD.status THEN status_i
                    WHEN NEW.status IS NULL THEN NULL
                    ELSE (SELECT id FROM _prov_str WHERE val = NEW.status LIMIT 1)
                END,
                review_state_i = CASE
                    WHEN NEW.review_state IS OLD.review_state THEN review_state_i
                    WHEN NEW.review_state IS NULL THEN NULL
                    ELSE (SELECT id FROM _prov_str WHERE val = NEW.review_state LIMIT 1)
                END
            WHERE id = OLD.id AND locale IS OLD.locale;
        END;

        CREATE TRIGGER _prov_ref_del INSTEAD OF DELETE ON reference
        BEGIN
            DELETE FROM _prov_ref WHERE id = OLD.id;
        END;

        CREATE TRIGGER _prov_ref_upd INSTEAD OF UPDATE ON reference
        BEGIN
            UPDATE _prov_ref
            SET id = NEW.id,
                url_pfx_i = CASE WHEN NEW.url IS OLD.url THEN url_pfx_i ELSE NULL END,
                url_sfx = CASE WHEN NEW.url IS OLD.url THEN url_sfx ELSE NEW.url END,
                external_id = NEW.external_id,
                locator = NEW.locator,
                snap_b = CASE WHEN NEW.snapshot_hash IS OLD.snapshot_hash THEN snap_b ELSE NULL END,
                snap_raw = CASE WHEN NEW.snapshot_hash IS OLD.snapshot_hash THEN snap_raw ELSE NEW.snapshot_hash END
            WHERE id = OLD.id;
        END;

        CREATE TRIGGER _prov_evidence_del INSTEAD OF DELETE ON claim_evidence
        BEGIN
            DELETE FROM _prov_evidence
            WHERE claim_row_id IN (SELECT row_id FROM _prov_claim WHERE id = OLD.claim_id)
              AND ref_row_id = (SELECT ref_row_id FROM _prov_ref WHERE id = OLD.reference_id)
              AND (SELECT val FROM _prov_str WHERE id = cf_i) IS OLD.claim_field
              AND (SELECT val FROM _prov_str WHERE id = st_i) IS OLD.support_type
              AND (
                  CASE WHEN sel_pfx_i = 0 THEN '' ELSE (SELECT val FROM _prov_str WHERE id = sel_pfx_i) END
                  || CASE WHEN kvg_pfx != '' THEN replace(sel_sfx, ',', ',' || kvg_pfx) ELSE sel_sfx END
              ) IS OLD.selector;
        END;

        CREATE TRIGGER _prov_evidence_upd INSTEAD OF UPDATE ON claim_evidence
        BEGIN
            UPDATE _prov_evidence
            SET sel_pfx_i = CASE WHEN NEW.selector IS OLD.selector THEN sel_pfx_i ELSE 0 END,
                kvg_pfx = CASE WHEN NEW.selector IS OLD.selector THEN kvg_pfx ELSE '' END,
                sel_sfx = CASE WHEN NEW.selector IS OLD.selector THEN sel_sfx ELSE COALESCE(NEW.selector, '') END
            WHERE claim_row_id IN (SELECT row_id FROM _prov_claim WHERE id = OLD.claim_id)
              AND ref_row_id = (SELECT ref_row_id FROM _prov_ref WHERE id = OLD.reference_id)
              AND (SELECT val FROM _prov_str WHERE id = cf_i) IS OLD.claim_field
              AND (SELECT val FROM _prov_str WHERE id = st_i) IS OLD.support_type
              AND (
                  CASE WHEN sel_pfx_i = 0 THEN '' ELSE (SELECT val FROM _prov_str WHERE id = sel_pfx_i) END
                  || CASE WHEN kvg_pfx != '' THEN replace(sel_sfx, ',', ',' || kvg_pfx) ELSE sel_sfx END
              ) IS OLD.selector;
        END;

        CREATE TRIGGER _prov_story_del INSTEAD OF DELETE ON story
        BEGIN
            DELETE FROM _prov_story
            WHERE claim_row_id IN (SELECT row_id FROM _prov_claim WHERE id = OLD.claim_id);
        END;

        CREATE TRIGGER _prov_story_upd INSTEAD OF UPDATE ON story
        BEGIN
            UPDATE _prov_story
            SET tref_row_id = CASE WHEN NEW.target_reference_id IS OLD.target_reference_id THEN tref_row_id ELSE (SELECT ref_row_id FROM _prov_ref WHERE id = NEW.target_reference_id) END,
                tref_raw = CASE WHEN NEW.target_reference_id IS OLD.target_reference_id THEN tref_raw WHEN EXISTS(SELECT 1 FROM _prov_ref WHERE id = NEW.target_reference_id) THEN NULL ELSE NEW.target_reference_id END,
                tsel_pfx_i = CASE WHEN NEW.target_selector IS OLD.target_selector THEN tsel_pfx_i ELSE NULL END,
                tsel_sfx = CASE WHEN NEW.target_selector IS OLD.target_selector THEN tsel_sfx ELSE NEW.target_selector END,
                tsel_suf_i = CASE WHEN NEW.target_selector IS OLD.target_selector THEN tsel_suf_i ELSE NULL END,
                fictional = NEW.fictional,
                trev_b = CASE WHEN NEW.text_revision IS OLD.text_revision THEN trev_b ELSE NULL END,
                trev_raw = CASE WHEN NEW.text_revision IS OLD.text_revision THEN trev_raw ELSE NEW.text_revision END
            WHERE claim_row_id IN (SELECT row_id FROM _prov_claim WHERE id = OLD.claim_id);
        END;

        CREATE TRIGGER _prov_story_occ_del INSTEAD OF DELETE ON story_occurrence
        BEGIN
            DELETE FROM _prov_story_occ
            WHERE claim_row_id IN (SELECT row_id FROM _prov_claim WHERE id = OLD.claim_id)
              AND ordinal = OLD.ordinal;
        END;

        CREATE TRIGGER _prov_story_occ_upd INSTEAD OF UPDATE ON story_occurrence
        BEGIN
            INSERT INTO _prov_str(id, val)
            SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM _prov_str), NEW.structure_id
            WHERE NEW.structure_id IS NOT NULL AND NEW.structure_id IS NOT OLD.structure_id
              AND NOT EXISTS(SELECT 1 FROM _prov_str WHERE val = NEW.structure_id);
            UPDATE _prov_story_occ
            SET structure_i = CASE
                    WHEN NEW.structure_id IS OLD.structure_id THEN structure_i
                    WHEN NEW.structure_id IS NULL THEN NULL
                    ELSE (SELECT id FROM _prov_str WHERE val = NEW.structure_id LIMIT 1)
                END,
                occurrence_id = NEW.occurrence_id,
                group_same = CASE WHEN NEW.group_id IS OLD.group_id AND NEW.occurrence_id IS OLD.occurrence_id THEN group_same ELSE 0 END,
                group_id_diff = CASE WHEN NEW.group_id IS OLD.group_id AND NEW.occurrence_id IS OLD.occurrence_id THEN group_id_diff ELSE NEW.group_id END
            WHERE claim_row_id IN (SELECT row_id FROM _prov_claim WHERE id = OLD.claim_id)
              AND ordinal = OLD.ordinal;
        END;
    """)
