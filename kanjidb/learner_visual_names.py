"""Project reviewed visual names onto exact classical radical occurrences in Japanese drawings."""

from collections import defaultdict

from .learner_geometry import KANJIVG_REVISION


def approved_names(conn):
    # An explicitly occurrence-scoped nickname (e.g. a drying rack in
    # a story about 用) has no bearing on the radical label in other glyphs.
    scoped = {cid for (cid,) in conn.execute("""
        SELECT DISTINCT claim_id FROM claim_evidence
        WHERE claim_field='claimText' AND support_type='mnemonic-visual-name'
    """)}
    names = defaultdict(list)
    for subject, claim, text in conn.execute("""
        SELECT subject_id, id, text FROM approved_claim
        WHERE kind='visual-name' AND subject_type='component'
          AND target_language='ja' AND locale='en'
        ORDER BY subject_id, id
    """):
        if claim not in scoped:
            names[subject].append((claim, text))
    # All other senses, including older cues without an explicit scope,
    # still participate in the ambiguity check.
    general = {claim for (claim,) in conn.execute("""
        SELECT DISTINCT claim_id FROM claim_evidence WHERE
            support_type='editorial-visual-name' OR
            (reference_id='kanji-alive-radicals-csv' AND claim_field='claimText'
             AND support_type IN ('adapted-wording','adapted-kanji-alive-radical-label'))
    """)}
    return {subject: values[0] for subject, values in names.items()
            if len(values) == 1 and values[0][0] in general}


def eligible_names(record, families, names, held_occurrences):
    """Return (part, claim ID, label) only for unambiguous, individually drawn radicals."""
    character = record["character"]
    family = families.get(character)
    if family is None:
        return
    drawing_url = f"https://github.com/KanjiVG/kanjivg/blob/{KANJIVG_REVISION}/kanji/{ord(character):05x}.svg"
    if drawing_url not in record.get("sourceURLs", []):
        return
    # The source may mark both parent and child groups or the two halves of a split radical.
    radicals = [group for group in record["groups"] if group.get("parent")
                and group["attributes"].get("radical") in {"general", "tradit"}]
    if len(radicals) != 1:
        return
    group = radicals[0]
    attrs = group["attributes"]
    form = attrs.get("element", "")
    if (len(form) != 1 or families.get(form) != family or attrs.get("original", form) != form
            or any(key in attrs for key in ("part", "partial", "variant"))
            or (character, group["id"]) in held_occurrences):
        return
    name = names.get(f"cmp-u{ord(form):04x}")
    if name is None:
        return
    for part in record["components"]:
        if (part["id"] == group["id"] and part.get("groups") == [group["id"]]
                and part["shape"] == form and part.get("canonical") in (None, form)
                and part["strokes"] and part["strokes"] == group["strokes"]
                and part["roles"] == ["Part"]):
            yield part, *name


def project_names(records, conn, component_holds):
    if conn.execute(
        "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='kanjidic_classical_radical'"
    ).fetchone() is None:
        return 0
    families = {chr(scalar): number for scalar, number in conn.execute(
        "SELECT scalar, radical_number FROM kanjidic_classical_radical"
    )}
    names = approved_names(conn)
    held = {(item["character"], item["occurrence"]) for item in component_holds}
    count = 0
    for record in records.values():
        for part, claim, text in eligible_names(record, families, names, held):
            if not part.get("label"):
                part["label"] = text
                part["visualNameClaim"] = claim
                count += 1
    return count
