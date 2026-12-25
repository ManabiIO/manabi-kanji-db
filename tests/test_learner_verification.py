from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zlib

from kanjidb import learner, learner_explainer, learner_kanjidic
from scripts.audit_mnemonic_cues import audit as audit_mnemonic_cues


class LearnerVerificationTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executescript(learner_kanjidic.SCHEMA + learner_explainer.SCHEMA)
        self.conn.execute("INSERT INTO asset VALUES ('manifest.json',?)", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION, "dictionaryCharacters": 1, "glyphs": 1}),
        ))
        literal = "林"
        scalar = ord(literal)
        raw = json.dumps({"literal": literal}).encode()
        self.conn.execute("INSERT INTO kanjidic_glyph VALUES (?,?,?)", (
            scalar, len(raw), zlib.compress(raw, wbits=-15),
        ))
        part = {"id": "left", "shape": "木", "roles": ["Meaning"], "strokes": [0]}
        self.record = {"character": literal, "strokes": [{"id": "s1", "path": "M0 0L1 1"}], "components": [part]}
        learner_explainer.write_block(self.conn, 0, [(scalar, self.record)])
        self.conn.execute("INSERT INTO component_membership VALUES (?,?,?,?,?)", (
            scalar, "left", "木", "木", "Meaning",
        ))

    def test_legacy_optional_projections_are_allowed_and_current_flags_require_each(self):
        with closing(sqlite3.connect(":memory:")) as legacy:
            legacy.executescript("""
                CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB);
                INSERT INTO asset VALUES ('manifest.json','{}');
            """)
            root = Path(__file__).resolve().parents[1]
            self.assertEqual(learner.verify_optional_projections(legacy, root), {})
            for option, message in (
                ("require_visual_names", "visual-name projection"),
                ("require_official_joyo_examples", "Jōyō main-table schema"),
                ("require_historical_references", "historical reference schema"),
            ):
                with self.subTest(option=option), self.assertRaisesRegex(ValueError, message):
                    learner.verify_optional_projections(legacy, root, **{option: True})

            legacy.execute("UPDATE asset SET data='{\"joyoMainTableCharacters\": 2136}'")
            with self.assertRaisesRegex(ValueError, "Jōyō main-table schema"):
                learner.verify_optional_projections(legacy, root)

    def test_checks_complete_lookup_payloads(self):
        self.assertEqual(learner.verify_lookup_payloads(self.conn), {
            "dictionaryCharacters": 1, "glyphs": 1, "componentMemberships": 1,
        })

    def test_cross_block_preview_requires_the_exact_peer_role_label_and_counts(self):
        self.conn.executescript("""
            CREATE TABLE learner_priority_character(scalar INTEGER PRIMARY KEY);
            UPDATE asset SET data=json_set(data,'$.glyphs',2,'$.meaningFamilyPreviews',1,'$.soundFamilyPreviews',0);
        """)
        self.replace_dictionary_record(ord("林"), {"literal": "林", "misc": {"frequency": 1}})
        self.record["components"][0]["label"] = "tree"
        self.replace_explainer_record(self.record)
        family = {"role": "Meaning", "characters": ["林"], "previewCharacter": "林", "previewClue": "tree"}
        root = {"character": "木", "components": [], "usedAsComponent": [family]}
        learner_explainer.write_block(self.conn, 1, [(ord("木"), root)])
        self.assertEqual(learner.verify_lookup_payloads(self.conn)["meaningFamilyPreviews"], 1)
        for wrong in ([], [family, family], [family | {"characters": ["林", "林"]}],
                      [family | {"role": "Sound"}], [family | {"previewCharacter": "森"}],
                      [family | {"previewClue": "wood"}], [{"role": "Meaning", "characters": ["林"]}]):
            with self.subTest(wrong=wrong):
                self.conn.execute("SAVEPOINT mutation")
                self.conn.execute("DELETE FROM explainer_glyph WHERE block_id=1")
                self.conn.execute("DELETE FROM explainer_block WHERE id=1")
                learner_explainer.write_block(self.conn, 1, [(ord("木"), root | {"usedAsComponent": wrong})])
                with self.assertRaisesRegex(ValueError, "family"):
                    learner.verify_lookup_payloads(self.conn)
                self.conn.execute("ROLLBACK TO mutation")
                self.conn.execute("RELEASE mutation")
        self.conn.execute("UPDATE asset SET data=json_set(data,'$.meaningFamilyPreviews',0)")
        with self.assertRaisesRegex(ValueError, "family preview counts"):
            learner.verify_lookup_payloads(self.conn)

    def test_sound_preview_requires_a_matching_dictionary_on_reading(self):
        self.conn.execute("UPDATE component_membership SET scalar=?, form='中', canonical='中', role='Sound'",
                          (ord("忠"),))
        families = {"中": [{"role": "Sound", "characters": ["忠"], "previewCharacter": "忠",
                            "previewClue": "チュウ"}]}
        options = {("中", "Sound", "忠"): [(3470, "チュウ")]}
        manifest = {"soundFamilyPreviews": 1, "meaningFamilyPreviews": 0}
        for kind, character in (("ja_kun", "忠"), ("ja_on", "中")):
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "on-reading"):
                learner.verify_family_previews(self.conn, manifest, families, options,
                                               {("チュウ", kind, ord(character))})
        self.assertEqual(learner.verify_family_previews(self.conn, manifest, families, options,
                                                        {("チュウ", "ja_on", ord("忠"))}), manifest)

    def install_story(self):
        self.conn.executescript("""
            CREATE TABLE approved_claim(id, kind, subject_type, subject_literal, locale, text_revision, text,
                status DEFAULT 'approved', review_state DEFAULT 'approved', revision DEFAULT 'r',
                review_claim_revision DEFAULT 'r', target_language DEFAULT 'ja');
            CREATE TABLE story(claim_id, fictional, text_revision, target_reference_id, target_selector);
            CREATE TABLE story_occurrence(claim_id, ordinal, group_id, visible_form, label_claim_id);
            CREATE TABLE claim_evidence(claim_id, claim_field, support_type, reference_id, selector);
            INSERT INTO approved_claim (id,kind,subject_type,subject_literal,locale,text_revision,text) VALUES
                ('scene', 'mnemonic', 'character', '林', 'en', 'v1', 'Two trees grow into a grove.'),
                ('tree', 'visual-name', 'component', NULL, 'en', 'v2', 'tree');
            INSERT INTO story VALUES ('scene', 1, 'v1', 'dictionary', 'grove');
            INSERT INTO story_occurrence VALUES ('scene', 0, 'left', '木', 'tree'),
                                                ('scene', 1, 'right', '木', 'tree');
            INSERT INTO claim_evidence VALUES
                ('scene', 'story.targetReference', 'exact-source-meaning-selector', 'dictionary', 'grove'),
                ('scene', 'story.occurrences[0]', 'exact-component-occurrence', 'drawing', 'left; strokes=s1'),
                ('scene', 'story.occurrences[1]', 'exact-component-occurrence', 'drawing', 'right; strokes=s2');
            UPDATE asset SET data=json_set(data,'$.memoryAids',1,'$.unmappedMemoryAids',0)
                WHERE name='manifest.json';
        """)
        self.record.update(memoryAid="Two trees grow into a grove.",
                           strokes=[{"id": "s1"}, {"id": "s2"}],
                           groups=[{"id": "left", "attributes": {"element": "木"}, "strokes": [0]},
                                   {"id": "right", "attributes": {"element": "木"}, "strokes": [1]}])
        self.replace_explainer_record(self.record)

    def test_story_cue_audit_requires_displayed_text_and_matching_groups(self):
        self.install_story()
        report = audit_mnemonic_cues(self.conn, form="木")
        self.assertEqual((report["storyCount"], report["boundStrokes"], report["totalStrokes"]), (1, 2, 2))
        self.assertEqual([x["group"] for x in report["characters"][0]["cues"]], ["left", "right"])
        self.replace_explainer_record(self.record | {"memoryAid": "Stale text"})
        with self.assertRaisesRegex(ValueError, "inconsistent memory aid"):
            audit_mnemonic_cues(self.conn)
        self.record["groups"][1]["strokes"] = [0]
        self.replace_explainer_record(self.record)
        with self.assertRaisesRegex(ValueError, "inconsistent memory aid"):
            audit_mnemonic_cues(self.conn, form="土")

    def test_memory_aid_must_match_reviewed_text_and_each_occurrence(self):
        self.install_story()
        self.assertEqual(learner.verify_lookup_payloads(self.conn)["memoryAids"], 1)
        for text in ("A different story", None):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "memory aid.*林"):
                self.replace_explainer_record(self.record | {"memoryAid": text})
                learner.verify_lookup_payloads(self.conn)
        for indexes in ([0], [-1], [True], [2], [1, 1]):
            self.record["groups"][1]["strokes"] = indexes
            self.replace_explainer_record(self.record)
            with self.subTest(indexes=indexes), self.assertRaisesRegex(ValueError, "memory aid.*林"):
                learner.verify_lookup_payloads(self.conn)

    def test_priority_requires_the_reviewed_story_on_its_own_drawing(self):
        self.conn.executescript("""
            CREATE TABLE learner_priority_character(scalar INTEGER PRIMARY KEY);
            INSERT INTO learner_priority_character VALUES (unicode('林'));
        """)
        with self.assertRaisesRegex(ValueError, "mapped memory aid: 林"):
            learner.verify_lookup_payloads(self.conn, require_priority_stories=True)
        self.install_story()
        self.assertEqual(learner.verify_lookup_payloads(self.conn, require_priority_stories=True)["memoryAids"], 1)
        self.record["groups"].pop()
        self.record.pop("memoryAid")
        self.replace_explainer_record(self.record)
        self.conn.execute("UPDATE asset SET data=json_set(data,'$.memoryAids',0,'$.unmappedMemoryAids',1)")
        with self.assertRaisesRegex(ValueError, "mapped memory aid: 林"):
            learner.verify_lookup_payloads(self.conn, require_priority_stories=True)

    def test_unmapped_story_is_counted_but_never_displayed(self):
        self.install_story()
        self.record["groups"].pop()
        self.record.pop("memoryAid")
        self.replace_explainer_record(self.record)
        with self.assertRaisesRegex(ValueError, "memory aid counts"):
            learner.verify_lookup_payloads(self.conn)
        self.conn.execute("UPDATE asset SET data=json_set(data,'$.memoryAids',0,'$.unmappedMemoryAids',1)")
        self.assertEqual(learner.verify_lookup_payloads(self.conn)["unmappedMemoryAids"], 1)

    def test_story_view_requires_manifest_counts_even_when_no_story_is_displayed(self):
        self.install_story()
        self.record["groups"].pop()
        self.record.pop("memoryAid")
        self.replace_explainer_record(self.record)
        self.conn.executescript("""
            ALTER TABLE story RENAME TO story_storage;
            CREATE VIEW story AS SELECT * FROM story_storage;
            UPDATE asset SET data=json_set(data,'$.memoryAids',0,'$.unmappedMemoryAids',1)
                WHERE name='manifest.json';
        """)
        self.assertEqual(learner.verify_lookup_payloads(self.conn)["unmappedMemoryAids"], 1)

        self.conn.execute("""
            UPDATE asset SET data=json_remove(data,'$.memoryAids','$.unmappedMemoryAids')
            WHERE name='manifest.json'
        """)
        with self.assertRaisesRegex(ValueError, "learner memory aid counts differ from the manifest"):
            learner.verify_lookup_payloads(self.conn)

    def test_memory_aid_requires_reviewed_cues_and_fictional_target(self):
        self.install_story()
        for mutation in ("UPDATE story SET fictional=0", "UPDATE story SET text_revision='old'",
                         "UPDATE story SET target_selector='different'",
                         "UPDATE approved_claim SET status='withheld' WHERE id='scene'",
                         "UPDATE approved_claim SET review_claim_revision='old' WHERE id='tree'",
                         "DELETE FROM approved_claim WHERE id='tree'",
                         "DELETE FROM story_occurrence WHERE ordinal=0",
                         "DELETE FROM story_occurrence WHERE ordinal=1",
                         "DELETE FROM claim_evidence WHERE selector='right; strokes=s2'"):
            with self.subTest(mutation=mutation):
                self.conn.execute("SAVEPOINT mutation")
                self.conn.execute(mutation)
                with self.assertRaisesRegex(ValueError, "mnemonic.*林"):
                    learner.verify_lookup_payloads(self.conn)
                self.conn.execute("ROLLBACK TO mutation")
                self.conn.execute("RELEASE mutation")

    def test_unapproved_donor_story_cannot_appear_on_a_card(self):
        self.replace_explainer_record(self.record | {"memoryAid": "Old unreviewed text"})
        with self.assertRaisesRegex(ValueError, "memory aid.*林"):
            learner.verify_lookup_payloads(self.conn)

    def test_dictionary_reading_index_matches_grouped_and_supplemental_readings(self):
        literal = "林"
        scalar = ord(literal)
        record = {
            "literal": literal,
            "readingMeaning": {
                "groups": [{"readings": [
                    {"type": "ja_on", "value": "リン"},
                    {"type": "ja_kun", "value": "はやし"},
                    {"type": "pinyin", "value": "lín"},
                ]}],
                "nanori": ["しげ"],
            },
            "additionalOnyomi": ["リン", "シン"],
            "additionalKunyomi": ["はやし", "りん"],
        }
        self.replace_dictionary_record(scalar, record)

        supplemental = "𠮟"
        supplemental_scalar = ord(supplemental)
        supplemental_record = {
            "literal": supplemental,
            "readingMeaning": {"groups": [{"readings": [{"type": "ja_on", "value": "シツ"}]}],
                               "nanori": ["しかる"]},
            "additionalKunyomi": ["しか.る"],
        }
        self.replace_dictionary_record(supplemental_scalar, supplemental_record)
        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION, "dictionaryCharacters": 2, "glyphs": 1}),
        ))

        expected = {
            ("リン", "ja_on", scalar), ("はやし", "ja_kun", scalar), ("しげ", "nanori", scalar),
            ("シン", "ja_on", scalar), ("りん", "ja_kun", scalar),
            ("シツ", "ja_on", supplemental_scalar), ("しかる", "nanori", supplemental_scalar),
            ("しか.る", "ja_kun", supplemental_scalar),
        }

        def replace_readings(rows):
            self.conn.execute("DELETE FROM kanjidic_reading")
            self.conn.executemany("INSERT INTO kanjidic_reading VALUES (?,?,?)", sorted(rows))

        replace_readings(expected)
        self.assertEqual(learner.verify_lookup_payloads(self.conn), {
            "dictionaryCharacters": 2, "glyphs": 1, "componentMemberships": 1,
        })

        with self.subTest(index="missing"):
            replace_readings(expected - {("しげ", "nanori", scalar)})
            with self.assertRaisesRegex(ValueError, "missing=.*'しげ', 'nanori', U\\+6797"):
                learner.verify_lookup_payloads(self.conn)

        with self.subTest(index="wrong kind"):
            wrong_kind = expected - {("シツ", "ja_on", supplemental_scalar)}
            wrong_kind.add(("シツ", "ja_kun", supplemental_scalar))
            replace_readings(wrong_kind)
            with self.assertRaisesRegex(ValueError, "missing=.*'シツ', 'ja_on', U\\+20B9F"):
                learner.verify_lookup_payloads(self.conn)

        with self.subTest(index="extra"):
            replace_readings(expected | {("ウ", "ja_on", scalar)})
            with self.assertRaisesRegex(ValueError, "extra=.*'ウ', 'ja_on', U\\+6797"):
                learner.verify_lookup_payloads(self.conn)

    def test_producer_selected_history_claim_ids_are_required(self):
        root = Path(__file__).resolve().parents[1]
        historical_receipt = learner.required_history_claim_ids(root)
        self.assertEqual(set(historical_receipt), {"采", "朋", "宿", "会", "年", "政", "社"})
        expected = learner.required_current_history_claim_ids(root)
        current_selections = learner_explainer.load_history_selections(root)
        self.assertEqual(set(expected), {selection["character"] for selection in current_selections})
        self.assertEqual(expected, {selection["character"]: selection["claim"] for selection in current_selections})

        self.conn.execute("DELETE FROM explainer_glyph")
        self.conn.execute("DELETE FROM explainer_block")
        self.conn.execute("DELETE FROM component_membership")
        self.conn.execute("DELETE FROM kanjidic_glyph")
        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION,
                        "dictionaryCharacters": len(expected), "glyphs": len(expected)}),
        ))
        records = {
            character: {
                "character": character,
                "reviewedHistory": {"claimID": claim_id, "text": "Reviewed lesson"},
                "strokes": [],
                "components": [],
            }
            for character, claim_id in expected.items()
        }
        for character in expected:
            raw = json.dumps({"literal": character}).encode()
            self.conn.execute("INSERT INTO kanjidic_glyph VALUES (?,?,?)", (
                ord(character), len(raw), zlib.compress(raw, wbits=-15),
            ))

        def write_records(cards):
            self.conn.execute("DELETE FROM explainer_glyph")
            self.conn.execute("DELETE FROM explainer_block")
            learner_explainer.write_block(
                self.conn, 0, [(ord(character), record) for character, record in cards.items()]
            )

        write_records(records)
        expected_counts = {
            "dictionaryCharacters": len(expected), "glyphs": len(expected), "componentMemberships": 0,
        }
        self.assertEqual(learner.verify_lookup_payloads(
            self.conn, required_history_claim_ids=expected,
        ), expected_counts)

        missing_character = "社"
        missing_records = {key: dict(value) for key, value in records.items() if key != missing_character}
        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION,
                        "dictionaryCharacters": len(expected), "glyphs": len(missing_records)}),
        ))
        write_records(missing_records)
        with self.assertRaisesRegex(ValueError, "lacks selected reviewed history cards: 社"):
            learner.verify_lookup_payloads(self.conn, required_history_claim_ids=expected)
        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps({"formatVersion": learner.SCHEMA_VERSION,
                        "dictionaryCharacters": len(expected), "glyphs": len(expected)}),
        ))
        write_records(records)

        for character, claim_id in expected.items():
            for invalid_history in (
                {"claimID": "wrong-claim-id"},
                None,
            ):
                with self.subTest(character=character, invalid_history=invalid_history):
                    invalid_records = {key: dict(value) for key, value in records.items()}
                    invalid_records[character] = dict(records[character])
                    if invalid_history is None:
                        invalid_records[character].pop("reviewedHistory")
                    else:
                        invalid_records[character]["reviewedHistory"] = invalid_history
                    write_records(invalid_records)
                    with self.assertRaisesRegex(ValueError, f"reviewed history claim identity mismatch for {character}"):
                        learner.verify_lookup_payloads(
                            self.conn, required_history_claim_ids=expected,
                        )
            records[character]["reviewedHistory"]["claimID"] = claim_id
        write_records(records)

    def test_selected_history_must_display_the_exact_approved_text_and_citation(self):
        self.conn.executescript("""
            CREATE TABLE approved_claim(id, subject_literal, revision, text_revision, subject_type,
                                        kind, locale, target_language, status, review_state, review_claim_revision, text);
            CREATE TABLE claim_evidence(claim_id, claim_field, reference_id, selector);
            CREATE TABLE reference(id, source_id, url);
            CREATE TABLE source(id, project);
            INSERT INTO approved_claim VALUES ('lesson', '林', 'rev', 'text-rev', 'character',
                    'historical-origin', 'en', 'ja', 'approved', 'approved', 'rev', 'Reviewed history');
            INSERT INTO claim_evidence VALUES ('lesson', 'claimText', 'ref', 'formation');
            INSERT INTO reference VALUES ('ref', 'source', 'https://example.org/history');
            INSERT INTO source VALUES ('source', 'Dictionary');
        """)
        selection = {"林": {"claim": "lesson", "reference": "ref", "revision": "rev", "textRevision": "text-rev"}}
        projections = learner.required_history_projections(self.conn, selection)
        exact_history = {"claimID": "lesson", "text": "Reviewed history", "sourceTitle": "Dictionary",
                         "sourceURL": "https://example.org/history"}
        self.assertEqual(projections, {"林": exact_history})
        self.replace_explainer_record(self.record | {"reviewedHistory": exact_history})
        self.assertEqual(learner.verify_lookup_payloads(self.conn, required_history_projections=projections), {
            "dictionaryCharacters": 1, "glyphs": 1, "componentMemberships": 1,
        })
        for field, value in (("text", "Stale text"), ("sourceTitle", "Different dictionary"),
                             ("sourceURL", "https://example.org/other")):
            with self.subTest(field=field):
                self.replace_explainer_record(self.record | {"reviewedHistory": exact_history | {field: value}})
                with self.assertRaisesRegex(ValueError, f"reviewed history {field} does not match approved evidence"):
                    learner.verify_lookup_payloads(self.conn, required_history_projections=projections)

        for mutation in ("UPDATE approved_claim SET text_revision='old'", "DELETE FROM claim_evidence",
                         "DELETE FROM reference", "DELETE FROM source"):
            with self.subTest(mutation=mutation):
                self.conn.execute("SAVEPOINT broken_history")
                self.conn.execute(mutation)
                with self.assertRaisesRegex(ValueError, "lacks its approved claim and citation"):
                    learner.required_history_projections(self.conn, selection)
                self.conn.execute("ROLLBACK TO broken_history")
                self.conn.execute("RELEASE broken_history")

    def test_standalone_requires_strokes_while_helper_keeps_legacy_fixture_shape(self):
        record = {"character": "林", "components": [{"id": "left", "shape": "木", "roles": ["Meaning"]}]}
        self.replace_explainer_record(record)
        self.assertEqual(learner.verify_lookup_payloads(self.conn), {
            "dictionaryCharacters": 1, "glyphs": 1, "componentMemberships": 1,
        })
        with self.assertRaisesRegex(ValueError, "missing learner strokes"):
            learner.verify_lookup_payloads(self.conn, require_strokes=True)

        record["strokes"] = [{"id": "s1", "path": "M0 0L1 1"}]
        self.replace_explainer_record(record)
        with self.assertRaisesRegex(ValueError, "missing learner component stroke indexes"):
            learner.verify_lookup_payloads(self.conn, require_strokes=True)

    def test_rejects_relationally_valid_sqlite_with_missing_explainer_index(self):
        self.conn.execute("DELETE FROM explainer_glyph")
        learner.verify_integrity(self.conn)
        with self.assertRaisesRegex(ValueError, "manifest glyphs does not match"):
            learner.verify_lookup_payloads(self.conn)

    def test_rejects_compressed_data_and_index_ranges_sqlite_cannot_check(self):
        with self.subTest(payload="invalid dictionary deflate"):
            original, = self.conn.execute("SELECT payload FROM kanjidic_glyph").fetchone()
            self.conn.execute("UPDATE kanjidic_glyph SET payload=x'ff'")
            with self.assertRaisesRegex(ValueError, "invalid DEFLATE payload"):
                learner.verify_lookup_payloads(self.conn)
            self.conn.execute("UPDATE kanjidic_glyph SET payload=?", (original,))
        self.conn.execute("UPDATE explainer_glyph SET byte_offset=1")
        with self.assertRaisesRegex(ValueError, "invalid learner glyph range"):
            learner.verify_lookup_payloads(self.conn)

    def replace_explainer_record(self, record):
        raw = json.dumps(record).encode()
        self.conn.execute("UPDATE explainer_block SET decoded_size=?, payload=?", (len(raw), zlib.compress(raw, wbits=-15)))
        self.conn.execute("UPDATE explainer_glyph SET byte_length=?", (len(raw),))

    def replace_dictionary_record(self, scalar, record):
        raw = json.dumps(record, ensure_ascii=False).encode()
        packed = zlib.compress(raw, wbits=-15)
        existing = self.conn.execute("SELECT 1 FROM kanjidic_glyph WHERE scalar=?", (scalar,)).fetchone()
        if existing:
            self.conn.execute("UPDATE kanjidic_glyph SET decoded_size=?,payload=? WHERE scalar=?",
                              (len(raw), packed, scalar))
        else:
            self.conn.execute("INSERT INTO kanjidic_glyph VALUES (?,?,?)", (scalar, len(raw), packed))

    def test_rejects_oversized_or_extended_deflate_streams(self):
        original, = self.conn.execute("SELECT payload FROM explainer_block").fetchone()
        for data, error in (
            (original + b"trailer", "invalid DEFLATE payload for explainer block"),
            (original + b"\0" * learner.MAX_EXPLAINER_BLOCK_BYTES, "invalid compressed size"),
            (original[:-1], "invalid DEFLATE payload for explainer block"),
        ):
            with self.subTest(message=error, length=len(data)):
                self.conn.execute("UPDATE explainer_block SET payload=?", (data,))
                with self.assertRaisesRegex(ValueError, error):
                    learner.verify_lookup_payloads(self.conn)
        self.conn.execute("UPDATE explainer_block SET payload=?, decoded_size=1", (original,))
        with self.assertRaisesRegex(ValueError, "DEFLATE payload exceeds declared size"):
            learner.verify_lookup_payloads(self.conn)

    def test_rejects_oversized_decoded_blocks_and_individual_cards(self):
        for limit, error in (
            (learner.MAX_EXPLAINER_BLOCK_BYTES, "invalid decoded size for explainer block"),
            (learner.MAX_EXPLAINER_GLYPH_BYTES, "invalid learner glyph range"),
        ):
            with self.subTest(limit=limit):
                self.replace_explainer_record(self.record | {"explanation": "a" * limit})
                with self.assertRaisesRegex(ValueError, error):
                    learner.verify_lookup_payloads(self.conn)

    def test_rejects_cards_with_extra_strokes_or_invalid_indexes(self):
        self.replace_explainer_record(self.record | {"strokes": self.record["strokes"] * (learner.MAX_EXPLAINER_STROKES + 1)})
        with self.assertRaisesRegex(ValueError, "invalid learner strokes"):
            learner.verify_lookup_payloads(self.conn)
        part, = self.record["components"]
        for index in (True, 0.5, -1, 1):
            with self.subTest(index=index):
                self.replace_explainer_record(self.record | {"components": [part | {"strokes": [index]}]})
                with self.assertRaisesRegex(ValueError, "invalid learner component stroke indexes"):
                    learner.verify_lookup_payloads(self.conn)

    def test_rejects_oversized_learner_metadata_by_byte_count(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "learner.sqlite"
            with closing(sqlite3.connect(path)) as conn:
                conn.executescript(f"""
                    PRAGMA application_id={learner.APPLICATION_ID};
                    PRAGMA user_version={learner.SCHEMA_VERSION};
                    CREATE TABLE asset(name TEXT PRIMARY KEY, data BLOB NOT NULL) WITHOUT ROWID;
                """)
                metadata = json.dumps({"note": "日" * (learner.MAX_LEARNER_METADATA_BYTES // 3)}, ensure_ascii=False)
                conn.execute("INSERT INTO asset VALUES (?,?)", (learner.ASSET_NAME, metadata))
                conn.commit()
            with self.assertRaisesRegex(ValueError, f"{learner.ASSET_NAME} must contain 1 to {learner.MAX_LEARNER_METADATA_BYTES} bytes"):
                learner.verify_learner(path, learner.digest(path))

    def test_rejects_component_index_disagreement_with_the_card(self):
        self.conn.execute("UPDATE component_membership SET role='Sound'")
        with self.assertRaisesRegex(ValueError, "missing learner component membership"):
            learner.verify_lookup_payloads(self.conn)

    def test_standalone_manifest_requires_a_lowercase_sha256_generation(self):
        row, = self.conn.execute("SELECT data FROM asset WHERE name='manifest.json'").fetchone()
        manifest = json.loads(row)
        expected = learner.verify_lookup_payloads(self.conn)
        with self.assertRaisesRegex(ValueError, "manifest generation"):
            learner.verify_lookup_payloads(self.conn, require_generation=True)

        for value in (123, "", "A" * 64, "g" * 64, "a" * 63, "a" * 65):
            with self.subTest(value=value):
                self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
                    json.dumps(manifest | {"generation": value}),
                ))
                with self.assertRaisesRegex(ValueError, "manifest generation"):
                    learner.verify_lookup_payloads(self.conn, require_generation=True)

        self.conn.execute("UPDATE asset SET data=? WHERE name='manifest.json'", (
            json.dumps(manifest | {"generation": "0123456789abcdef" * 4}),
        ))
        self.assertEqual(learner.verify_lookup_payloads(self.conn, require_generation=True), expected)

    def test_rejects_empty_or_oversized_standalone_files_before_hashing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "learner.sqlite"
            for size in (0, learner.MAX_LEARNER_DATABASE_BYTES, learner.MAX_LEARNER_DATABASE_BYTES + 1):
                with self.subTest(size=size):
                    with path.open("wb") as stream:
                        stream.truncate(size)
                    with self.assertRaisesRegex(ValueError, "learner database size"):
                        learner.verify_learner(path, "0" * 64)

    def test_rejects_wal_sidecars_beside_an_exact_main_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "learner.sqlite"
            with closing(sqlite3.connect(path)) as conn:
                conn.execute("CREATE TABLE consumer_data(value TEXT)")
                self.assertEqual(conn.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
                conn.execute("INSERT INTO consumer_data VALUES ('in the WAL')")
                conn.commit()
                expected = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertTrue(path.with_name(path.name + "-wal").is_file())
                with self.assertRaisesRegex(ValueError, "standalone learner SQLite has a sidecar"):
                    learner.verify_learner(path, expected)
