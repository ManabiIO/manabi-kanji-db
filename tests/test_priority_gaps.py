"""The vocabulary worklist must preserve uncertainty at every screening step."""
import io
import sqlite3
import unittest
from unittest.mock import patch

from scripts import audit_priority_gaps as audit


class GapScreenTests(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE kanjidic_reading(scalar,kind,reading);
            INSERT INTO kanjidic_reading VALUES (unicode('読'),'ja_kun','よ.む');
            INSERT INTO kanjidic_reading VALUES (unicode('読'),'ja_on','ドク');
        """)
        self.card = dict(character="読", components=[])
        self.row = dict(surface="読む", reading="よむ", alignmentStatus="unique",
                        segments=[["読", "よ"], ["む", "む"]], globalRank=50000, novelRank=None)
        self.xml = """<JMdict><entry><ent_seq>20</ent_seq><k_ele><keb>読む</keb></k_ele>
            <r_ele><reb>よむ</reb></r_ele><sense><misc>archaic</misc></sense><sense/>
            </entry></JMdict>"""

    def result(self, *pairs, xml=None):
        stream = io.BytesIO((xml or self.xml).encode())
        return audit.screen(self.db, {"読": ("joyo", self.card)}, pairs, stream)["読"]

    def test_furthest_stage_preserves_uncertain_readings(self):
        self.assertEqual(self.result()["reason"], "noPair")
        for change in ({"alignmentStatus": "ambiguous"}, {"segments": [["読む", "よむ"]]},
                       {"surface": "読読"}, {"segments": []}):
            self.assertEqual(self.result(self.row | change)["reason"], "noUniqueSpan")
        wrong = self.row | {"reading": "よおむ", "segments": [["読", "よお"], ["む", "む"]]}
        self.assertEqual(self.result(wrong)["reason"], "noDictionaryMatch")
        self.assertEqual(self.result(self.row, xml="<JMdict/>")["reason"], "noModernPair")
        result = self.result(self.row | {"globalRank": 50001}, wrong)
        self.assertEqual(result["reason"], "outsideRankLimit")
        self.assertEqual(result["firstByRank"]["firstApplicableSense"], 2)
        self.assertEqual(result["firstByRank"]["dictionaryReading"], "よ.む")
        self.assertEqual(result["firstByRank"]["factRow"], 1)
        for change in ({}, {"globalRank": None, "novelRank": 50000}):
            self.assertEqual(self.result(wrong, self.row | change)["reason"], "needsReview")

    def test_ranked_locators_preserve_later_senses_and_homographs(self):
        xml = self.xml.replace("<sense/>", """
            <sense/><sense><stagk>違う</stagk></sense><sense><stagr>べつ</stagr></sense>
            <sense/>""").replace("</JMdict>", """
            <entry><ent_seq>21</ent_seq><k_ele><keb>読む</keb></k_ele>
            <r_ele><reb>よむ</reb></r_ele><sense/></entry></JMdict>""")
        rows = [self.row | {"globalRank": 50001}, self.row]
        locators = audit.sense_locators(self.db, {"読": ("joyo", self.card)}, rows, io.BytesIO(xml.encode()))
        self.assertEqual(locators, {"読": [[2, 20, 2], [2, 20, 5], [2, 21, 1]]})
        self.assertEqual(self.result(*rows, xml=xml)["firstByRank"]["firstApplicableSense"], 2)

    def test_requires_exact_sound_example(self):
        rel = dict(defaultReading="ドク", usefulExamples=[])
        self.card["components"] = [dict(roles=["Sound"], readingRelationship=rel)]
        self.assertEqual(self.result(self.row)["reason"], "lessonConflict")
        pair = dict(word="読書", reading="どくしょ", kanjiReading="どく")
        row = self.row | dict(surface=pair["word"], reading=pair["reading"],
                              segments=[["読", "どく"], ["書", "しょ"]])
        self.assertEqual(self.result(row)["reason"], "lessonConflict")
        rel["usefulExamples"].append(pair)
        xml = self.xml.replace("読む", "読書").replace("よむ", "どくしょ")
        result = self.result(row, xml=xml)
        self.assertEqual(result["reason"], "needsReview")
        self.assertTrue(result["firstByRank"]["soundLesson"])
        self.assertEqual(result["firstByRank"]["dictionaryReading"], "ドク")

    def test_pattern_candidates_require_exact_rank_position_and_sound_and_do_not_edit_cards(self):
        old = dict(word="読者", reading="どくしゃ", kanjiReading="どく")
        source = dict(surface="読書", reading="どくしょ", character="読",
                      alignedReading="どく", rank=50000, position=0)
        rel = dict(defaultReading="ドク", usefulExamples=[old], readingPattern=dict(examples=[source]))
        self.card["components"] = [dict(roles=["Sound"], readingRelationship=rel)]
        row = self.row | dict(surface="読書", reading="どくしょ", segments=[["読", "どく"], ["書", "しょ"]])
        xml = self.xml.replace("読む", "読書").replace("よむ", "どくしょ")

        def screen(fact):
            return audit.pattern_locators(self.db, {"読": ("joyo", self.card)}, [fact], io.BytesIO(xml.encode()))

        self.assertEqual(screen(row), {"読": [[1, 20, 2]]})
        self.assertEqual(rel["usefulExamples"], [old])
        self.assertEqual(screen(row | {"globalRank": None, "novelRank": 50000}), {})
        self.assertEqual(screen(row | {"alignmentStatus": "ambiguous"}), {})
        for change in ({"position": True}, {"position": 1}, {"rank": 49999}, {"character": "他"},
                       {"alignedReading": "よ"}, {"reading": "どくしよう"}):
            with patch.dict(source, change):
                self.assertEqual(screen(row), {})
        rel["usefulExamples"].append(dict(word="読書", reading="どくしょ", kanjiReading="どく"))
        self.assertEqual(screen(row), {})

    def test_only_empty_slots_in_the_two_priority_cohorts(self):
        db = self.db
        db.execute("CREATE TABLE learner_priority_character(scalar,cohort,cohort_position)")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            audit.gaps(db)
        rows = [(0x4e00 + i, "joyo", i + 1) for i in range(2136)]
        rows += [(0x6000 + i, "frequent-non-joyo", i + 1) for i in range(1001)]
        db.executemany("INSERT INTO learner_priority_character VALUES (?,?,?)", rows)
        cards = [(chr(s), {"example": {"word": "x"}} if n < 1000 or k == "joyo" else {})
                 for s, k, n in rows]
        with patch.object(audit, "card_records", return_value=cards):
            self.assertEqual(set(audit.gaps(db)), {chr(0x6000 + 999)})
        with patch.object(audit, "card_records", return_value=cards[1:]):
            with self.assertRaisesRegex(ValueError, "missing"):
                audit.gaps(db)
