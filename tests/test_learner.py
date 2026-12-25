import gzip
import json
import copy
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib
from zipfile import ZipFile

from scripts.generate_learner_reading_policy import apply_reviewed_visible_readings
from kanjidb.learner_explainer import SCHEMA, apply_editorial_holds, apply_holds, donor_records, story_matches_drawing, write_block
from kanjidb.learner_geometry import read_geometry
from kanjidb import database, learner, learner_explainer, learner_kanjidic
from kanjidb.learner_kanjidic import character_record


class StandaloneDictionaryTests(unittest.TestCase):
    def test_explainer_block_preserves_reader_payload(self):
        # Reader decodes required evidence fields and uses the inline lists for
        # full families. Test the exported bytes, including the 25th neighbor.
        with ZipFile(learner.source_path(Path(__file__).resolve().parents[1], "kanji-explanations.zip")) as archive:
            records = donor_records(archive)
        entries = [(ord(c), records[c]) for c in "味海村"]
        self.assertTrue(any(r.get("formationEvidence") for _, r in entries))
        self.assertTrue(any(len(p["visibleRelated"]) > 24 for _, r in entries for p in r["components"]))
        with closing(sqlite3.connect(":memory:")) as conn:
            conn.executescript(SCHEMA)
            write_block(conn, 1, entries)
            raw = zlib.decompress(conn.execute("SELECT payload FROM explainer_block").fetchone()[0], -15)
            for scalar, offset, size in conn.execute("SELECT scalar,byte_offset,byte_length FROM explainer_glyph"):
                self.assertEqual(json.loads(raw[offset:offset + size]), records[chr(scalar)])

    def test_text_history_requires_matching_review_and_preserves_sound_family(self):
        root = Path(__file__).resolve().parents[1]
        selections = json.loads((root / "data/learner/history-selections.json").read_text())
        with ZipFile(learner.source_path(root, "kanji-explanations.zip")) as archive:
            original = donor_records(archive)
        records = {s["character"]: copy.deepcopy(original[s["character"]]) for s in selections}
        with closing(sqlite3.connect(":memory:")) as review:
            review.executescript("""
                CREATE TABLE current_approved_claim(id, revision, text_revision, subject_literal,
                    subject_type, kind, locale, text);
                CREATE TABLE source(id, project);
                INSERT INTO source VALUES ('kanjipedia', '漢字ペディア');
                CREATE TABLE reference(id, source_id, url);
                CREATE TABLE claim_evidence(claim_id, reference_id, claim_field);
            """)
            for s in selections:
                review.execute("INSERT INTO reference VALUES (?, 'kanjipedia', ?)",
                               (s["reference"], "https://www.kanjipedia.jp/kanji/" + s["character"]))
                review.execute("INSERT INTO claim_evidence VALUES (?, ?, 'claimText')", (s["claim"], s["reference"]))
                review.execute("""INSERT INTO current_approved_claim VALUES (?, ?, 'stale', ?,
                    'character','historical-origin','en','Reviewed lesson')""",
                    (s["claim"], s["revision"], s["character"]))
            learner_explainer.apply_history_selections(records, review, selections)
            self.assertTrue(all(records[c] == original[c] for c in records))
            for selection in selections:
                review.execute("UPDATE current_approved_claim SET text_revision=? WHERE id=?",
                               (selection["textRevision"], selection["claim"]))
            legacy_records = {s["character"]: copy.deepcopy(original[s["character"]]) for s in selections}
            learner_explainer.apply_history_selections(legacy_records, review, selections)
            for selection in selections:
                self.assertEqual(set(legacy_records[selection["character"]]["reviewedHistory"]),
                                 {"text", "sourceTitle", "sourceURL"})
            learner_explainer.apply_history_selections(records, review, selections, include_claim_id=True)
            for selection in selections:
                c = selection["character"]
                self.assertEqual(records[c]["reviewedHistory"], {
                    "claimID": selection["claim"],
                    "text": "Reviewed lesson", "sourceTitle": "漢字ペディア",
                    "sourceURL": "https://www.kanjipedia.jp/kanji/" + c,
                })
                self.assertEqual(records[c]["components"], original[c]["components"])
                self.assertEqual(records[c]["usedAsComponent"], original[c]["usedAsComponent"])
                self.assertEqual(records[c]["sourceURLs"], original[c]["sourceURLs"])

    def test_superseded_male_origin_stays_withheld_if_its_replacement_is_withdrawn(self):
        root = Path(__file__).resolve().parents[1]
        donor_path = learner.source_path(Path("unused"), "kanji-explanations.zip")
        with ZipFile(donor_path) as archive:
            original = donor_records(archive)
        record = copy.deepcopy(original["男"])
        old_url = "https://en.wiktionary.org/w/index.php?title=%E7%94%B7&oldid=92739176#Glyph_origin"
        self.assertTrue(any(lesson.get("sourceURL") == old_url for lesson in record["wholeCharacterLessons"]))

        claim_id = "donor-2309499731cf457fe54014f0"
        apply_editorial_holds(
            {"男": record},
            {"男": [("historical-origin", "character", "男", claim_id)]},
            learner_explainer.DONOR_SHA256,
            {claim_id},
        )
        self.assertFalse(any(lesson.get("sourceURL") == old_url for lesson in record.get("wholeCharacterLessons", [])))
        self.assertNotIn(old_url, record["sourceURLs"])
        self.assertIsNone(record.get("takeaway"))
        self.assertFalse(any(item.get("sourceURL") == old_url for item in record.get("formationEvidence", [])))

        with closing(sqlite3.connect(":memory:")) as research:
            learner_explainer.apply_history_selections(record and {"男": record}, research, [])
        self.assertIsNone(record.get("reviewedHistory"))
        self.assertNotIn("wholeCharacterLessons", record)

    def test_family_preview_requires_ranked_receiver_with_matching_role_and_reading(self):
        def part(role, reading=None, examples=()):
            return {"shape": "方", "roles": [role], "strokes": [0],
                    "readingRelationship": {"defaultReading": reading, "usefulExamples": list(examples)}}

        members = ["舫", "坊", "仿", "訪"]
        family = {"role": "Sound", "characters": members.copy()}
        records = {"方": {"usedAsComponent": [family]},
                   "舫": {"components": [part("Sound", "ホウ")]},
                   "坊": {"components": [part("Sound", "ホウ", [{"word": "坊主", "kanjiReading": "ぼう"}])]},
                   "仿": {"components": [part("Part")]},
                   "訪": {"components": [part("Sound", "ホウ", [{"word": "訪問", "kanjiReading": "ほう"}])]}}
        learner_explainer.select_family_previews(records, {"坊", "仿"})
        self.assertNotIn("previewCharacter", family)
        learner_explainer.select_family_previews(records, {"坊", "仿", "訪"})
        self.assertEqual(family["previewCharacter"], "訪")
        self.assertEqual(family["previewClue"], "ホウ")
        self.assertEqual(family["characters"], members)
        records["訪"]["components"][0]["readingRelationship"]["usefulExamples"] = [{"word": "方向", "kanjiReading": "ほう"}]
        learner_explainer.select_family_previews(records, {"訪"})
        self.assertNotIn("previewCharacter", family)
        self.assertNotIn("previewClue", family)

    def test_priority_sound_preview_requires_a_ranked_exact_alignment(self):
        # A priority character may lack a KANJIDIC2 newspaper rank.
        family = {"role": "Sound", "characters": ["嘩"]}
        meaning = {"role": "Meaning", "characters": ["嘩"]}
        row = {"surface": "喧嘩", "reading": "けんか", "alignedReading": "か",
               "character": "嘩", "position": 1, "rank": 3800}
        part = {"shape": "華", "roles": ["Sound", "Meaning"], "strokes": [0],
                "roleContent": {"Meaning": {"label": "flower"}},
                "readingRelationship": {"defaultReading": "カ",
                    "usefulExamples": [{"word": "喧嘩", "reading": "けんか", "kanjiReading": "か"}],
                    "readingPattern": {"examples": [row]}}}
        records = {"華": {"usedAsComponent": [family, meaning]}, "嘩": {"components": [part]}}
        learner_explainer.select_family_previews(records, set())
        self.assertNotIn("previewCharacter", family)
        learner_explainer.select_family_previews(records, set(), priority_characters={"嘩"})
        self.assertEqual((family["previewCharacter"], family["previewClue"]), ("嘩", "カ"))
        self.assertNotIn("previewCharacter", meaning)
        for field, wrong in (("position", 0), ("position", True), ("reading", "けんが"),
                             ("rank", 0), ("rank", True), ("alignedReading", "が")):
            with self.subTest(field=field):
                original = row[field]
                row[field] = wrong
                learner_explainer.select_family_previews(records, set(), priority_characters={"嘩"})
                self.assertNotIn("previewCharacter", family)
                row[field] = original

    def test_sound_preview_prefers_the_better_attested_exact_word_reading(self):
        def receiver(peer, word, reading, rank):
            return {"components": [{"shape": "中", "roles": ["Sound"], "strokes": [0],
                    "readingRelationship": {"defaultReading": "チュウ",
                        "usefulExamples": [{"word": word, "reading": reading, "kanjiReading": "ちゅう"}],
                        "readingPattern": {"examples": [{"surface": word, "reading": reading,
                            "alignedReading": "ちゅう", "character": peer, "position": 0, "rank": rank}]}}}]}

        family = {"role": "Sound", "characters": ["仲", "忠"]}
        records = {"中": {"usedAsComponent": [family]}, "仲": receiver("仲", "仲裁", "ちゅうさい", 13684),
                   "忠": receiver("忠", "忠告", "ちゅうこく", 3470)}
        learner_explainer.select_family_previews(records, {"仲", "忠"})
        self.assertEqual(family["previewCharacter"], "忠")
        for field, wrong in [("reading", "べつ"), ("position", 1), ("rank", 0)]:
            row = records["忠"]["components"][0]["readingRelationship"]["readingPattern"]["examples"][0]
            original = row[field]
            row[field] = wrong
            learner_explainer.select_family_previews(records, {"仲", "忠"})
            self.assertEqual(family["previewCharacter"], "仲")
            row[field] = original
        self.assertEqual(family["characters"], ["仲", "忠"])

    def test_unranked_meaning_preview_requires_a_matching_group_and_pinned_gloss(self):
        family = {"role": "Meaning", "characters": ["孵", "別"]}
        part = {"shape": "卵", "roles": ["Meaning"], "strokes": [0], "id": "egg", "groups": ["egg"],
                "roleContent": {"Meaning": {"label": "egg"}}}
        group = {"id": "egg", "strokes": [0], "attributes": {"element": "卵"}}
        claim = {"shape": "卵", "roles": ["Meaning"], "changed": False, "sourceGloss": "egg",
                 "sourceGlossStatus": "plain", "source": {"character": "孵", "revisionID": 87640444}}
        evidence = {"character": "孵", "claims": [claim], "status": "supported",
                    "sourceURL": "https://en.wiktionary.org/w/index.php?title=%E5%AD%B5&oldid=87640444#Glyph_origin"}
        receiver = {"components": [part], "groups": [group], "formationEvidence": [evidence]}
        records = {"卵": {"usedAsComponent": [family]}, "孵": receiver}
        learner_explainer.select_family_previews(records, set())
        self.assertNotIn("previewCharacter", family)
        counts = learner_explainer.select_family_previews(records, set(), priority_characters={"孵"})
        self.assertEqual(counts["meaningFamilyPreviews"], 1)
        self.assertEqual((family["previewCharacter"], family["previewClue"]), ("孵", "egg"))
        for item, field, wrong in (
            (evidence, "status", "unsupported"), (evidence, "character", "別"),
            (claim, "sourceGloss", "spawn"), (claim, "changed", True), (claim, "roles", ["Sound"]),
            (claim["source"], "revisionID", None), (claim["source"], "revisionID", 123),
            (claim["source"], "character", "別"), (evidence, "sourceURL", "https://en.wiktionary.org/wiki/孵"),
            (group, "strokes", [1]), (group, "attributes", {"element": "卵", "variant": "true"}),
            (part, "groups", ["egg", "other"]),
        ):
            with self.subTest(field=field, wrong=wrong):
                original = item[field]
                item[field] = wrong
                learner_explainer.select_family_previews(records, set(), priority_characters={"孵"})
                self.assertNotIn("previewCharacter", family)
                item[field] = original
        records["別"] = {"components": [part]}
        learner_explainer.select_family_previews(records, {"別"}, priority_characters={"孵"})
        self.assertEqual(family["previewCharacter"], "別")

    def test_meaning_preview_uses_the_label_for_its_role(self):
        part = {"roles": ["Meaning", "Sound"], "label": "セイ"}
        self.assertFalse(learner_explainer.family_preview_clue("清", part, "Meaning"))
        part["roleContent"] = {"Meaning": {"label": "clear"}}
        self.assertEqual(learner_explainer.family_preview_clue("清", part, "Meaning"), "clear")

    def test_compact_selection_contract_contains_only_reviewed_claim_revisions(self):
        root = Path(__file__).resolve().parents[1]
        selections = json.loads((root / "data/learner/compact-component-selections.json").read_text())
        self.assertTrue(selections)
        for selection in selections:
            with self.subTest(claim=selection["claim"]):
                self.assertEqual(set(selection), {"claim", "revision", "textRevision"})
                self.assertRegex(selection["revision"], r"^[0-9a-f]{64}$")
                self.assertRegex(selection["textRevision"], r"^[0-9a-f]{64}$")

    def test_unranked_readings_remain_visible_without_frequency_styling(self):
        root = Path(__file__).resolve().parents[1]
        display = json.loads((root / "data/learner/reading-display.json").read_text())
        expected = {
            "蔚": ("onyomiDisplayStyles", "ウツ"),
            "遑": ("onyomiDisplayStyles", "コウ"),
            "謎": ("onyomiDisplayStyles", "メイ"),
        }
        for character, (field, reading) in expected.items():
            with self.subTest(character=character, reading=reading):
                self.assertNotIn(reading, display["records"].get(character, {}).get(field, {}))

    def test_unaligned_daimai_reading_does_not_rank_bai(self):
        root = Path(__file__).resolve().parents[1]
        display = json.loads((root / "data/learner/reading-display.json").read_text())
        # 大枚(たいまい) has 枚=マイ, not the exact reading 枚=バイ.
        style = display["records"]["枚"]["onyomiDisplayStyles"]["バイ"]
        self.assertNotEqual(style, "lowerFrequency")

    def test_reviewed_readings_remove_only_historical_style(self):
        for character, reading in (("蔚", "ウツ"), ("遑", "コウ"), ("謎", "メイ")):
            with self.subTest(character=character, reading=reading):
                record = {
                    "literal": character,
                    "onyomi": [reading],
                    "onyomiDisplayStyles": {reading: "historical"},
                }
                apply_reviewed_visible_readings(record)
                self.assertNotIn("onyomiDisplayStyles", record)

                ranked = {
                    "literal": character,
                    "onyomi": [reading],
                    "onyomiDisplayStyles": {reading: "lowerFrequency"},
                }
                apply_reviewed_visible_readings(ranked)
                self.assertEqual(ranked["onyomiDisplayStyles"][reading], "lowerFrequency")

    def test_pinned_explainer_donor_is_a_checked_in_source(self):
        root = Path(__file__).resolve().parents[1]
        donor = learner.source_path(Path("unused"), "kanji-explanations.zip")
        self.assertEqual(donor, root / "sources" / "kanji-explanations-"
                         f"{learner.learner_explainer.DONOR_SHA256}.zip")
        self.assertEqual(learner.digest(donor), learner.learner_explainer.DONOR_SHA256)

    def test_glossless_record_retains_readings_alternate_codes_and_reference_qualifiers(self):
        entry = ET.fromstring('''<character><literal>乁</literal><codepoint>
          <cp_value cp_type="ucs">4e41</cp_value><cp_value cp_type="jis213">2-01-01</cp_value>
          </codepoint><radical><rad_value rad_type="classical">1</rad_value></radical>
          <misc><stroke_count>1</stroke_count><variant var_type="jis208">1-01-01</variant><jlpt>2</jlpt></misc>
          <dic_number><dic_ref dr_type="moro" m_vol="1" m_page="2">3</dic_ref></dic_number>
          <query_code><q_code qc_type="skip" skip_misclass="posn">2-3-4</q_code></query_code>
          <reading_meaning><rmgroup><reading r_type="ja_on">イ</reading>
          <reading r_type="ja_kun">なが.れる</reading></rmgroup></reading_meaning></character>''')
        record = character_record(entry)
        self.assertEqual(record["literal"], "乁")
        self.assertEqual(record["readingMeaning"]["groups"][0]["meanings"], [])
        self.assertEqual(record["readingMeaning"]["groups"][0]["readings"][1]["value"], "なが.れる")
        self.assertEqual(record["misc"]["variants"], [{"type": "jis208", "value": "1-01-01"}])
        self.assertEqual(record["dictionaryReferences"][0]["morohashi"], {"volume": 1, "page": 2})
        self.assertEqual(record["queryCodes"][0]["skipMisclassification"], "posn")
        self.assertEqual(record["misc"]["jlptLevel"], 2)

    def test_entire_baseline_round_trips_reading_groups_glosses_and_names(self):
        root = Path(__file__).resolve().parents[1]
        source = root / "sources" / f"kanjidic2-{learner_kanjidic.VERSION}.xml.gz"
        with gzip.open(source) as stream:
            entries = {ord(entry.findtext("literal")): entry for entry in ET.parse(stream).findall("character")}
        with closing(sqlite3.connect(":memory:")) as conn:
            conn.executescript(learner_kanjidic.SCHEMA)
            learner_kanjidic.import_baseline(conn, source, {})
            rows = conn.execute("SELECT scalar,decoded_size,payload FROM kanjidic_glyph ORDER BY scalar")
            seen = set()
            for scalar, size, payload in rows:
                encoded = zlib.decompress(payload, -15)
                self.assertEqual(len(encoded), size)
                record = json.loads(encoded)
                self.assertEqual(ord(record["literal"]), scalar)
                source_entry = entries[scalar]
                seen.add(scalar)
                rm = record["readingMeaning"]
                if source_entry.find("reading_meaning") is None:
                    self.assertIsNone(rm)
                    continue
                self.assertEqual(rm["nanori"], [n.text for n in source_entry.findall("reading_meaning/nanori")])
                groups = source_entry.findall("reading_meaning/rmgroup")
                self.assertEqual(len(rm["groups"]), len(groups))
                for actual, group in zip(rm["groups"], groups):
                    self.assertEqual([(r["type"], r["onType"], r["status"], r["value"]) for r in actual["readings"]],
                                     [(r.get("r_type"), r.get("on_type"), r.get("r_status"), r.text)
                                      for r in group.findall("reading")])
                    self.assertEqual([(m["lang"], m["value"]) for m in actual["meanings"]],
                                     [(m.get("m_lang", "en"), m.text) for m in group.findall("meaning")])
            self.assertEqual(seen, set(entries))
            self.assertEqual(len(seen), 13_108)
            reverse = set(conn.execute("SELECT kind,scalar FROM kanjidic_reading WHERE reading=?", ("イ",)))
            self.assertIn(("ja_on", ord("乁")), reverse)
            self.assertEqual(conn.execute("SELECT DISTINCT kind FROM kanjidic_reading ORDER BY kind").fetchall(),
                             [("ja_kun",), ("ja_on",), ("nanori",)])

    def test_both_namespaces_preserve_descendant_strokes_and_repeated_parts(self):
        for suffix in ("", "/"):
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:kvg="http://kanjivg.tagaini.net{suffix}" viewBox="0 0 109 109">
              <g id="kvg:06797" kvg:element="林">
              <g id="left" kvg:element="木"><g id="nested"><path id="s1" d="M1 2L3 4"/></g></g>
              <g id="right" kvg:element="木"><path id="s2" d="M2 3L4 5"/></g></g></svg>'''.encode()
            record = read_geometry("林", svg)
            self.assertEqual([part["shape"] for part in record["components"]], ["木", "木"])
            self.assertEqual([part["strokes"] for part in record["components"]], [[0], [1]])
            self.assertEqual(record["groups"][0]["strokes"], [0, 1])
            with self.assertRaises(ValueError):
                read_geometry("朗", svg)

    def test_story_crosswalk_requires_both_exact_form_and_complete_stroke_binding(self):
        record = {"groups": [{"id": "left", "attributes": {"element": "木"}, "strokes": [0, 1]}],
                  "strokes": [{"id": "s1"}, {"id": "s2"}]}
        self.assertTrue(story_matches_drawing(record, [("left", "木", "left; strokes=s1,s2")]))
        record["strokes"] = [{"id": "s9"}, {"id": "s10"}]
        self.assertTrue(story_matches_drawing(record, [("left", "木", "left; strokes=s10,s9")]))
        record["strokes"] = [{"id": "s1"}, {"id": "s2"}]
        for binding in [("left", "本", "left; strokes=s1,s2"), ("left", "木", "left; strokes=s1"),
                        ("right", "木", "left; strokes=s1,s2")]:
            self.assertFalse(story_matches_drawing(record, [binding]))

    def test_held_explanation_preserves_independent_modern_sound(self):
        part = {"id": "g2", "groups": ["g2"], "roles": ["Sound"], "explanation": "held wording",
                "label": "コウ", "roleContent": {"Sound": {"explanation": "held wording"}},
                "readingRelationship": {"readings": ["コウ"]}}
        record = {"components": [part]}
        apply_holds(record, [("historical-phonetic", "occurrence", "g2", "held-sound")])
        self.assertIsNone(part["explanation"])
        self.assertIsNone(part["roleContent"]["Sound"]["explanation"])
        self.assertEqual(part["roles"], ["Sound"])
        self.assertEqual(part["label"], "コウ")
        record.update(character="胃", wholeCharacterLessons=[{"text": "held"}], takeaway={"kind": "picture"})
        apply_holds(record, [("historical-origin", "character", "胃", "donor-e627ef97818b01104da7ad5a")])
        self.assertEqual(record["wholeCharacterLessons"], [{"text": "held"}])
        self.assertEqual(record["takeaway"], {"kind": "picture"})

    def test_superseded_wei_origin_is_removed_from_authentic_learner_database(self):
        root = Path(__file__).resolve().parents[1]
        donor_path = learner.source_path(Path("unused"), "kanji-explanations.zip")
        donor_sha256 = learner.digest(donor_path)
        self.assertEqual(donor_sha256, learner_explainer.DONOR_SHA256)
        with tempfile.TemporaryDirectory() as temp:
            research_path = Path(temp) / "review.sqlite"
            database.build(root, research_path)
            with ZipFile(donor_path) as archive:
                originals = donor_records(archive)
            old_lesson = next(lesson for lesson in originals["胃"]["wholeCharacterLessons"]
                              if lesson["sourceURL"] ==
                              "https://en.wiktionary.org/w/index.php?title=%E8%83%83&oldid=92754596#Glyph_origin")
            self.assertTrue(old_lesson["text"])
            self.assertTrue(old_lesson["compactText"])
            self.assertNotEqual(old_lesson["text"], old_lesson["compactText"])

            results = {}
            origin_claim_id = "donor-e627ef97818b01104da7ad5a"
            original_reviewed_claim_ids = {origin_claim_id}
            for status in ("pending", "approved"):
                research = sqlite3.connect(research_path)
                if status == "pending":
                    research.execute("UPDATE claim SET status='candidate' WHERE id=?", (origin_claim_id,))
                    # Closing this connection rolls back the pending case before testing approval.
                output = sqlite3.connect(":memory:")
                output.executescript(SCHEMA)
                # The radical-name reference is used only in learner metadata.
                only_in_metadata = "shoken-kawa-radical"
                self.assertIsNone(research.execute(
                    "SELECT 1 FROM claim_evidence WHERE reference_id=?", (only_in_metadata,)
                ).fetchone())
                learner.approved_projection(output, research, {only_in_metadata})
                metadata = {"radicalForms": {"47": [{"displayNameReferences": [only_in_metadata]}]}}
                learner.verify_metadata_citations(output, learner.metadata_citations(metadata))
                output.execute("DELETE FROM _prov_ref WHERE id=?", (only_in_metadata,))
                with self.assertRaisesRegex(ValueError, "unresolved learner citation.*radicalForms.47"):
                    learner.verify_metadata_citations(output, learner.metadata_citations(metadata))
                projected = {literal: copy.deepcopy(originals[literal]) for literal in ("胃", "王")}
                holds = ({"胃": [("historical-origin", "character", "胃", origin_claim_id)]}
                         if status == "pending" else {})
                apply_editorial_holds(projected, holds, donor_sha256, original_reviewed_claim_ids)
                write_block(output, 0, [(ord(literal), record)
                                        for literal, record in sorted(projected.items(), key=lambda pair: ord(pair[0]))])
                rows = output.execute("""
                    SELECT g.scalar,g.byte_offset,g.byte_length,b.payload
                    FROM explainer_glyph g JOIN explainer_block b ON b.id=g.block_id
                    WHERE g.scalar IN (?,?)
                """, (ord("胃"), ord("王"))).fetchall()
                for scalar, offset, length, compressed in rows:
                    decoded = zlib.decompress(compressed, -15)
                    results[(status, chr(scalar))] = json.loads(decoded[offset:offset + length])
                claim_row = output.execute("SELECT id FROM approved_claim WHERE id=?", (origin_claim_id,)).fetchone()
                citation_count = output.execute("""
                    SELECT count(*) FROM claim_evidence e JOIN reference r ON r.id=e.reference_id
                    WHERE e.claim_id=? AND e.claim_field='claimText'
                """, (origin_claim_id,)).fetchone()[0]
                results[(status, "claim")] = claim_row
                results[(status, "citation_count")] = citation_count
                output.close()
                research.close()
            for status in ("pending", "approved"):
                stomach = results[(status, "胃")]
                serialized = json.dumps(stomach, ensure_ascii=False)
                self.assertNotIn(old_lesson["text"], serialized)
                self.assertNotIn(old_lesson["compactText"], serialized)
                self.assertNotIn(old_lesson["sourceURL"], serialized)
                self.assertNotIn("approvedHistoricalOrigins", stomach)
                unrelated = results[(status, "王")]
                self.assertEqual(unrelated.get("wholeCharacterLessons"),
                                 originals["王"].get("wholeCharacterLessons"))
                self.assertEqual(unrelated.get("takeaway"), originals["王"].get("takeaway"))
                if status == "pending":
                    self.assertIsNone(results[(status, "claim")])
                    self.assertEqual(results[(status, "citation_count")], 0)
                else:
                    self.assertEqual(results[(status, "claim")][0], origin_claim_id)
                    self.assertEqual(results[(status, "citation_count")], 2)

    def test_hold_preserves_an_independently_reviewed_historical_sound_role(self):
        part = {"id": "g1", "groups": ["g1"], "shape": "𠩺", "roles": ["Sound"],
                "roleContent": {"Sound": {"explanation": "held"}}, "explanation": "held"}
        evidence = {"status": "reviewed-override", "character": "釐",
                    "claims": [{"shape": "𠩺", "roles": ["Sound"], "changed": False}]}
        record = {"character": "釐", "components": [part], "formationEvidence": [evidence]}
        apply_holds(record, [("historical-phonetic", "occurrence", "g1", "held-sound")])
        self.assertEqual(part["roles"], ["Sound"])
        self.assertIsNone(part["roleContent"]["Sound"]["explanation"])

    def test_block_lookup_preserves_exact_unicode_identity(self):
        conn = sqlite3.connect(":memory:")
        try:
            conn.executescript(SCHEMA)
            data = [(ord(c), {"character": c}) for c in ("朗", "朗")]
            write_block(conn, 3, data)
            rows = conn.execute("""SELECT g.scalar,g.byte_offset,g.byte_length,b.decoded_size,b.payload
                FROM explainer_glyph g JOIN explainer_block b ON b.id=g.block_id ORDER BY g.scalar""")
            for scalar, offset, length, expected, payload in rows:
                raw = zlib.decompress(payload, -15)
                self.assertEqual(len(raw), expected)
                self.assertEqual(json.loads(raw[offset:offset+length])["character"], chr(scalar))
        finally:
            conn.close()
