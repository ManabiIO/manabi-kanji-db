"""Find English stories with the same drawing cues in a standalone learner database."""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kanjidb import learner, learner_explainer
from kanjidb.validation import validate_story_crosswalk


def describe_card(record, bindings, labels):
    """Count each stroke once, even for nested groups. Keep repeated labels in order."""
    groups = {group["id"]: group for group in record["groups"]}
    covered = set()
    cues = []
    for (group_id, form, _), (label_id, text) in zip(bindings, labels, strict=True):
        group = groups[group_id]
        covered.update(group["strokes"])
        attrs = group["attributes"]
        cue = {"group": group_id, "form": form, "position": attrs.get("position"),
               "labelClaim": label_id, "label": text}
        if attrs.get("part"):
            cue.update(part=attrs["part"], element=attrs["element"], number=attrs.get("number"))
        cues.append(cue)
    # Compare the teaching label to the exact same group's meaning in both versions.
    for cue in cues:
        for part in record.get("components", ()):
            if cue["group"] not in part.get("groups", ()) or "Meaning" not in part.get("roles", ()):
                continue
            meaning = learner_explainer.family_preview_clue(record["character"], part, "Meaning")
            if meaning:
                cue["meaningLabel"] = meaning
    return {"character": record["character"], "story": record["memoryAid"], "cues": cues,
            "boundStrokes": len(covered), "totalStrokes": len(record["strokes"]),
            "unboundStrokeIDs": [stroke["id"] for i, stroke in enumerate(record["strokes"]) if i not in covered]}


def object_cues(card):
    """Use the first bound part of each split object for story comparisons.

    Keep every group on the card for selectors, positions and role evidence.
    Equal labels on separate whole objects or separately numbered sets still
    count more than once. Never hide inconsistent labels across parts.
    """
    seen = {}
    for cue in card["cues"]:
        if cue.get("part"):
            key = cue["element"], cue.get("number")
            identity = cue["form"], cue["labelClaim"]
            if key in seen:
                if seen[key] != identity:
                    raise ValueError(f"conflicting split cues for {card['character']} at {cue['group']}")
                continue
            seen[key] = identity
        yield cue


def summarize(cards, *, form=None, position=None):
    selected = []
    peers = defaultdict(list)
    objects = 0
    for card in sorted(cards, key=lambda row: row["character"]):
        if not any((form is None or cue["form"] == form) and
                   (position is None or cue["position"] == position) for cue in card["cues"]):
            continue
        selected.append(card)
        key = tuple((cue["form"], cue["labelClaim"]) for cue in object_cues(card))
        objects += len(key)
        peers[key].append(card["character"])
    shared = [chars for chars in peers.values() if len(chars) > 1]
    shared.sort(key=lambda chars: (-len(chars), chars))
    return {"form": form, "position": position, "storyCount": len(selected),
            "boundGroups": sum(len(c["cues"]) for c in selected), "cueObjects": objects,
            "boundStrokes": sum(c["boundStrokes"] for c in selected),
            "totalStrokes": sum(c["totalStrokes"] for c in selected),
            "storiesWithSharedCues": sum(map(len, shared)), "sharedSequences": shared,
            "characters": selected}


def proposed_card(record, claim, labels):
    """Compare a draft to actual Reader groups, keeping approval and export separate."""
    literal = record["character"]
    if claim["subject"]["literal"] != literal:
        raise ValueError(f"wrong candidate subject for {literal}")
    evidence = {}
    for item in claim["evidence"]:
        field = item["claimField"]
        if field.startswith("story.occurrences["):
            if field in evidence:
                raise ValueError(f"duplicate candidate evidence for {literal} at {field}")
            evidence[field] = item
    groups = {g["id"]: g["attributes"] for g in record["groups"]}
    bindings, names = [], []
    for i, cue in enumerate(claim["story"]["occurrences"]):
        field = f"story.occurrences[{i}]"
        citation = evidence.get(field, {})
        form = cue["authoredForm"]
        if cue.get("crosswalk") is not None:
            # Match approved_memory_aids' visible_form, but only when the
            # original attribute justifies using the authored label here.
            attrs = groups.get(cue["occurrence"], {})
            reference = f"kanjivg-{ord(literal):x}"
            if citation.get("reference") != reference or cue.get("structure") != f"kv-{ord(literal):x}":
                raise ValueError(f"{literal}:{field}: crosswalk must cite this drawing")
            validate_story_crosswalk(Path(literal), field, cue["crosswalk"], attrs.get("element"),
                                     form, reference, attrs.get("original"))
            form = attrs["element"]
        bindings.append((cue["occurrence"], form, citation.get("selector")))
        label = cue["labelClaim"]
        if label not in labels:
            raise ValueError(f"missing visual label {label} for {literal}")
        names.append((label, labels[label]))
    if not learner_explainer.story_matches_drawing(record, bindings):
        raise ValueError(f"candidate does not match the drawing for {literal}")
    card = describe_card(record, bindings, names)
    card["story"] = claim["claimText"]
    card["example"] = record.get("example")
    return card


def competing_cues(population, drafts, field):
    """Find the same visible forms or learner-facing words in any order, retaining repeats."""
    groups = defaultdict(list)
    for card in population:
        key = tuple(sorted(cue[field] for cue in object_cues(card)))
        if key:
            groups[key].append(card["character"])
    return sorted(sorted(chars) for chars in groups.values()
                  if len(chars) > 1 and any(c in drafts for c in chars))


def neighbors(cards, literal):
    """Compare a single card with direct peers, including reversed cues and aliases."""
    cards = list(cards)
    selected = {literal}
    if not any(card["character"] == literal for card in cards):
        raise ValueError(f"no approved English story for {literal}")
    forms = competing_cues(cards, selected, "form")
    labels = competing_cues(cards, selected, "label")
    related = selected | {c for group in forms + labels for c in group}
    report = summarize(card for card in cards if card["character"] in related)
    report.update(subject=literal, sameFormsAnyOrder=forms, sameLabelsAnyOrder=labels)
    return report


def compare_candidates(cards, drafts):
    """Count collisions against all stories, including unchanged neighbors."""
    results = {}
    for name, population in (("current", cards), ("proposed", [drafts.get(c["character"], c) for c in cards])):
        peers = summarize(population)["sharedSequences"]
        selected = [c for c in population if c["character"] in drafts]
        if len(selected) != len(drafts):
            raise ValueError("candidate missing from approved population")
        results[name] = {
            "boundStrokes": sum(c["boundStrokes"] for c in selected),
            "sharedWithAnotherStory": sorted(c for group in peers for c in group if c in drafts),
            "sameFormsAnyOrder": competing_cues(population, drafts, "form"),
            "sameLabelsAnyOrder": competing_cues(population, drafts, "label"),
        }
    results["storyCount"] = len(drafts)
    results["totalStrokes"] = sum(c["totalStrokes"] for c in drafts.values())
    results["characters"] = [{"current": c, "proposed": drafts[c["character"]]}
                             for c in sorted(cards, key=lambda c: c["character"]) if c["character"] in drafts]
    return results


def contrast_claims(conn):
    from kanjidb.yamlio import load

    labels = dict(conn.execute("SELECT id,text FROM approved_claim WHERE kind='visual-name' AND locale='en'"))
    claims = {}
    directory = Path(__file__).resolve().parents[1] / "content/candidates/contrast"
    for path in sorted(directory.glob("*.yaml")):
        claim = load(path)
        if claim["status"] != "candidate" or claim["review"]["state"] != "pending":
            raise ValueError(f"expected pending candidate in {path.name}")
        if claim["kind"] == "visual-name":
            if claim["id"] in labels:
                raise ValueError(f"candidate shadows approved label {claim['id']}")
            labels[claim["id"]] = claim["claimText"]
        elif claim["kind"] == "mnemonic":
            literal = claim["subject"]["literal"]
            if literal in claims:
                raise ValueError(f"multiple replacement stories for {literal}")
            claims[literal] = claim
    if not claims:
        raise ValueError("no contrast candidates to compare")
    return claims, labels


def adjacent_context(record):
    """Return the text next to the story, without importing source or media payloads."""
    context = {}
    if record.get("example"):
        context["example"] = {k: record["example"][k] for k in ("word", "reading") if k in record["example"]}
    texts = []
    # The takeaway can repeat a whole-character lesson, or be the only
    # available clue. A history caption can also be just a written-form pair.
    for field, objects, key in (
        ("wholeCharacterLessons", record.get("wholeCharacterLessons") or [], "text"),
        ("takeaway", [record.get("takeaway")], "text"),
        ("history", [record.get("history")], "caption"),
        ("educationalHistory", [record.get("educationalHistory")], "caption"),
    ):
        for obj in objects:
            text = (obj or {}).get(key)
            if text and text not in texts:
                texts.append(text)
                context.setdefault(field, []).append(text)
    if record.get("explanation") and record["explanation"] not in texts:
        context["explanation"] = record["explanation"]
    return context


def audit(conn, *, form=None, position=None, compare=False, neighbor=None, context=False):
    """Check the actual displayed stories and their citations before comparing them."""
    if neighbor is not None and (compare or form is not None or position is not None):
        raise ValueError("compare neighbors across the full approved corpus without other filters or candidates")
    if compare and (form is not None or position is not None):
        raise ValueError("compare candidates across all characters without form or position filters")
    if context and compare:
        raise ValueError("card context is available for approved stories only")
    pending, visual_labels = contrast_claims(conn) if compare else ({}, {})
    drafts = {}
    stories = learner_explainer.approved_memory_aids(conn)
    labels = defaultdict(list)
    for literal, label_id, text in conn.execute("""
        SELECT s.subject_literal, label.id, label.text
        FROM story_occurrence b
        JOIN approved_claim s ON s.id=b.claim_id
        JOIN approved_claim label ON label.id=b.label_claim_id AND label.locale=s.locale
        WHERE s.kind='mnemonic' AND s.locale='en' AND s.subject_type='character'
        ORDER BY s.subject_literal,b.ordinal
    """):
        labels[literal].append((label_id, text))

    cards = []
    limit = learner.MAX_EXPLAINER_BLOCK_BYTES
    for block_id, size, payload in learner.lookup_payload_rows(conn, "explainer_block", "id", limit):
        block = learner.decode_lookup_payload(payload, size, f"explainer block {block_id}", max_decoded=limit)
        for scalar, offset, length in conn.execute("""
            SELECT scalar, byte_offset, byte_length FROM explainer_glyph WHERE block_id=?
        """, (block_id,)):
            literal = chr(scalar)
            if offset < 0 or not 0 < length <= learner.MAX_EXPLAINER_GLYPH_BYTES or offset + length > len(block):
                raise ValueError(f"invalid learner glyph range for {literal}")
            record = json.loads(block[offset:offset + length])
            if record["character"] != literal:
                raise ValueError(f"wrong drawing for {literal}")
            story = stories.pop(literal, None)
            if story is None and record.get("memoryAid") is None:
                continue
            if (not story or record.get("memoryAid") != story[0]
                    or not learner_explainer.story_matches_drawing(record, story[1])):
                raise ValueError(f"unmapped or inconsistent memory aid for {literal}")
            cards.append(describe_card(record, story[1], labels[literal]))
            if context:
                cards[-1]["context"] = adjacent_context(record)
            if literal in pending:
                drafts[literal] = proposed_card(record, pending.pop(literal), visual_labels)
    if stories:
        raise ValueError(f"missing learner drawing for {min(stories)}")
    if pending:
        raise ValueError(f"missing approved story for {min(pending)}")
    if compare:
        return compare_candidates(cards, drafts)
    if neighbor is not None:
        return neighbors(cards, neighbor)
    return summarize(cards, form=form, position=position)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--neighbors", metavar="CHARACTER",
                        help="show stories with the same visible forms or label words in any order")
    parser.add_argument("--form", help="exact visible form in a bound group, e.g. 土")
    parser.add_argument("--position", help="KanjiVG position of the same bound group, e.g. left")
    parser.add_argument("--context", action="store_true",
                        help="include the example, lessons and captions beside each approved story")
    parser.add_argument("--summary-only", action="store_true", help="omit individual cards")
    parser.add_argument("--compare-candidates", action="store_true",
                        help="compare pending contrast drafts with the full approved English corpus")
    args = parser.parse_args()
    if args.context and args.summary_only:
        parser.error("--context needs individual cards")
    try:
        path = args.database.resolve(strict=True)
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
            report = audit(conn, form=args.form, position=args.position,
                           compare=args.compare_candidates, neighbor=args.neighbors, context=args.context)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.error(str(exc))
    if args.summary_only:
        report.pop("characters")
    print(json.dumps(report, ensure_ascii=False, indent=2))
