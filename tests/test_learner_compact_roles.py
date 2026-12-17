import json
import hashlib
import sqlite3
import tempfile
import unittest
import zlib
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import yaml

from kanjidb import database, learner, learner_explainer
from kanjidb.learner_explainer import (
    apply_compact_selections, connect_component_roles, donor_records,
)


ROOT = Path(__file__).resolve().parents[1]


class LearnerCompactRoleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        research_path = scratch / "research.sqlite"
        database.build(ROOT, research_path)
        cls.research = sqlite3.connect(research_path)
        cls.addClassCleanup(cls.research.close)
        with ZipFile(learner.source_path(scratch, "kanji-explanations.zip")) as archive:
            original = donor_records(archive)
        cls.all_records = original
        cls.all_selections = learner_explainer.load_compact_component_selections(ROOT)
        cls.records = {literal: original[literal] for literal in "働動亻男力肉月胴腸阜阪陵邑郡人老孝子社示明肝"}
        cls.selections = json.loads((ROOT / "data/learner/compact-component-selections.json").read_text())

    def setUp(self):
        self.records = deepcopy(self.__class__.records)
        self.addCleanup(self.research.rollback)

    def test_all_independently_reviewed_semantic_selections_decode_and_reverse_index(self):
        expected_labels = {
            "semantic-function-u672c-u6728": "tree",
            "semantic-function-u898b-u76ee": "eye",
            "semantic-function-u9023-u8eca": "vehicle",
            "semantic-function-u958b-u9580": "gate",
            "semantic-function-u660e-u6708": "moon",
            "semantic-function-u95a2-u9580": "gate",
            "semantic-function-u6226-u6208": "weapon",
            "semantic-function-u901a-u8fb6": "movement",
            "semantic-function-u671f-u6708": "month",
            "semantic-function-u601d-u5fc3": "mind",
            "semantic-function-u5bb6-u5b80": "roof",
            "semantic-function-u7d9a-u7cf8": "thread",
            "semantic-function-u9032-u8fb6": "movement",
            "semantic-function-u66f8-u807f": "writing brush",
            "semantic-function-u8ecd-u8eca": "chariot",
            "semantic-function-u9053-u8fb6": "movement",
            "semantic-function-u4fe1-u8a00": "words",
            "semantic-function-u5225-u5200": "blade",
            "semantic-function-u5f15-u5f13": "bow",
            "semantic-function-u4fc2-u4eba": "person",
            "semantic-function-u78ba-u77f3": "stone",
            "semantic-function-u904b-u8fb6": "movement",
            "semantic-function-u7d42-u7cf8": "thread",
            "semantic-function-u6d41-u6c34": "water",
            "semantic-function-u88c1-u8863": "clothing",
            "semantic-function-u9001-u8fb6": "movement",
            "semantic-function-u63f4-u624b": "hand",
            "semantic-function-u8aac-u8a00": "words",
            "semantic-function-u8ee2-u8eca": "vehicle",
            "semantic-function-u9632-u961c": "raised ground",
            "semantic-function-u7814-u77f3": "stone",
            "semantic-function-u65ad-u65a4": "axe",
            "semantic-function-u7b97-u7af9": "bamboo",
            "semantic-function-u5bae-u5b80": "roof",
            "semantic-function-u7dda-u7cf8": "thread",
            "semantic-function-u8ffd-u8fb6": "movement",
            "semantic-function-u8449-u8278": "plants",
            "semantic-function-u8aad-u8a00": "words",
            "semantic-function-u98f2-u6b20": "open mouth",
            "semantic-function-u92ad-u91d1": "metal",
            "semantic-function-u92ed-u91d1": "metal",
        }
        claim_dir = ROOT / "content/teaching"
        claims = [yaml.safe_load((claim_dir / f"{claim_id}.yaml").read_text()) for claim_id in expected_labels]
        selected_ids = {item["claim"] for item in self.all_selections}
        self.assertTrue(expected_labels.keys() <= selected_ids)
        records = deepcopy(self.__class__.all_records)
        apply_compact_selections(records, self.research, self.all_selections)
        connect_component_roles(records)
        structures = yaml.safe_load((ROOT / "data/structures.yaml").read_text())["items"]
        structure_by_id = {structure["id"]: structure for structure in structures}
        for claim in claims:
            character = claim["subject"].get("literal")
            if character is None:
                structure = structure_by_id[claim["subject"]["structure"]]
                character = structure["literal"]
            structure = structure_by_id[claim["subject"]["structure"]]
            occurrences = {item["id"]: item for item in structure["occurrences"]}
            occurrence = occurrences[claim["subject"]["occurrence"]]
            descendants = {occurrence["id"]}
            pending = [occurrence["id"]]
            while pending:
                parent = pending.pop()
                children = [item["id"] for item in structure["occurrences"]
                            if item["parent"] == parent and item["id"] not in descendants]
                descendants.update(children)
                pending.extend(children)
            source_strokes = [stroke for item in structure["occurrences"] if item["id"] in descendants
                              for stroke in item["strokeIDs"]]
            expected_label = expected_labels[claim["id"]]
            parts = [part for part in records[character]["components"] if part["id"] == occurrence["id"]]
            self.assertEqual(len(parts), 1, claim["id"])
            part = parts[0]
            canonical = occurrence["attributes"].get("original") or occurrence["attributes"].get("element")
            with self.subTest(claim=claim["id"]):
                self.assertEqual((part["shape"], part.get("canonical"), part["roles"], part["label"]),
                                 (occurrence["form"], canonical, ["Meaning"], expected_label))
                source_indices = sorted(int(stroke.rsplit("-s", 1)[1]) - 1 for stroke in source_strokes)
                self.assertEqual(sorted(part["strokes"]), source_indices)
                family = next(item for item in records[canonical]["usedAsComponent"] if item["role"] == "Meaning")
                self.assertIn(character, family["characters"])
                siblings = sorted({other_character for other_character, record in records.items()
                                   if other_character != character
                                   for other_part in record.get("components", [])
                                   if other_part["roles"] and "Meaning" in other_part["roles"]
                                   and (other_part.get("canonical") or other_part["shape"]) == canonical})
                self.assertEqual(part["relatedByRole"].get("Meaning", []), siblings)

    def test_selection_errors_identify_the_file_row_and_field(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            path = root / "data/learner/compact-component-selections.json"
            path.parent.mkdir(parents=True)
            valid = {"claim": "reviewed-claim", "revision": "a" * 64, "textRevision": "b" * 64}
            for field, invalid in (("claim", []), ("claim", "not an ID"), ("revision", "typo"), ("textRevision", 7)):
                with self.subTest(field=field, invalid=invalid):
                    path.write_text(json.dumps([{**valid, field: invalid}]), encoding="utf-8")
                    with self.assertRaises(ValueError) as error:
                        learner_explainer.load_compact_component_selections(root)
                    self.assertIn(f"{path}[0].{field}", str(error.exception))

    def test_compact_role_and_reverse_lists_use_approved_values(self):
        apply_compact_selections(self.records, self.research, self.selections)
        connect_component_roles(self.records)
        meaning, sound = self.records["働"]["components"]
        self.assertEqual((meaning["shape"], meaning["roles"], meaning["label"]), ("亻", ["Meaning"], "person"))
        self.assertEqual((sound["shape"], sound["roles"], sound["label"]), ("動", ["Sound"], "ドウ"))
        for part, role, claim_id in ((meaning, "Meaning", "component-u50cd-person"),
                                     (sound, "Sound", "sound-u50cd-u52d5-dou")):
            content = part["roleContent"][role]
            self.assertEqual(content["claimID"], claim_id)
            row = self.research.execute("""
                SELECT text FROM current_approved_claim
                WHERE id=? AND revision=? AND text_revision=? AND locale='en'
            """, (claim_id, content["claimRevision"], content["textRevision"])).fetchone()
            self.assertEqual(row, (content["explanation"],))
        self.assertEqual(sound["readingRelationship"]["usefulExamples"], [
            {"word": "労働", "reading": "ろうどう", "kanjiReading": "どう"},
        ])
        self.assertEqual(self.records["人"]["usedAsComponent"], [{"role": "Meaning", "characters": ["働"]}])
        self.assertEqual(self.records["亻"]["usedAsComponent"], [{"role": "Meaning", "characters": ["働"]}])
        self.assertEqual(self.records["動"]["usedAsComponent"], [{"role": "Sound", "characters": ["働"]}])

    def test_positional_person_alias_does_not_merge_other_visible_shapes(self):
        def part(shape, canonical, role="Meaning"):
            return {"shape": shape, "canonical": canonical, "roles": [role], "visibleRelated": []}

        records = {character: {"components": []} for character in "人亻月肉王玉金水"}
        records.update({
            "働": {"components": [part("亻", "人")]},
            "休": {"components": [part("亻", "人")]},
            "囚": {"components": [part("人", "人")]},
            "伴": {"components": [part("亻", "人", "Sound")]},
            "仮": {"components": [part("亻", "匕")]},
            "明": {"components": [part("月", "月")]},
            "腸": {"components": [part("月", "肉")]},
            "胴": {"components": [part("月", "肉")]},
            "肝": {"components": [part("月", "肉")]},
            "閏": {"components": [part("王", "王")]},
            "珍": {"components": [part("王", "玉")]},
            "鈴": {"components": [part("金", "金")]},
            "淦": {"components": [part("金", "水")]},
        })
        records["月"]["usedAsComponent"] = [{"role": "Meaning", "characters": ["腸", "胴", "肝", "明"]}]
        connect_component_roles(records)

        def uses(character):
            return records[character]["usedAsComponent"]

        self.assertEqual(uses("人"), [{"role": "Meaning", "characters": ["休", "働", "囚"]},
                                     {"role": "Sound", "characters": ["伴"]}])
        self.assertEqual(uses("亻"), [{"role": "Meaning", "characters": ["休", "働"]}])
        self.assertEqual(uses("月"), [{"role": "Meaning", "characters": ["明"]}])
        self.assertEqual(set(uses("肉")[0]["characters"]), {"腸", "胴", "肝"})
        self.assertEqual(uses("王"), [{"role": "Meaning", "characters": ["閏"]}])
        self.assertEqual(uses("玉"), [{"role": "Meaning", "characters": ["珍"]}])
        self.assertEqual(uses("金"), [{"role": "Meaning", "characters": ["鈴"]}])
        self.assertEqual(uses("水"), [{"role": "Meaning", "characters": ["淦"]}])
        self.assertEqual(records["働"]["components"][0]["relatedByRole"], {"Meaning": ["休", "囚"]})
        self.assertEqual(set(records["腸"]["components"][0]["relatedByRole"]["Meaning"]), {"肝", "胴"})
        self.assertEqual(records["珍"]["components"][0]["relatedByRole"], {"Meaning": []})

        for form, visible in [("月", {"明", "腸", "胴", "肝"}), ("王", {"閏", "珍"}),
                              ("金", {"鈴", "淦"})]:
            with self.subTest(form=form):
                drawings = deepcopy(records)
                learner_explainer.connect_new_shapes(drawings, set(drawings))
                matches = {character for character, record in drawings.items()
                           if any(p["shape"] == form for p in record["components"])}
                self.assertEqual(matches, visible)
                for character in visible:
                    neighbors = drawings[character]["components"][0]["visibleRelated"]
                    self.assertEqual(set(neighbors), visible - {character})

    def test_semantic_roles_index_the_reviewed_component_separately_from_its_visible_form(self):
        # Leave the moon in 明 unselected in this fixture to test its original, purely visual role.
        selected_claims = {
            "component-u50cd-person", "semantic-function-u80f4-u8089", "semantic-function-u8178-u8089",
            "semantic-function-u962a-u961c", "semantic-function-u9675-u961c", "semantic-function-u90e1-u9091",
        }
        selections = [item for item in self.selections if item["claim"] in selected_claims]
        apply_compact_selections(self.records, self.research, selections)
        connect_component_roles(self.records)
        expected = {
            "胴": ("月", "肉", "Meaning", "flesh"),
            "腸": ("月", "肉", "Meaning", "flesh"),
            "阪": ("⻖", "阜", "Meaning", "hill"),
            "陵": ("⻖", "阜", "Meaning", "hill"),
            "郡": ("⻏", "邑", "Meaning", "settlement"),
            "働": ("亻", "人", "Meaning", "person"),
        }
        for character, (shape, canonical, role, label) in expected.items():
            with self.subTest(character=character):
                part = next(item for item in self.records[character]["components"] if item["shape"] == shape)
                self.assertEqual((part.get("canonical"), part["roles"], part["label"]),
                                 (canonical, [role], label))
                family = next(item for item in self.records[canonical]["usedAsComponent"]
                              if item["role"] == role)
                self.assertIn(character, family["characters"])

        moon = next(item for item in self.records["明"]["components"] if item["shape"] == "月")
        self.assertIsNone(moon.get("canonical"))
        self.assertNotIn("Meaning", moon["roles"])
        flesh_family = next(item for item in self.records["肉"]["usedAsComponent"] if item["role"] == "Meaning")
        self.assertNotIn("明", flesh_family["characters"])

    def test_reviewed_male_occurrence_replaces_exact_legacy_meaning_and_updates_reverse_preview(self):
        selection = next(item for item in self.selections if item["claim"] == "semantic-function-u7537-u529b")
        apply_compact_selections(self.records, self.research, [selection])
        component = next(part for part in self.records["男"]["components"] if part["shape"] == "力")
        self.assertEqual((component["roles"], component["label"]), (["Meaning"], "tilling tool"))

        connect_component_roles(self.records)
        learner_explainer.select_family_previews(self.records, {"男"})
        family = next(use for use in self.records["力"]["usedAsComponent"] if use["role"] == "Meaning")
        self.assertEqual((family["previewCharacter"], family["previewClue"]), ("男", "tilling tool"))

        with self.assertRaisesRegex(ValueError, "select only a claim"):
            apply_compact_selections(self.records, self.research, [{**selection, "displayValue": "strength"}])

    def test_stale_first_pass_neutralizes_donor_then_current_selection_applies(self):
        selection = next(item for item in self.selections if item["claim"] == "semantic-function-u7537-u529b")
        part = next(item for item in self.records["男"]["components"] if item["id"] == "kvg:07537-g2")
        self.assertEqual((part["roles"], part["label"]), (["Meaning"], "strength"))
        apply_compact_selections(self.records, self.research, [{**selection, "revision": "0" * 64}])
        self.assertEqual((part["roles"], part["label"]), (["Part"], None))
        apply_compact_selections(self.records, self.research, [selection])
        self.assertEqual((part["roles"], part["label"]), (["Meaning"], "tilling tool"))

    def test_component_hold_requires_the_exact_source_and_occurrence(self):
        _, addendum = learner_explainer.load_donor_review_decisions(ROOT)
        hold = addendum["componentHolds"][0]
        for change in ({"sourceSHA256": "0" * 64}, {"occurrence": "kvg:07537-g1"},
                       {"visibleForm": "田"}, {"label": "labor"}):
            with self.subTest(change=change):
                records = deepcopy(self.records)
                part = next(item for item in records["男"]["components"] if item["id"] == "kvg:07537-g2")
                apply_compact_selections(records, self.research, [], component_holds=[{**hold, **change}])
                self.assertEqual((part["roles"], part["label"]), (["Meaning"], "strength"))

    def test_withdrawn_or_unselected_male_role_never_restores_donor_strength(self):
        selection = next(item for item in self.selections if item["claim"] == "semantic-function-u7537-u529b")
        cases = (([{**selection, "revision": "0" * 64}], "stale"), ([selection], "withdrawn"), ([], "deleted"))
        for candidate, condition in cases:
            with self.subTest(condition=condition):
                records = deepcopy(self.records)
                records["男"]["memoryAid"] = "fiction remains independent"
                if condition == "withdrawn":
                    self.research.execute("UPDATE claim SET status='candidate' WHERE id=?", (selection["claim"],))
                apply_compact_selections(records, self.research, candidate)
                self.research.execute("UPDATE claim SET status='approved' WHERE id=?", (selection["claim"],))
                connect_component_roles(records)
                part = next(item for item in records["男"]["components"] if item["id"] == "kvg:07537-g2")
                self.assertEqual(part["roles"], ["Part"])
                self.assertIsNone(part["label"])
                self.assertEqual(records["男"]["memoryAid"], "fiction remains independent")
                family = next(use for use in records["力"]["usedAsComponent"] if use["role"] == "Meaning")
                self.assertNotIn("男", family["characters"])

    def test_normal_explainer_export_keeps_male_neutral_when_selection_is_stale_or_deleted(self):
        donor_path = learner.source_path(ROOT, "kanji-explanations.zip")
        fixture_svg = b"<svg xmlns='http://www.w3.org/2000/svg'/>"
        fixture_hash = hashlib.sha256(fixture_svg).hexdigest()
        with ZipFile(donor_path) as archive:
            original = donor_records(archive)
        subset = {character: deepcopy(original[character]) for character in ("男", "力", "動")}
        for record in subset.values():
            record["sourceSHA256"] = fixture_hash
        male_claim = "historical-origin-u7537"
        role_claim = "semantic-function-u7537-u529b"
        donor_claim = "donor-2309499731cf457fe54014f0"
        old_url = "https://en.wiktionary.org/w/index.php?title=%E7%94%B7&oldid=92739176#Glyph_origin"

        for condition in ("stale", "deleted"):
            with self.subTest(condition=condition), tempfile.TemporaryDirectory() as scratch:
                project = Path(scratch)
                for relative in ("data/coverage/donor-claim-review.yaml",
                                 "data/coverage/donor-claim-review-addendum-2026-12-01.yaml",
                                 "data/learner/compact-component-selections.json"):
                    target = project / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text((ROOT / relative).read_text())

                addendum_path = project / "data/coverage/donor-claim-review-addendum-2026-12-01.yaml"
                addendum_path.write_text(addendum_path.read_text().replace(
                    "d817d29345fa070ce0d17e0533f8bb0b472a87c7053c46898f99e2875a220d50",
                    fixture_hash,
                ))

                selections_path = project / "data/learner/compact-component-selections.json"
                selections = json.loads(selections_path.read_text())
                if condition == "stale":
                    for selection in selections:
                        if selection["claim"] == role_claim:
                            selection["revision"] = "0" * 64
                else:
                    selections = [selection for selection in selections if selection["claim"] != role_claim]
                selections_path.write_text(json.dumps(selections, ensure_ascii=False, indent=2) + "\n")

                history = [selection for selection in learner_explainer.load_history_selections(ROOT)
                           if selection["character"] in subset and selection["character"] != "男"]

                with closing(sqlite3.connect(":memory:")) as research, closing(sqlite3.connect(":memory:")) as output:
                    self.research.backup(research)
                    research.execute("UPDATE claim SET status='candidate' WHERE id IN (?, ?)",
                                     (male_claim, role_claim))
                    research.execute("UPDATE claim SET status='candidate' WHERE id=?", (donor_claim,))
                    output.executescript(learner_explainer.SCHEMA)
                    with (patch.object(learner_explainer, "donor_records", return_value=deepcopy(subset)),
                          patch.object(learner_explainer, "verified_drawings",
                                       return_value=iter((character, fixture_svg) for character in subset)),
                          patch.object(learner_explainer, "load_history_selections", return_value=history)):
                        learner_explainer.import_explainer(
                            output, research, project, donor_path, Path("fixture-kanjivg.tar.gz"),
                            set(subset), ranked_characters={"男"},
                        )

                    def record_for(character):
                        block_id, offset, length = output.execute(
                            "SELECT block_id,byte_offset,byte_length FROM explainer_glyph WHERE scalar=?",
                            (ord(character),),
                        ).fetchone()
                        payload, = output.execute("SELECT payload FROM explainer_block WHERE id=?", (block_id,)).fetchone()
                        decoded = zlib.decompress(payload, -15)
                        return json.loads(decoded[offset:offset + length])

                    male = record_for("男")
                    force = record_for("力")
                    tool = next(part for part in male["components"] if part["id"] == "kvg:07537-g2")
                    self.assertEqual((tool["roles"], tool["label"]), (["Part"], None))
                    self.assertTrue(male["memoryAid"])
                    self.assertIsNone(male.get("reviewedHistory"))
                    self.assertFalse(any(item.get("sourceURL") == old_url
                                         for item in male.get("wholeCharacterLessons", [])))
                    self.assertNotIn(old_url, male["sourceURLs"])
                    meaning_use = next(item for item in force["usedAsComponent"] if item["role"] == "Meaning")
                    self.assertIn("動", meaning_use["characters"])
                    self.assertNotIn("男", meaning_use["characters"])
                    self.assertNotEqual(meaning_use.get("previewCharacter"), "男")

    def test_selection_cannot_supply_unreviewed_display_values(self):
        selection = next(item for item in self.selections if item["claim"] == "sound-u50cd-u52d5-dou")
        for key, value in (("label", "unreviewed"), ("reading", "トウ"), ("example", {"word": "働く"})):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "select only a claim"):
                apply_compact_selections(self.records, self.research, [{**selection, key: value}])

    def test_canonical_component_must_match_the_pinned_occurrence_attributes(self):
        selection = next(item for item in self.selections if item["claim"] == "semantic-function-u7537-u529b")
        part = next(item for item in self.records["男"]["components"] if item["id"] == "kvg:07537-g2")
        part["canonical"] = "男"
        with self.assertRaisesRegex(ValueError, "conflicts with exact drawing attributes"):
            apply_compact_selections(self.records, self.research, [selection])

    def test_stale_and_withdrawn_clues_are_omitted(self):
        meaning, sound = self.records["働"]["components"]
        self.research.execute("UPDATE claim SET status='withheld' WHERE id='component-u50cd-person'")
        for stale_key in ("revision", "textRevision"):
            with self.subTest(stale_key=stale_key):
                selections = [selection for selection in self.selections
                              if selection["claim"] in {"component-u50cd-person", "sound-u50cd-u52d5-dou"}]
                selections = [
                    ({**selection, stale_key: "0" * 64} if selection["claim"] == "sound-u50cd-u52d5-dou"
                     else selection)
                    for selection in selections
                ]
                apply_compact_selections(self.records, self.research, selections)
                self.assertEqual((meaning["roles"], sound["roles"]), (["Part"], ["Part"]))

    def test_exact_example_segment_must_match_the_reviewed_on_reading(self):
        self.research.execute("""
            UPDATE claim_evidence SET selector=replace(selector, 'rt=どう', 'rt=はたら')
            WHERE claim_id='sound-u50cd-u52d5-dou' AND support_type='exact-single-character-ruby'
        """)
        with self.assertRaisesRegex(ValueError, "reviewed on reading does not match the exact example ruby"):
            apply_compact_selections(self.records, self.research, self.selections)

    def test_final_roles_remove_stale_links_keep_rank_and_deduplicate_repeated_occurrences(self):
        def wood(roles, related, *, shape="木", canonical=None):
            return {
                "shape": shape, "canonical": canonical, "roles": roles, "related": related,
                "relatedByRole": {"Meaning": related},
            }

        records = {
            "木": {"components": [], "usedAsComponent": [
                {"role": "Meaning", "characters": ["森", "休", "林", "林"]},
                {"role": "Picture", "characters": ["休"]},
            ]},
            "林": {"components": [wood(["Meaning"], ["休", "林", "材"]), wood(["Meaning"], ["森"])]},
            "森": {"components": [wood(["Meaning"], ["林"])], "usedAsComponent": []},
            "材": {"components": [wood(["Meaning"], [], shape="朩", canonical="木")]},
            "休": {"components": [wood(["Part"], ["森"])]},
        }
        connect_component_roles(records)
        self.assertEqual(records["木"]["usedAsComponent"], [{"role": "Meaning", "characters": ["森", "林", "材"]}])
        self.assertEqual(records["林"]["components"][0]["relatedByRole"], {"Meaning": ["材", "森"]})
        self.assertEqual(records["林"]["components"][0]["related"], ["材", "森"])
        self.assertEqual(records["休"]["components"][0]["relatedByRole"], {})
        self.assertEqual(records["休"]["components"][0]["related"], [])
