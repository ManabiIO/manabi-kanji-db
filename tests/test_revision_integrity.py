from __future__ import annotations

import copy
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from kanjidb import learner_kanjidic
from kanjidb.validation import (
    REVIEWED_REVISIONS,
    ValidationError,
    _validate_claim_graph,
    _validate_story_target,
    claim_review_fingerprint,
    load_reviewed_fingerprints,
    source_revision,
    validate_claim,
    validate_url,
)


class RevisionIntegrityTests(unittest.TestCase):
    def test_public_citation_urls(self) -> None:
        for url in ("https://bad host/ref", "https://:443/ref", "https://host:99999/ref",
                    "https://[broken/ref", "https://user:pass@host/ref", "https://host/%2",
                    "https://host:/ref", "https://host\\path", "https://host/\nref"):
            with self.subTest(url=url), self.assertRaisesRegex(ValidationError, "registry.yaml:url:"):
                validate_url(url, Path("registry.yaml"), "url")
        validate_url("https://例.jp:8443/wiki/%E6%B8%85?oldid=1#字源", Path("registry.yaml"), "url")

    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        (self.root / REVIEWED_REVISIONS.parent).mkdir()
        self.refs = {"ref": {"source": "kanjivg-test", "revision": "1", "snapshotHash": "a" * 64, "locator": "old"}}
        self.character = {"type": "character", "literal": "泳", "codepoint": "U+6CF3"}
        self.component = {"type": "component", "id": "cmp-water"}
        self.occurrence = {"id": "g1", "component": "cmp-water", "form": "氵", "parent": None,
                           "sourceID": "g1", "strokeIDs": ["s1"], "attributes": {"original": "水"}}
        self.structure = {"id": "structure", "literal": "泳", "source": "kanjivg-test", "reference": "ref",
                          "occurrences": [self.occurrence]}
        self.imported = ([self.character], [self.component], [self.structure])
        self.label = self.claim("label", self.component, "visual-name")
        self.story = self.claim("story", self.character, "mnemonic")
        self.story["evidence"][0]["claimField"] = "story.targetReference"
        self.story["evidence"][0]["supportType"] = "exact-source-meaning-selector"
        self.story["story"] = {
            "locale": "en", "originality": "original", "targetReference": "ref", "targetSelector": "selector",
            "occurrences": [{
                "structure": "structure", "occurrence": "g1", "labelClaim": "label", "authoredForm": "水",
                "crosswalk": {"fromCodepoint": "U+6C35", "toCodepoint": "U+6C34", "sourceAttribute": "original", "reference": "ref"},
            }], "fiction": True, "textRevision": "text-v1",
        }
        self.story["evidence"].append({
            "reference": "ref", "claimField": "story.occurrences[0]",
            "supportType": "exact-component-occurrence", "selector": "g1; strokes=s1",
        })
        self.story["review"]["sourceRevision"] = source_revision(self.story["evidence"], self.refs)

    def claim(self, cid: str, subject: dict, kind: str, locale: str = "en") -> dict:
        return {
            "id": cid, "subject": copy.deepcopy(subject), "kind": kind, "locale": locale, "targetLanguage": "ja",
            "status": "approved", "revision": "claim-v1", "localizedRevision": "text-v1", "claimText": "Reviewed text",
            "author": {"name": "Author", "type": "human", "recordedAt": "2026-11-27"}, "license": "CC-BY-SA-4.0",
            "evidence": [{"reference": "ref", "claimField": "claimText", "supportType": "example", "selector": "selector"}],
            "review": {"state": "approved", "reviewer": "Reviewer", "reviewedAt": "2026-11-27",
                       "claimRevision": "claim-v1", "sourceRevision": "kanjivg-test:1:" + "a" * 64, "rationale": "Reviewed."},
        }

    def pin(self, *claims: dict) -> None:
        by_id = {claim["id"]: claim for claim in claims}
        structures = {"structure": self.structure}
        fingerprints = load_reviewed_fingerprints(self.root)
        for cid, claim in by_id.items():
            fingerprints[cid] = claim_review_fingerprint(claim, by_id, self.refs, structures)
        lines = ["version: 1", "revisions:"]
        for cid, fingerprint in sorted(fingerprints.items()):
            lines.append(f"  {cid}: {fingerprint}")
        (self.root / REVIEWED_REVISIONS).write_text("\n".join(lines) + "\n", encoding="utf-8")

    def validate_graph(self, *claims: dict) -> None:
        for claim in claims:
            validate_claim(claim, self.root / f"{claim['id']}.yaml", self.refs)
        _validate_claim_graph(self.root, list(claims), self.refs, self.imported, [])

    def test_pr_number_does_not_establish_independence(self):
        for alias in ("author", " AUTHOR  (PR #123)", "Author (pr# 1) (PR #2)", "(PR #3)"):
            with self.subTest(alias=alias):
                self.label["review"]["reviewer"] = alias
                with self.assertRaisesRegex(ValidationError, "review.reviewer"):
                    validate_claim(self.label, self.root / "label.yaml", self.refs)
        self.label["review"]["reviewer"] = "Reviewer (PR #123)"
        validate_claim(self.label, self.root / "label.yaml", self.refs)

    def test_legacy_exception_cannot_be_reused_after_an_edit(self):
        from kanjidb.validation import legacy_review_digest

        self.label["review"]["reviewer"] = "Author (PR #1)"
        legacy = {"label": legacy_review_digest(self.label, "old")}
        for field in ("review", "text", "dependency"):
            claim = copy.deepcopy(self.label)
            if field == "review":
                claim["review"]["reviewer"] = "Author (PR #2)"
            elif field == "text":
                claim["claimText"] = "Another label"
            with self.subTest(field=field), self.assertRaisesRegex(ValidationError, "review.reviewer"):
                validate_claim(claim, self.root / "label.yaml", self.refs, legacy=legacy,
                               fingerprints={"label": "new" if field == "dependency" else "old"})

    def test_story_target_resolves_exact_english_xml_position(self):
        xml = ET.fromstring("""<kanjidic2><character><literal>泳</literal><reading_meaning>
            <rmgroup><meaning m_lang="fr">nager</meaning><meaning m_lang="en">swim</meaning></rmgroup>
            <rmgroup><meaning>swimming</meaning><meaning> </meaning></rmgroup>
            </reading_meaning></character></kanjidic2>""")
        positions = learner_kanjidic.english_meaning_positions(xml)
        self.assertEqual(positions, {("泳", 1, 2), ("泳", 2, 1)})
        target = {"source": f"kanjidic2-selected-meanings-{learner_kanjidic.VERSION}"}
        for literal, group, meaning in (("泳", 1, 1), ("泳", 1, 3), ("泳", 0, 1), ("泳", 2, 2), ("永", 1, 2)):
            with self.subTest(literal=literal, group=group, meaning=meaning):
                self.story["story"]["targetSelector"] = (
                    f"character[literal='{literal}']/reading_meaning/rmgroup[{group}]/meaning[{meaning}]")
                with self.assertRaisesRegex(ValidationError, "targetSelector"):
                    _validate_story_target(self.root, self.story, target, positions)
        self.story["story"]["targetSelector"] = "character[literal='泳']/reading_meaning/rmgroup[1]/meaning[2]"
        _validate_story_target(self.root, self.story, target, positions)
        # Never resolve a previous revision against another edition's offsets.
        _validate_story_target(self.root, self.story, {"source": "kanjidic2-2026-331"}, set())

    def test_kanjipedia_targets_bind_scalar_entry_and_locator_even_for_variants(self):
        for c, entry, locator in (("渕", "kanji/0000460700", "Kanjipedia 淵 > 漢字一字 > 意味 > sense 1"),
                                  ("奈", "kotoba/0005372000", "奈良漬 (ならづけ), 由来, place spelling 奈良地方")):
            target = {"source": "kanjipedia-citation-only", "locator": locator, "externalId": entry,
                      "url": "https://www.kanjipedia.jp/" + entry,
                      "id": f"kanjipedia-priority-{entry.split('/')[1]}-u{ord(c):x}"}
            self.story["subject"]["literal"] = c
            self.story["story"]["targetSelector"] = locator
            _validate_story_target(self.root, self.story, target, None)
            for change in ({"locator": "another sense"}, {"id": target["id"][:-4] + "6df5"},
                           {"url": target["url"] + "1"}, {"externalId": "kanji/0000000001"},
                           {"externalId": "other/0000460700"}):
                with self.subTest(c=c, change=change), self.assertRaisesRegex(ValidationError, "Kanjipedia"):
                    _validate_story_target(self.root, self.story, target | change, None)

    def test_nipponica_surname_is_scoped_to_liu_and_the_cited_passage(self):
        target = {"source": "nipponica-priority-name", "id": "nipponica-liu-family-name",
                  "locator": "Nipponica family tree caption, 漢（劉氏）"}
        self.story["story"]["targetSelector"] = target["locator"]
        with self.assertRaisesRegex(ValidationError, "Nipponica"):
            _validate_story_target(self.root, self.story, target, None)
        self.story["subject"]["literal"] = "劉"
        _validate_story_target(self.root, self.story, target, None)
        with self.assertRaisesRegex(ValidationError, "Nipponica"):
            _validate_story_target(self.root, self.story, target | {"locator": "another passage"}, None)

    def test_scoped_story_meaning_cannot_cross_characters_or_extend_source_grant(self):
        target = {"source": "kanji-alive-scoped-kmeaning"}
        for literal in ("泳", "曜"):
            self.story["story"]["targetSelector"] = f"ka_data.csv[kanji='{literal}']/kmeaning"
            with self.assertRaisesRegex(ValidationError, "scoped Kanji Alive"):
                _validate_story_target(self.root, self.story, target, None)
        self.story["subject"]["literal"] = "曜"
        _validate_story_target(self.root, self.story, target, None)

    def test_approved_text_evidence_and_reference_must_match_reviewed_content(self) -> None:
        self.pin(self.label)
        self.validate_graph(self.label)
        for field in ("claimText", "evidence"):
            with self.subTest(field=field):
                claim = copy.deepcopy(self.label)
                if field == "claimText":
                    claim[field] = "Edited wording"
                else:
                    claim[field][0]["selector"] = "edited selector"
                with self.assertRaisesRegex(ValidationError, "review.label.*matching reviewed fingerprint"):
                    self.validate_graph(claim)
        self.refs["ref"]["locator"] = "edited locator"
        with self.assertRaisesRegex(ValidationError, "review.label.*matching reviewed fingerprint"):
            self.validate_graph(self.label)

    def test_reapproval_of_a_renamed_label_requires_story_review(self) -> None:
        self.pin(self.story, self.label)
        self.validate_graph(self.story, self.label)
        self.label["claimText"] = "Changed cue"
        self.pin(self.label)
        with self.assertRaisesRegex(ValidationError, "review.story.*matching reviewed fingerprint"):
            self.validate_graph(self.story, self.label)
        self.label["status"] = "stale"
        with self.assertRaisesRegex(ValidationError, "approved story requires a currently approved label"):
            self.validate_graph(self.story, self.label)

    def test_approved_story_selector_must_match_reviewed_selector(self) -> None:
        self.pin(self.story, self.label)
        self.story["story"]["targetSelector"] = "different target selector"
        self.story["evidence"][0]["selector"] = "different target selector"
        with self.assertRaisesRegex(ValidationError, "review.story.*matching reviewed fingerprint"):
            self.validate_graph(self.story, self.label)

    def test_story_specific_name_requires_the_exact_svg_occurrence(self) -> None:
        binding = self.label["evidence"][0]
        binding.update(claimField="claimText", supportType="mnemonic-visual-name", selector="g1; strokes=s1")
        self.pin(self.story, self.label)
        self.validate_graph(self.story, self.label)
        self.refs["other"] = dict(self.refs["ref"])
        for change in ({"reference": "other"}, {"selector": "g2; strokes=s1"}, {"selector": "g1; strokes=s2"}):
            with self.subTest(change=change):
                label = copy.deepcopy(self.label)
                label["evidence"][0].update(change)
                self.pin(self.story, label)
                with self.assertRaisesRegex(ValidationError, "must cite this exact drawing"):
                    self.validate_graph(self.story, label)

    def test_story_only_name_cannot_mix_general_naming_evidence(self) -> None:
        self.label["evidence"].append(dict(self.label["evidence"][0], claimField="claimText",
                                           supportType="mnemonic-visual-name"))
        self.label["evidence"][0].update(claimField="claimText", supportType="editorial-visual-name")
        with self.assertRaisesRegex(ValidationError, "scoped label text evidence"):
            validate_claim(self.label, self.root, self.refs)

    def test_story_requires_one_exact_occurrence_evidence_item(self) -> None:
        self.story["status"] = "candidate"
        self.pin(self.story, self.label)
        self.story["evidence"] = self.story["evidence"][:1]
        with self.assertRaisesRegex(ValidationError, r"story\.story\.occurrences\[0\]\.evidence: must have exactly one"):
            self.validate_graph(self.story, self.label)

    def test_story_occurrence_evidence_must_match_the_bound_group_and_strokes(self) -> None:
        self.story["status"] = "candidate"
        self.pin(self.story, self.label)
        self.story["evidence"][1]["selector"] = "g2; strokes=s2"
        with self.assertRaisesRegex(ValidationError, r"story\.story\.occurrences\[0\]\.evidence\.selector: must identify this exact"):
            self.validate_graph(self.story, self.label)

    def test_story_occurrence_evidence_must_use_the_structure_reference(self) -> None:
        self.story["status"] = "candidate"
        self.refs["other-ref"] = {**self.refs["ref"], "id": "other-ref"}
        self.pin(self.story, self.label)
        self.story["evidence"][1]["reference"] = "other-ref"
        with self.assertRaisesRegex(ValidationError, r"story\.story\.occurrences\[0\]\.evidence\.reference: must cite the exact source"):
            self.validate_graph(self.story, self.label)

    def test_story_occurrence_evidence_requires_exact_component_support(self) -> None:
        self.story["status"] = "candidate"
        self.pin(self.story, self.label)
        self.story["evidence"][1]["supportType"] = "selected-component-label"
        with self.assertRaisesRegex(ValidationError, r"story\.story\.occurrences\[0\]\.evidence\.supportType: must use exact-component-occurrence"):
            self.validate_graph(self.story, self.label)

    def test_repeated_and_split_occurrences_keep_distinct_stroke_bindings(self) -> None:
        self.story["status"] = "candidate"
        second = {"id": "g2", "component": "cmp-water", "form": "氵", "parent": None,
                  "sourceID": "g2", "strokeIDs": [], "attributes": {"element": "氵"}}
        child = {"id": "g2-child", "component": "cmp-water", "form": "氵", "parent": "g2",
                 "sourceID": "g2-child", "strokeIDs": ["s2", "s3"], "attributes": {"element": "氵"}}
        self.structure["occurrences"].extend((second, child))
        self.story["story"]["occurrences"].append({
            "structure": "structure", "occurrence": "g2", "labelClaim": "label", "authoredForm": "氵", "crosswalk": None,
        })
        self.story["evidence"].append({
            "reference": "ref", "claimField": "story.occurrences[1]",
            "supportType": "exact-component-occurrence", "selector": "g2; strokes=s2,s3",
        })
        self.pin(self.story, self.label)
        self.validate_graph(self.story, self.label)

        self.story["evidence"][1]["selector"], self.story["evidence"][2]["selector"] = (
            self.story["evidence"][2]["selector"], self.story["evidence"][1]["selector"]
        )
        with self.assertRaisesRegex(ValidationError, r"story\.story\.occurrences\[0\]\.evidence\.selector"):
            self.validate_graph(self.story, self.label)

    def test_partial_stroke_in_a_child_group_cannot_repeat_a_whole_cue(self) -> None:
        self.story["status"] = "candidate"
        self.occurrence["strokeIDs"] = ["s1", "s2", "s3"]
        self.story["evidence"][1]["selector"] = "g1; strokes=s1,s2,s3"
        fragment = self.occurrence | {"id": "g2", "sourceID": "g2", "strokeIDs": [],
                                      "attributes": {"original": "水", "partial": "true"}}
        child = self.occurrence | {"id": "g3", "sourceID": "g3", "parent": "g2", "strokeIDs": ["s4"]}
        self.structure["occurrences"].extend((fragment, child))
        bindings = self.story["story"]["occurrences"]
        bindings.append(bindings[0] | {"occurrence": "g2"})
        self.story["evidence"].append(self.story["evidence"][1] | {
            "claimField": "story.occurrences[1]", "selector": "g2; strokes=s4"})
        self.pin(self.story, self.label)
        for order in (bindings, bindings[::-1]):
            with self.subTest(first=order[0]["occurrence"]):
                self.story["story"]["occurrences"] = order
                for i, binding in enumerate(order):
                    group = binding["occurrence"]
                    strokes = "s4" if group == "g2" else "s1,s2,s3"
                    self.story["evidence"][i + 1]["selector"] = f"{group}; strokes={strokes}"
                with self.assertRaisesRegex(ValidationError, "partial stroke"):
                    self.validate_graph(self.story, self.label)

    def test_stale_story_keeps_historical_occurrence_evidence(self) -> None:
        self.refs["historic-ref"] = {**self.refs["ref"], "id": "historic-ref"}
        self.story["status"] = "stale"
        self.story["review"]["state"] = "stale"
        self.story["evidence"][1]["reference"] = "historic-ref"
        self.story["evidence"][1]["selector"] = "old-group; strokes=old-stroke"
        self.pin(self.story, self.label)
        self.validate_graph(self.story, self.label)

    def test_crosswalk_uses_the_bound_occurrences_original_form(self) -> None:
        self.story["status"] = self.label["status"] = "stale"
        self.validate_graph(self.story, self.label)
        binding = self.story["story"]["occurrences"][0]
        binding["authoredForm"] = "火"
        binding["crosswalk"]["toCodepoint"] = "U+706B"
        with self.assertRaisesRegex(ValidationError, "recorded original attribute"):
            self.validate_graph(self.story, self.label)

    def test_orphan_subjects_cannot_be_authored_claims(self) -> None:
        for subject in ({"type": "character", "literal": "火", "codepoint": "U+706B"},
                        {"type": "component", "id": "missing"},
                        {"type": "occurrence", "structure": "structure", "occurrence": "missing"},
                        {"type": "asset", "id": "missing"}):
            with self.subTest(subject=subject):
                claim = self.claim("orphan", subject, "visual-name")
                claim["status"] = "candidate"
                with self.assertRaisesRegex(ValidationError, f"unknown {subject['type']} subject"):
                    self.validate_graph(claim)

    def test_translation_rejects_wrong_source_locale_and_cycles(self) -> None:
        en = self.label
        fr = self.claim("label-fr", self.component, "visual-name", "fr")
        en["status"] = fr["status"] = "stale"
        fr["translationOf"] = {"claim": "label", "locale": "es", "textRevision": "text-v1"}
        with self.assertRaisesRegex(ValidationError, "match the source claim locale"):
            self.validate_graph(en, fr)
        fr["translationOf"]["locale"] = "en"
        en["translationOf"] = {"claim": "label-fr", "locale": "fr", "textRevision": "text-v1"}
        with self.assertRaisesRegex(ValidationError, "translation cycle"):
            self.validate_graph(en, fr)

    def test_translation_review_binds_source_text_and_stale_history_can_be_stored(self) -> None:
        fr = self.claim("label-fr", self.component, "visual-name", "fr")
        fr["translationOf"] = {"claim": "label", "locale": "en", "textRevision": "text-v1"}
        self.pin(self.label, fr)
        self.validate_graph(self.label, fr)
        self.label["claimText"] = "Changed source text with the old revision label"
        with self.assertRaisesRegex(ValidationError, "review.label-fr.*matching reviewed fingerprint"):
            self.validate_graph(fr, self.label)
        fr["status"] = self.label["status"] = "stale"
        self.label["revision"] = "claim-v2"
        self.label["localizedRevision"] = "text-v2"
        self.validate_graph(self.label, fr)

    def test_status_approved_requires_a_current_approval(self) -> None:
        self.label["review"]["state"] = "pending"
        with self.assertRaisesRegex(ValidationError, "approved status requires an approved review"):
            self.validate_graph(self.label)
