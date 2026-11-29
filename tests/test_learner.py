import gzip
import json
from contextlib import closing
from pathlib import Path
import sqlite3
import unittest
import xml.etree.ElementTree as ET
import zlib

from kanjidb.learner_explainer import SCHEMA, apply_holds, story_matches_drawing, write_block
from kanjidb.learner_geometry import read_geometry
from kanjidb import learner, learner_kanjidic
from kanjidb.learner_kanjidic import character_record


class StandaloneDictionaryTests(unittest.TestCase):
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
        apply_holds(record, [("historical-phonetic", "occurrence", "g2")])
        self.assertIsNone(part["explanation"])
        self.assertIsNone(part["roleContent"]["Sound"]["explanation"])
        self.assertEqual(part["roles"], ["Sound"])
        self.assertEqual(part["label"], "コウ")
        record.update(wholeCharacterLessons=[{"text": "held"}], takeaway={"kind": "picture"})
        apply_holds(record, [("historical-origin", "character", "胃")])
        self.assertNotIn("wholeCharacterLessons", record)
        self.assertIsNone(record["takeaway"])

    def test_hold_preserves_an_independently_reviewed_historical_sound_role(self):
        part = {"id": "g1", "groups": ["g1"], "shape": "𠩺", "roles": ["Sound"],
                "roleContent": {"Sound": {"explanation": "held"}}, "explanation": "held"}
        evidence = {"status": "reviewed-override", "character": "釐",
                    "claims": [{"shape": "𠩺", "roles": ["Sound"], "changed": False}]}
        record = {"character": "釐", "components": [part], "formationEvidence": [evidence]}
        apply_holds(record, [("historical-phonetic", "occurrence", "g1")])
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
