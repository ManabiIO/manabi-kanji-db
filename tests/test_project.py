from __future__ import annotations

import copy
import hashlib
import sqlite3
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import yaml

from kanjidb.database import _assets, _imported_candidates, build, input_files
from kanjidb.learner_explainer import load_donor_review_decisions, load_history_selections
from kanjidb.validation import ValidationError, load_project, validate, validate_claim, validate_registry
from kanjidb.yamlio import loads

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from import_story_seed import exact_sense
from story_labels import component_label
from audit_component_coverage import reviewed_label_disposition


class StrictYamlTests(unittest.TestCase):
    def test_rejects_duplicate_keys(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            loads("name: first\nname: second\n")

    def test_rejects_aliases_and_merge_keys(self) -> None:
        with self.assertRaisesRegex(ValueError, "aliases are not allowed"):
            loads("defaults: &defaults {a: 1}\ncopy: *defaults\n")
        with self.assertRaisesRegex(ValueError, "merge keys are not allowed"):
            loads("copy:\n  <<: {a: 1}\n")

    def test_rejects_non_string_mapping_keys(self) -> None:
        with self.assertRaisesRegex(ValueError, "mapping keys must be strings"):
            loads("1: numeric key\n")
        with self.assertRaisesRegex(ValueError, "mapping keys must be strings"):
            loads("true: bool key\n")

    def test_matches_pure_python_safe_loader_on_real_story(self) -> None:
        import yaml
        sample = (ROOT / "content/stories/en/story-en-u4f11.yaml").read_text(encoding="utf-8")
        self.assertEqual(loads(sample), yaml.load(sample, Loader=yaml.SafeLoader))


class ProjectValidationTests(unittest.TestCase):
    def test_citation_only_license_ref_is_accepted_for_scoped_references(self) -> None:
        source = {
            "id": "citation-only-source", "author": "Test owner", "project": "Test source",
            "url": "https://example.test/", "license": "LicenseRef-Citation-Only",
            "licenseVersion": "citation-only", "licenseEvidenceURL": "https://example.test/character",
            "scope": "Factual citation only; no source expression or assets redistributed",
            "attribution": "Test owner", "modifications": "No source content copied",
            "sourceLanguage": "en", "upstream": [], "revision": "rev-1", "sha256": None,
            "acquisitionMethod": "test fixture", "retrievedAt": "2026-11-29T00:00:00Z",
        }
        sources, references = validate_registry(
            {"version": 1, "sources": [source], "references": []}, Path("<test>")
        )
        self.assertIn("citation-only-source", sources)
        self.assertEqual(references, {})

    def test_unicode_license_ref_is_accepted_for_scoped_references(self) -> None:
        source = {
            "id": "unicode-ucd-source", "author": "Unicode, Inc.", "project": "Unicode Character Database",
            "url": "https://www.unicode.org/Public/17.0.0/ucd/", "license": "LicenseRef-Unicode-3.0",
            "licenseVersion": "3.0", "licenseEvidenceURL": "https://www.unicode.org/license.txt",
            "scope": "Only exact Unicode data fields covered by the Unicode License V3",
            "attribution": "Unicode, Inc.", "modifications": "Selected the exact scoped data fields",
            "sourceLanguage": "und", "upstream": [], "revision": "17.0.0", "sha256": None,
            "acquisitionMethod": "test fixture", "retrievedAt": "2026-11-30T00:00:00Z",
        }
        sources, references = validate_registry(
            {"version": 1, "sources": [source], "references": []}, Path("<test>")
        )
        self.assertIn("unicode-ucd-source", sources)
        self.assertEqual(references, {})

    def test_babelstone_waiver_is_scoped_and_retains_upstream_lineage(self) -> None:
        source = {
            "id": "babelstone-ids-source", "author": "Andrew West and contributors",
            "project": "BabelStone Ideographic Description Sequences",
            "url": "https://www.babelstone.co.uk/CJK/IDS.TXT",
            "license": "LicenseRef-BabelStone-IDS-Waiver",
            "licenseVersion": "data-only personal and commercial use and presentation waiver",
            "licenseEvidenceURL": "https://www.babelstone.co.uk/CJK/IDS.TXT",
            "scope": "BabelStone data and presentation only under the source's stated waiver",
            "attribution": "Andrew West and contributors, BabelStone IDS",
            "modifications": "Selected Japanese-source IDS fields",
            "sourceLanguage": "und",
            "upstream": ["Kawabata Taichi", "John Knightley", "IRG member-body submissions"],
            "revision": "2025-06-27", "sha256": "a" * 64,
            "acquisitionMethod": "official HTTPS source", "retrievedAt": "2026-12-03T00:00:00Z",
        }
        sources, references = validate_registry(
            {"version": 1, "sources": [source], "references": []}, Path("<test>")
        )
        self.assertIn("babelstone-ids-source", sources)
        self.assertEqual(references, {})

    def test_project_validates_with_reviewed_story_content(self) -> None:
        claims, sources, references = validate(ROOT)
        self.assertGreaterEqual(claims, 709)
        self.assertGreaterEqual(sources, 17)
        self.assertGreaterEqual(references, 6682)
        manifest = yaml.safe_load((ROOT / "data/story-seed-manifest.yaml").read_text())
        disposition = manifest["reviewDisposition"]
        self.assertEqual(
            disposition["approvedStoryCount"],
            sum(claim["kind"] == "mnemonic" for claim in manifest["claims"]),
        )
        self.assertEqual(
            disposition["approvedVisualNameCount"],
            sum(claim["kind"] == "visual-name" for claim in manifest["claims"]),
        )
        self.assertEqual(
            len(manifest["claims"]),
            disposition["approvedStoryCount"] + disposition["approvedVisualNameCount"],
        )

    def test_donor_vocabulary_manifest_accounts_for_bound_and_withheld_examples(self) -> None:
        manifest = yaml.safe_load((ROOT / "data/coverage/donor-v26-reading-examples.yaml").read_text())
        self.assertEqual(manifest["counts"], {"donorExamples": 100, "boundExamples": 98, "withheldExamples": 2})
        self.assertEqual(len(manifest["items"]), 100)
        self.assertEqual(sum("claim" in item for item in manifest["items"]), 98)
        self.assertEqual(sum("intake" in item for item in manifest["items"]), 2)

    def test_donor_claim_review_manifest_matches_fingerprint_ledger(self) -> None:
        manifest = yaml.safe_load((ROOT / "data/coverage/donor-claim-review.yaml").read_text())
        revisions = yaml.safe_load((ROOT / "data/reviewed-claim-revisions.yaml").read_text())["revisions"]
        approved = manifest["approvedClaims"]
        self.assertEqual(manifest["counts"], {"reviewedCandidates": 192, "approved": 181, "heldForRevision": 11})
        self.assertEqual(len(approved), len(set(approved)))
        self.assertTrue(set(approved) <= revisions.keys())
        self.assertEqual(len(manifest["holds"]), 11)

    def test_donor_review_addendum_preserves_receipt_and_holds_current_candidate(self) -> None:
        manifest, addendum = load_donor_review_decisions(ROOT)
        claim_id = "donor-2309499731cf457fe54014f0"
        donor_claim = yaml.safe_load((ROOT / f"content/donor/{claim_id}.yaml").read_text())

        self.assertIn(claim_id, manifest["approvedClaims"])
        self.assertNotIn(claim_id, {item["id"] for item in manifest["holds"]})
        self.assertEqual(addendum["reviewedAt"], "2026-12-01")
        self.assertTrue(addendum["reviewer"])
        self.assertEqual(addendum["baseFingerprint"],
                         "a363d93d970cdd290f026674a97767c879e9c568590b096ba22088401e426e48")
        self.assertEqual([(item["id"], item["literal"], item["kind"])
                          for item in addendum["claimHolds"]],
                         [(claim_id, "男", "historical-origin")])
        self.assertTrue(addendum["claimHolds"][0]["rationale"])
        self.assertEqual(donor_claim["status"], "candidate")
        self.assertEqual(donor_claim["review"]["state"], "approved")
        self.assertEqual(len(addendum["componentHolds"]), 1)
        role_hold = addendum["componentHolds"][0]
        self.assertEqual((role_hold["sourceSHA256"], role_hold["character"],
                          role_hold["occurrence"], role_hold["visibleForm"],
                          role_hold["role"], role_hold["label"]),
                         ("d817d29345fa070ce0d17e0533f8bb0b472a87c7053c46898f99e2875a220d50",
                          "男", "kvg:07537-g2", "力", "Meaning", "strength"))
        self.assertTrue(role_hold["rationale"])
        self.assertEqual(role_hold["reviewedAt"], "2026-12-01")
        self.assertTrue(role_hold["reviewer"])

    def test_history_addendum_preserves_original_selection_receipt(self) -> None:
        selections_path = ROOT / "data/learner/history-selections.json"
        addendum_path = ROOT / "data/learner/history-selections-addendum-2026-12-01.yaml"
        base = json.loads(selections_path.read_text())
        addendum = yaml.safe_load(addendum_path.read_text())
        current = load_history_selections(ROOT)

        self.assertEqual(addendum["baseFingerprint"],
                         "e8b4859de85dea0c8e0ea9a3ea1ca8c75388c963cd4a2c0c2e11411d2b737dc1")
        self.assertEqual([(item["character"], item["claim"]) for item in current[:len(base)]],
                         [(item["character"], item["claim"]) for item in base])
        dec1 = current[len(base):len(base) + len(addendum["selections"])]
        self.assertEqual(dec1, addendum["selections"])
        self.assertEqual({item["character"] for item in dec1},
                         {"後", "生", "間", "男", "発"})
        for later_path in sorted(ROOT.glob("data/learner/history-selections-addendum-*.yaml")):
            later = yaml.safe_load(later_path.read_text())
            self.assertEqual(later["baseManifest"], "data/learner/history-selections.json")
            self.assertEqual(later["baseFingerprint"], hashlib.sha256(selections_path.read_bytes()).hexdigest())
            self.assertTrue(later["reviewer"])
            self.assertRegex(later["reviewedAt"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertTrue(later["selections"])
        self.assertEqual(addendum["reviewedAt"], "2026-12-01")
        self.assertTrue(addendum["reviewer"])
        dec2 = yaml.safe_load((ROOT / "data/learner/history-selections-addendum-2026-12-02.yaml").read_text())
        self.assertEqual(dec2["reviewer"], "OpenAI Codex independent editorial review (/root/formation_second_read)")
        self.assertEqual([(item["character"], item["claim"], item["reference"])
                          for item in dec2["selections"]], [
                              ("事", "historical-origin-u4e8b", "cuhk-formation-u4e8b"),
                              ("前", "historical-origin-u524d", "cuhk-formation-u524d"),
                              ("民", "historical-origin-u6c11", "cuhk-formation-u6c11"),
                          ])
        dec2b = yaml.safe_load((ROOT / "data/learner/history-selections-addendum-2026-12-02b.yaml").read_text())
        # Keep the shipped twenty pinned while allowing later independently reviewed addenda.
        archived = base + dec1 + dec2["selections"] + dec2b["selections"]
        self.assertEqual(len(archived), 20)
        self.assertEqual(current[:len(archived)], archived)
        self.assertEqual([(item["character"], item["claim"], item["reference"])
                          for item in dec2b["selections"]], [
                              ("五", "historical-origin-u4e94", "cuhk-formation-u4e94"),
                              ("対", "historical-origin-u5bfe", "cuhk-formation-u5c0d"),
                              ("党", "historical-origin-u515a", "cuhk-formation-u9ee8"),
                              ("合", "historical-origin-u5408", "cuhk-formation-u5408"),
                              ("市", "historical-origin-u5e02", "cuhk-formation-u5e02"),
                          ])
        approved_history = {
            "五": "Some scholars read two crossed strokes in oracle-bone inscriptions as an early way to write five. In Japanese today, 五つ (いつつ) means “five things.”",
            "対": "Modern Japanese 対 is a shorter form of 對. In early texts, 對 could mean “to reply,” a sense you still see in 応対 (“responding to someone”).",
            "党": "The older form 黨 has 黑 at the bottom. 黨 once named a local group of families, and the group sense is familiar from 政党 (“political party”).",
            "合": "One oracle-bone inscription uses 合 for joining a group. That sense is familiar from 合流, which can describe two rivers joining.",
            "市": "A bronze inscription uses 市 for “market,” and the same sense appears in the Man’yōshū. It survives in 朝市 (あさいち), “morning market.”",
        }
        for selection in dec2b["selections"]:
            claim = yaml.safe_load((ROOT / "content/teaching" / f"{selection['claim']}.yaml").read_text())
            self.assertEqual(claim["claimText"], approved_history[selection["character"]])
            self.assertEqual(selection["revision"], claim["revision"])
            self.assertEqual(selection["textRevision"], claim["localizedRevision"])
        amended_texts = {
            "男": "Early forms of 男 combine a field with a tool for tilling soil. In modern 男, the bottom component 力 comes from that tool shape.",
            "後": "One interpretation of an early form of 後 sees a foot tied with cord, suggesting falling behind.",
            "間": "A traditional reading of 閒 sees moonlight through a gap in a gate. The form used in Japanese today, 間, has 日 inside 門.",
            "事": "An early written form was shared by 事, 史, 吏, and 使. Bronze inscriptions already use 事 for official duties, a sense still visible in 事務 (“office work”).",
            "前": "An early form of 前, 歬, meant “to go forward.” Bronze inscriptions also use the character for “earlier,” a sense familiar from 前回 (“last time”).",
            "民": "Early bronze forms of 民 include an eye shape. By then, 民 was used for “the people,” the sense in 住民 (“residents”).",
        }
        for selection in current:
            character = selection["character"]
            if character not in amended_texts:
                continue
            with self.subTest(character=character):
                claim = yaml.safe_load((ROOT / "content/teaching" / f"{selection['claim']}.yaml").read_text())
                self.assertEqual(claim["status"], "approved")
                self.assertEqual(claim["claimText"], amended_texts[character])
                self.assertEqual(selection["revision"], claim["revision"])
                self.assertEqual(selection["textRevision"], claim["localizedRevision"])
                self.assertEqual(selection["revisionReview"]["reviewedAt"], "2026-12-02")
                self.assertEqual(selection["revisionReview"]["reviewer"], claim["review"]["reviewer"])

    def test_history_selection_loader_accepts_independently_pinned_batches(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            learner = root / "data/learner"
            learner.mkdir(parents=True)
            base = [{"character": "一", "claim": "historical-origin-u4e00"}]
            manifest = learner / "history-selections.json"
            manifest.write_text(json.dumps(base, ensure_ascii=False, indent=2) + "\n")
            fingerprint = hashlib.sha256(manifest.read_bytes()).hexdigest()
            for filename, date, character in (
                ("2026-12-01", "2026-12-01", "二"),
                ("2026-12-02", "2026-12-02", "三"),
                ("2026-12-02b", "2026-12-02", "四"),
            ):
                batch = {
                    "version": 1,
                    "reviewer": "Independent reviewer",
                    "reviewedAt": date,
                    "baseManifest": "data/learner/history-selections.json",
                    "baseFingerprint": fingerprint,
                    "selections": [{
                        "character": character,
                        "claim": f"historical-origin-u{ord(character):04x}",
                        "revision": "1" * 64,
                        "textRevision": "2" * 64,
                        "reference": f"kanjipedia-u{ord(character):04x}",
                    }],
                }
                (learner / f"history-selections-addendum-{filename}.yaml").write_text(
                    yaml.safe_dump(batch, allow_unicode=True, sort_keys=False)
                )
            self.assertEqual([item["character"] for item in load_history_selections(root)], ["一", "二", "三", "四"])

            same_day_path = learner / "history-selections-addendum-2026-12-02b.yaml"
            same_day = yaml.safe_load(same_day_path.read_text())
            same_day["selections"][0]["character"] = "三"
            same_day_path.write_text(yaml.safe_dump(same_day, allow_unicode=True, sort_keys=False))
            with self.assertRaisesRegex(ValueError, "duplicate or malformed history character selection"):
                load_history_selections(root)
            same_day["selections"][0]["character"] = "四"
            same_day_path.write_text(yaml.safe_dump(same_day, allow_unicode=True, sort_keys=False))

            addendum_path = learner / "history-selections-addendum-2026-12-01.yaml"
            original = addendum_path.read_text()
            valid = yaml.safe_load(original)
            with self.subTest(invalid="duplicate batch key"):
                addendum_path.write_text(original + "version: 1\n")
                with self.assertRaisesRegex(ValueError, "duplicate key"):
                    load_history_selections(root)
            with self.subTest(invalid="unknown batch field"):
                malformed = copy.deepcopy(valid)
                malformed["unexpected"] = True
                addendum_path.write_text(yaml.safe_dump(malformed, allow_unicode=True, sort_keys=False))
                with self.assertRaisesRegex(ValueError, "history addendum"):
                    load_history_selections(root)
            for invalid_version in (True, 1.0):
                with self.subTest(invalid=f"non-integer batch version {invalid_version!r}"):
                    malformed = copy.deepcopy(valid)
                    malformed["version"] = invalid_version
                    addendum_path.write_text(yaml.safe_dump(malformed, allow_unicode=True, sort_keys=False))
                    with self.assertRaisesRegex(ValueError, "history addendum"):
                        load_history_selections(root)
            with self.subTest(invalid="impossible batch review date"):
                malformed = copy.deepcopy(valid)
                malformed["reviewedAt"] = "2026-02-31"
                addendum_path.write_text(yaml.safe_dump(malformed, allow_unicode=True, sort_keys=False))
                with self.assertRaisesRegex(ValueError, "history addendum"):
                    load_history_selections(root)
            with self.subTest(valid="leap day batch review date"):
                leap_day = copy.deepcopy(valid)
                leap_day["reviewedAt"] = "2024-02-29"
                leap_day["selections"][0]["revisionReview"] = {
                    "reviewer": "Independent reviewer", "reviewedAt": "2024-02-29",
                }
                addendum_path.write_text(yaml.safe_dump(leap_day, allow_unicode=True, sort_keys=False))
                self.assertEqual([item["character"] for item in load_history_selections(root)], ["一", "二", "三", "四"])
            with self.subTest(invalid="unknown selection field"):
                malformed = copy.deepcopy(valid)
                malformed["selections"][0]["unexpected"] = True
                addendum_path.write_text(yaml.safe_dump(malformed, allow_unicode=True, sort_keys=False))
                with self.assertRaisesRegex(ValueError, "malformed reviewed history selection"):
                    load_history_selections(root)
            with self.subTest(invalid="unknown revision review field"):
                malformed = copy.deepcopy(valid)
                malformed["selections"][0]["revisionReview"] = {
                    "reviewer": "Independent reviewer", "reviewedAt": "2026-12-02", "unexpected": True,
                }
                addendum_path.write_text(yaml.safe_dump(malformed, allow_unicode=True, sort_keys=False))
                with self.assertRaisesRegex(ValueError, "malformed history selection revision review"):
                    load_history_selections(root)
            with self.subTest(invalid="impossible revision review date"):
                malformed = copy.deepcopy(valid)
                malformed["selections"][0]["revisionReview"] = {
                    "reviewer": "Independent reviewer", "reviewedAt": "2026-02-31",
                }
                addendum_path.write_text(yaml.safe_dump(malformed, allow_unicode=True, sort_keys=False))
                with self.assertRaisesRegex(ValueError, "malformed history selection revision review"):
                    load_history_selections(root)
            addendum_path.write_text(original)

    def test_upstream_source_snapshots_are_excluded_from_build_inputs(self) -> None:
        paths = input_files(ROOT)
        self.assertFalse(any("source-files" in path.parts for path in paths))

    def test_reviewed_stories_and_linked_labels_reach_the_learner_view(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "learner-view.sqlite"
            build(ROOT, database)
            with closing(sqlite3.connect(database)) as db:
                story_count = db.execute("SELECT count(*) FROM current_approved_claim WHERE kind='mnemonic'").fetchone()[0]
                label_count = db.execute("SELECT count(*) FROM current_approved_claim WHERE kind='visual-name'").fetchone()[0]
                self.assertEqual(db.execute("""
                    SELECT subject_literal FROM current_approved_claim
                    WHERE kind='mnemonic' AND locale='en' AND subject_type='character'
                      AND instr(text, subject_literal) > 0
                """).fetchall(), [], "Keep the written answer outside the English recall cue")
                representative_labels = {
                    row[0] for row in db.execute("""
                        SELECT id FROM current_approved_claim
                        WHERE id IN ('visual-u2ecf-ka-radical', 'visual-u2ed6-ka-radical', 'visual-u7fbd-ka-radical')
                          AND kind='visual-name' AND subject_type='component' AND locale='en'
                          AND target_language='ja'
                    """)
                }
                reading_example_count = db.execute("SELECT count(*) FROM current_approved_claim WHERE kind='reading-example'").fetchone()[0]
                linked_count = db.execute("""
                    SELECT count(*) FROM story_occurrence occurrence
                    JOIN current_approved_claim story ON story.id=occurrence.claim_id
                    JOIN current_approved_claim label ON label.id=occurrence.label_claim_id
                    WHERE story.kind='mnemonic' AND label.kind='visual-name'
                """).fetchone()[0]
                repeated_tree_cues = db.execute("""
                    SELECT binding.structure_id, binding.occurrence_id, component.visible_form, cue.text
                    FROM current_approved_claim AS story
                    JOIN story_occurrence AS binding ON binding.claim_id=story.id
                    JOIN occurrence AS component ON (component.structure_id, component.occurrence_id) =
                                                     (binding.structure_id, binding.occurrence_id)
                    JOIN current_approved_claim AS cue ON cue.id=binding.label_claim_id AND cue.locale=story.locale
                    WHERE story.subject_type='character' AND story.subject_id='林' AND story.kind='mnemonic'
                    ORDER BY binding.ordinal
                """).fetchall()
                contextual_month_cues = db.execute("""
                    SELECT story.subject_id, component.visible_form, cue.text
                    FROM current_approved_claim AS story
                    JOIN story_occurrence AS binding ON binding.claim_id=story.id
                    JOIN occurrence AS component ON (component.structure_id, component.occurrence_id) =
                                                     (binding.structure_id, binding.occurrence_id)
                    JOIN current_approved_claim AS cue ON cue.id=binding.label_claim_id AND cue.locale=story.locale
                    WHERE story.kind='mnemonic' AND story.subject_id IN ('明', '肝', '肩', '胆')
                      AND component.visible_form='月'
                    ORDER BY story.subject_id
                """).fetchall()
                pending_claim_id = db.execute("""
                    SELECT id FROM claim
                    WHERE kind='visual-name' AND (status='candidate' OR review_state!='approved') LIMIT 1
                """).fetchone()[0]
                pending_claim_public_count = db.execute(
                    "SELECT count(*) FROM current_approved_claim WHERE id=?", (pending_claim_id,)
                ).fetchone()[0]
                seed_manifest = yaml.safe_load((ROOT / "data/story-seed-manifest.yaml").read_text())
                seed_claim_ids = {row["id"] for row in seed_manifest["claims"]}
                approved_claim_ids = {row[0] for row in db.execute("SELECT id FROM current_approved_claim")}
                phonetic_roles = db.execute("""
                    SELECT character_literal, structure_id, occurrence_id, role_kind, claim_id
                    FROM approved_component_role
                    WHERE visible_form='青' AND role_kind='historical-phonetic'
                    ORDER BY character_literal
                """).fetchall()
                added_kanji_claim = db.execute("""
                    SELECT role.claim_id, claim.text
                    FROM approved_component_role AS role
                    JOIN current_approved_claim AS claim ON claim.id=role.claim_id
                    WHERE role.character_literal='語' AND role.occurrence_id='kvg:08a9e-g3'
                      AND role.role_kind='historical-phonetic'
                """).fetchall()
                refined_story_texts = db.execute("""
                    SELECT subject_id, text FROM current_approved_claim
                    WHERE id IN ('story-en-u4f11', 'story-en-u8a9e') ORDER BY subject_id
                """).fetchall()
                visible_members = db.execute("""
                    SELECT count(DISTINCT literal) FROM visible_component_occurrence WHERE visible_form='青'
                """).fetchone()[0]
                functional_characters = db.execute("""
                    SELECT count(DISTINCT character_literal)
                    FROM approved_component_role WHERE visible_form='青'
                """).fetchone()[0]
                role_query_plan = db.execute("""
                    EXPLAIN QUERY PLAN SELECT character_literal FROM approved_component_role
                    WHERE visible_form='青' AND role_kind='historical-phonetic'
                """).fetchall()
                expected_role_ids = {row[0] for row in db.execute("""
                    SELECT id FROM current_approved_claim
                    WHERE subject_type='occurrence'
                      AND kind IN ('semantic-function', 'historical-phonetic', 'modern-japanese-sound')
                """)}
                actual_role_ids = {row[0] for row in db.execute("SELECT claim_id FROM approved_component_role")}
                component_label_review = reviewed_label_disposition(
                    db, json.loads((ROOT / "data/coverage/component-label-review.json").read_text())
                )
            self.assertGreaterEqual(story_count, 150)
            self.assertGreaterEqual(label_count, 287)
            self.assertEqual(representative_labels, {
                'visual-u2ecf-ka-radical', 'visual-u2ed6-ka-radical', 'visual-u7fbd-ka-radical'
            })
            self.assertGreaterEqual(reading_example_count, 98)
            self.assertGreaterEqual(linked_count, 300)
            self.assertEqual(len(repeated_tree_cues), 2)
            self.assertEqual(len({(row[0], row[1]) for row in repeated_tree_cues}), 2)
            self.assertEqual([row[2] for row in repeated_tree_cues], ["木", "木"])
            self.assertEqual([row[3] for row in repeated_tree_cues], ["tree", "tree"])
            self.assertEqual(contextual_month_cues, [
                ("明", "月", "moon"), ("肝", "月", "flesh"),
                ("肩", "月", "flesh"), ("胆", "月", "flesh"),
            ])
            self.assertEqual(pending_claim_public_count, 0)
            self.assertTrue(seed_claim_ids <= approved_claim_ids)
            self.assertEqual(phonetic_roles, [(
                "清", "kv-6e05", "kvg:06e05-g2", "historical-phonetic", "historical-phonetic-u6e05-u9752"
            )])
            self.assertEqual(added_kanji_claim, [(
                "historical-phonetic-u8a9e-u543e", "In 語, 吾 was used for its sound."
            )])
            self.assertEqual(refined_story_texts, [
                ("休", "After the climb, a cyclist rests with her back against a tree."),
                ("語", 'I point to myself. My first word in a new language is "I."'),
            ])
            self.assertGreater(visible_members, functional_characters)
            self.assertEqual(functional_characters, 5)
            self.assertEqual(actual_role_ids, expected_role_ids)
            self.assertTrue(any("occurrence_visible_form_lookup" in row[3] for row in role_query_plan), role_query_plan)
            self.assertEqual(component_label_review["approvedLabels"], 64)
            self.assertEqual(component_label_review["withheld"][0]["form"], "CDP-8CB8")
            self.assertEqual(component_label_review["withheld"][0]["sourceGroups"], ["kvg:06b66-g1", "kvg:06b66-g6"])

    def test_approved_claim_review_must_bind_exact_revision(self) -> None:
        claims, _, refs = load_project(ROOT)
        claim = copy.deepcopy(next(row for row in claims
                                   if row["kind"] == "mnemonic" and row["status"] == "approved"))
        claim["review"]["claimRevision"] = "0" * 64
        with self.assertRaisesRegex(ValidationError, "approved review must bind the current claim revision"):
            validate_claim(claim, ROOT / "test-claim.yaml", refs)

    def test_source_import_candidates_cannot_be_publishable(self) -> None:
        claims, sources, refs = load_project(ROOT)
        del claims
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "data/imports"
            target.mkdir(parents=True)
            source = next((ROOT / "data/imports").rglob("*.jsonl"))
            row = json.loads(source.read_text().splitlines()[0])
            row["publishable"] = True
            (target / "candidate.jsonl").write_text(json.dumps(row) + "\n")
            with self.assertRaisesRegex(ValidationError, "imported candidates stay outside publication"):
                _imported_candidates(root, sources, refs)

    def test_assets_remain_pending_and_hash_pinned(self) -> None:
        _, sources, refs = load_project(ROOT)
        assets = yaml.safe_load((ROOT / "assets/assets.yaml").read_text())
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve(strict=True)
            shutil.copytree(ROOT / "assets", root / "assets")
            document = yaml.safe_load((root / "assets/assets.yaml").read_text())
            document["items"][0]["license"] = "CC-BY-SA"
            (root / "assets/assets.yaml").write_text(yaml.safe_dump(document, allow_unicode=True))
            with self.assertRaisesRegex(ValidationError, "unknown or excluded asset license"):
                _assets(root, sources, refs)
            codh = next(item for item in document["items"] if item["source"] == "codh-tensho-v2-te00039")
            document["items"][0]["license"] = assets["items"][0]["license"]
            codh["selector"] = codh["selector"].replace("TE00039", "TE00041")
            (root / "assets/assets.yaml").write_text(yaml.safe_dump(document, allow_unicode=True))
            with self.assertRaisesRegex(ValidationError, "only crops from TE00039"):
                _assets(root, sources, refs)
        self.assertGreaterEqual(len(assets["items"]), 25)

    def test_exact_target_selector_uses_requested_ordinary_sense(self) -> None:
        senses = [[(1, 1, "day"), (1, 2, "day of the week")]]
        self.assertEqual(exact_sense(senses, "day of the week"), (1, 2))

    def test_month_and_flesh_story_cues_follow_japanese_context(self) -> None:
        self.assertEqual(component_label("月", "月", "月", {}), "moon")
        self.assertEqual(component_label("月", "月", "肩", {"original": "肉"}), "flesh")

    def test_representative_radical_labels_have_exact_reviewed_provenance(self) -> None:
        claims, _, _ = load_project(ROOT)
        by_id = {claim["id"]: claim for claim in claims}
        examples = {
            "visual-u2ecf-ka-radical": ("village", "cmp-u2ecf"),
            "visual-u2ed6-ka-radical": ("hill", "cmp-u2ed6"),
            "visual-u7fbd-ka-radical": ("feather", "cmp-u7fbd"),
        }
        for claim_id, (text, subject_id) in examples.items():
            with self.subTest(claim=claim_id):
                claim = by_id[claim_id]
                self.assertEqual(claim["claimText"], text)
                self.assertEqual(claim["status"], "approved")
                self.assertEqual(claim["kind"], "visual-name")
                self.assertEqual(claim["subject"], {"type": "component", "id": subject_id})
                self.assertEqual(claim["review"]["claimRevision"], claim["revision"])
                self.assertNotEqual(claim["review"]["reviewer"], claim["author"]["name"])
                self.assertTrue(any(evidence["reference"] == "kanji-alive-radicals-csv"
                                    for evidence in claim["evidence"]))
                self.assertFalse(any(evidence["supportType"] in {
                    "semantic-function", "historical-phonetic", "modern-japanese-sound"
                } for evidence in claim["evidence"]))

    def test_repeated_and_split_component_occurrences_are_distinct(self) -> None:
        claims, _, _ = load_project(ROOT)
        stories = [claim for claim in claims if claim["kind"] == "mnemonic"]
        repeated = next(claim for claim in stories if claim["subject"]["literal"] == "林")
        refs = [binding["occurrence"] for binding in repeated["story"]["occurrences"]]
        self.assertEqual(len(refs), len(set(refs)))
        split = next(claim for claim in stories if any(binding["crosswalk"] for binding in claim["story"]["occurrences"]))
        self.assertTrue(any(binding["crosswalk"] for binding in split["story"]["occurrences"]))


if __name__ == "__main__":
    unittest.main()
