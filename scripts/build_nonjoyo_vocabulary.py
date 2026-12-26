"""Rebuild the non-Jōyō word evidence from the reviewed choices and pinned archives."""
import argparse
from contextlib import closing
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3

from kanjidb import learner_vocabulary as vocabulary, yamlio
from kanjidb.learner_metadata import COMPOUND_SOURCE_REFERENCES
from scripts.build_compound_reading_usage import (
    FACT_INPUTS, FACTS_SHA256, RANK_LIMIT, current_pairs, load_lexical_audit,
)


# Editorial choices in character order. Recheck the scene before updating a binding.
# Word, full reading, December JMdict entry and one-based sense.
CHOICES = (
    ("仄か", "ほのか", 1603520, 1),
    ("仇", "あだ", 1577910, 1),
    ("佇む", "たたずむ", 1563190, 1),
    ("侘しい", "わびしい", 1606770, 1),
    ("偲ぶ", "しのぶ", 1321590, 1),
    ("儚い", "はかない", 1600630, 1),
    ("儲かる", "もうかる", 1534490, 1),
    ("兎", "うさぎ", 1443970, 1),
    ("兜", "かぶと", 1209030, 1),
    ("冴える", "さえる", 1297050, 2),
    ("凌ぐ", "しのぐ", 1554200, 1),
    ("凧", "たこ", 1581560, 1),
    ("凪", "なぎ", 1459650, 1),
    ("剃る", "そる", 1581900, 1),
    ("剥く", "むく", 1474370, 1),
    ("匙", "さじ", 1585630, 1),
    ("厠", "かわや", 1564980, 1),
    ("叩く", "たたく", 1416170, 1),
    ("叱る", "しかる", 1319580, 1),
    ("叶える", "かなえる", 1208880, 1),
    ("吊る", "つる", 1434020, 1),
    ("吠える", "ほえる", 1603420, 1),
    ("呆れる", "あきれる", 1515580, 1),
    ("呟く", "つぶやく", 1565120, 1),
    ("呻く", "うめく", 1565140, 1),
    ("咎める", "とがめる", 1565100, 1),
    ("咬む", "かむ", 1209240, 1),
    ("唸る", "うなる", 1565300, 1),
    ("啄む", "ついばむ", 2008990, 1),
    ("啜る", "すする", 1565270, 1),
    ("喋る", "しゃべる", 1427510, 1),
    ("喘ぐ", "あえぐ", 1565350, 1),
    ("嗄れる", "しゃがれる", 1005770, 1),
    ("嗜む", "たしなむ", 2008820, 1),
    ("嘘", "うそ", 1172400, 1),
    ("嘴", "くちばし", 1565560, 1),
    ("噂", "うわさ", 1172590, 1),
    ("噓", "うそ", 1172400, 1),
    ("噛む", "かむ", 1209240, 2),
    ("囀る", "さえずる", 1565710, 1),
    ("囁く", "ささやく", 1565670, 1),
    ("垢", "あか", 1277420, 1),
    ("埃", "ほこり", 1565750, 1),
    ("堰", "せき", 1955830, 1),
    ("塵", "ちり", 1369910, 1),
    ("壷", "つぼ", 1433870, 1),
    ("壺", "つぼ", 1433870, 1),
    ("夥しい", "おびただしい", 1565840, 1),
    ("奢る", "おごる", 1565940, 2),
    ("姪", "めい", 1532940, 1),
    ("娶る", "めとる", 2009880, 1),
    ("嬉しい", "うれしい", 1219510, 1),
    ("宥める", "なだめる", 1540250, 1),
    ("寅", "とら", 1457270, 1),
    ("尖る", "とがる", 1389970, 1),
    ("屑", "くず", 1246510, 1),
    ("嵌める", "はめる", 1566420, 1),
    ("嵩", "かさ", 1956520, 1),
    ("巌", "いわお", 2801250, 1),
    ("巳", "み", 1528180, 1),
    ("巴", "ともえ", 1470870, 1),
    ("巷", "ちまた", 1278350, 2),
    ("幌", "ほろ", 2174340, 1),
    ("庵", "いおり", 1154280, 1),
    ("廻る", "まわる", 1604300, 2),
    ("弛む", "ゆるむ", 1214430, 1),
    ("怯む", "ひるむ", 1236640, 1),
    ("悉く", "ことごとく", 1004570, 1),
    ("惹く", "ひく", 1982820, 1),
    ("憐れむ", "あわれむ", 1150140, 1),
    ("憚る", "はばかる", 1631520, 1),
    ("抉る", "えぐる", 1585570, 1),
    ("拵える", "こしらえる", 1567390, 3),
    ("挽く", "ひく", 1482080, 2),
    ("捌く", "さばく", 1299630, 2),
    ("捏ねる", "こねる", 1567410, 1),
    ("捧げる", "ささげる", 1516430, 2),
    ("捲る", "まくる", 1257800, 1),
    ("掟", "おきて", 1567460, 1),
    ("掠める", "かすめる", 1551880, 3),
    ("掬う", "すくう", 1226200, 1),
    ("掴む", "つかむ", 1433650, 1),
    ("掻く", "かく", 1399970, 1),
    ("揃う", "そろう", 1406110, 1),
    ("揉む", "もむ", 1567610, 2),
    ("撒く", "まく", 1303400, 1),
    ("撫でる", "なでる", 1498290, 1),
    ("旭", "あさひ", 1428500, 1),
    ("晒す", "さらす", 1593910, 2),
    ("朧", "おぼろ", 2587070, 1),
    ("杏", "あんず", 1586930, 1),
    ("杭", "くい", 1279450, 1),
    ("枷", "かせ", 1568000, 1),
    ("柴", "しば", 1956360, 1),
    ("栗", "くり", 1246880, 1),
    ("栞", "しおり", 1568040, 1),
    ("桶", "おけ", 1182830, 1),
    ("梁", "はり", 1648740, 1),
    ("梟", "ふくろう", 1568080, 1),
    ("梳かす", "とかす", 1598660, 1),
    ("棘", "とげ", 1598710, 1),
    ("椿", "つばき", 1433810, 1),
    ("楔", "くさび", 1568290, 1),
    ("楯", "たて", 1341840, 1),
    ("榊", "さかき", 1297160, 1),
    ("樫", "かし", 1207690, 1),
    ("樽", "たる", 1633680, 1),
    ("橘", "たちばな", 1226460, 1),
    ("橙", "だいだい", 1568370, 1),
    ("櫂", "かい", 1589630, 1),
    ("櫓", "やぐら", 1559990, 1),
    ("櫛", "くし", 1246490, 1),
    ("歪む", "ゆがむ", 1585360, 1),
    ("毟る", "むしる", 1568540, 1),
    ("涎", "よだれ", 1013160, 1),
    ("涸れる", "かれる", 1568740, 1),
    ("淀む", "よどむ", 1612590, 1),
    ("淋しい", "さびしい", 1579720, 2),
    ("淵", "ふち", 1501530, 1),
    ("渚", "なぎさ", 1343540, 1),
    ("溜まる", "たまる", 1552650, 1),
    ("溢れる", "あふれる", 1167610, 1),
    ("漕ぐ", "こぐ", 1400530, 1),
    ("漲る", "みなぎる", 1568820, 1),
    ("澱", "おり", 2076390, 1),
    ("濡れる", "ぬれる", 1467620, 1),
    ("炒める", "いためる", 1568920, 1),
    ("炙る", "あぶる", 1568910, 2),
    ("焔", "ほのお", 1177070, 1),
    ("焚く", "たく", 1596840, 1),
    ("煤", "すす", 1473540, 1),
    ("熾す", "おこす", 1569120, 1),
    ("燕", "つばめ", 1177350, 1),
    ("狐", "きつね", 1267340, 1),
    ("狸", "たぬき", 1416770, 1),
    ("狼", "おおかみ", 1560940, 1),
    ("猪", "いのしし", 1427010, 1),
    ("瓜", "うり", 1172570, 1),
    ("甥", "おい", 1179140, 1),
    ("甦る", "よみがえる", 1606020, 1),
    ("痣", "あざ", 1586350, 1),
    ("皺", "しわ", 1569740, 1),
    ("盃", "さかずき", 1472630, 1),
    ("眦", "まなじり", 1984810, 1),
    ("睨む", "にらむ", 1569880, 1),
    ("瞑る", "つぶる", 1585820, 1),
    ("瞼", "まぶた", 1569920, 1),
    ("砦", "とりで", 1295240, 1),
    ("磯", "いそ", 1955820, 1),
    ("祓う", "はらう", 2183000, 1),
    ("祟り", "たたり", 1570080, 1),
    ("祠", "ほこら", 1581260, 1),
    ("禊", "みそぎ", 1570110, 1),
    ("禿げる", "はげる", 1455420, 1),
    ("秤", "はかり", 1474220, 1),
    ("稀", "まれ", 1604280, 1),
    ("穿つ", "うがつ", 1854810, 1),
    ("窘める", "たしなめる", 1570200, 1),
    ("窪み", "くぼみ", 1246830, 1),
    ("窺う", "うかがう", 1172230, 1),
    ("竈", "かまど", 1928090, 1),
    ("竦む", "すくむ", 1570220, 2),
    ("竿", "さお", 1214060, 1),
    ("笠", "かさ", 1207670, 1),
    ("笹", "ささ", 1956300, 1),
    ("箒", "ほうき", 1566500, 1),
    ("簪", "かんざし", 1985350, 1),
    ("粥", "かゆ", 1209350, 1),
    ("糞", "くそ", 1504900, 2),
    ("紐", "ひも", 1487970, 1),
    ("綴じる", "とじる", 1433770, 1),
    ("綾", "あや", 2034990, 2),
    ("縋る", "すがる", 1610010, 1),
    ("縞", "しま", 1321670, 1),
    ("繋ぐ", "つなぐ", 1251900, 2),
    ("罠", "わな", 1570620, 1),
    ("罹る", "かかる", 1609500, 1),
    ("翅", "はね", 2844224, 1),
    ("耽る", "ふける", 1419010, 2),
    ("聡い", "さとい", 2087260, 1),
    ("聳える", "そびえる", 1570770, 1),
    ("肴", "さかな", 1297170, 1),
    ("脆い", "もろい", 1382220, 1),
    ("脛", "すね", 1570850, 1),
    ("腿", "もも", 1605310, 1),
    ("膿", "うみ", 1470560, 1),
    ("臍", "へそ", 1571170, 1),
    ("舐める", "なめる", 1571320, 1),
    ("舵", "かじ", 1408990, 1),
    ("苔", "こけ", 1411030, 1),
    ("苺", "いちご", 1571460, 1),
    ("茜", "あかね", 1151200, 2),
    ("茸", "きのこ", 1416010, 1),
    ("茹でる", "ゆでる", 1571470, 1),
    ("萌える", "もえる", 2013060, 1),
    ("葦", "あし", 1152820, 1),
    ("蒔く", "まく", 2611890, 1),
    ("蔓", "つる", 2153670, 1),
    ("蔦", "つた", 1433760, 1),
    ("蕾", "つぼみ", 1571800, 1),
    ("藪", "やぶ", 1634220, 1),
    ("蘇る", "よみがえる", 1606020, 1),
    ("蛆", "うじ", 1957180, 1),
    ("蛙", "かえる", 1577460, 1),
    ("蛸", "たこ", 1596910, 1),
    ("蛹", "さなぎ", 1571990, 1),
    ("蝉", "せみ", 1387080, 1),
    ("蝿", "はえ", 1474210, 1),
    ("蟹", "かに", 1202410, 1),
    ("蟻", "あり", 1225940, 1),
    ("蠅", "はえ", 1474210, 1),
    ("袂", "たもと", 2078380, 1),
    ("袴", "はかま", 1267440, 1),
    ("褪せる", "あせる", 1572410, 1),
    ("襖", "ふすま", 1181720, 1),
    ("襞", "ひだ", 1572480, 1),
    ("覗く", "のぞく", 1470840, 1),
    ("訊ねる", "たずねる", 1369940, 1),
    ("訛り", "なまり", 1572570, 1),
    ("訝る", "いぶかる", 1572610, 1),
    ("詫びる", "わびる", 1606790, 1),
    ("誂える", "あつらえる", 1572680, 1),
    ("誑かす", "たぶらかす", 1572700, 1),
    ("諺", "ことわざ", 1264600, 1),
    ("讃える", "たたえる", 1351230, 1),
    ("貰う", "もらう", 1535910, 1),
    ("貶す", "けなす", 1573120, 1),
    ("賑やか", "にぎやか", 1463480, 1),
    ("贖う", "あがなう", 1573230, 1),
    ("跪く", "ひざまずく", 1573270, 1),
    ("踵", "かかと", 1573310, 1),
    ("蹲る", "うずくまる", 1573330, 1),
    ("躓く", "つまずく", 1573400, 1),
    ("躱す", "かわす", 1984880, 1),
    ("軋む", "きしむ", 1573440, 1),
    ("輿", "こし", 2849016, 1),
    ("轍", "わだち", 1437770, 1),
    ("轟く", "とどろく", 1285710, 1),
    ("轢く", "ひく", 1612920, 1),
    ("辰", "たつ", 1416290, 1),
    ("辿る", "たどる", 1416690, 1),
    ("迸る", "ほとばしる", 1573660, 1),
    ("這う", "はう", 1474200, 1),
    ("逢う", "あう", 1198180, 1),
    ("遥か", "はるか", 1546930, 1),
    ("釘", "くぎ", 1436840, 1),
    ("鋏", "はさみ", 1573820, 1),
    ("鋸", "のこぎり", 1232930, 1),
    ("錆", "さび", 1593820, 1),
    ("錨", "いかり", 1609110, 1),
    ("鍔", "つば", 1433790, 1),
    ("鍬", "くわ", 1247180, 1),
    ("鎚", "つち", 1956700, 1),
    ("鏃", "やじり", 2150020, 1),
    ("閂", "かんぬき", 2007710, 1),
    ("隈", "くま", 2131810, 1),
    ("隼", "はやぶさ", 1478360, 1),
    ("雀", "すずめ", 1373560, 1),
    ("雛", "ひな", 2847628, 1),
    ("雫", "しずく", 1437210, 1),
    ("雹", "ひょう", 1574070, 1),
    ("靄", "もや", 1574130, 1),
    ("靡く", "なびく", 1575320, 1),
    ("鞄", "かばん", 1208910, 1),
    ("鞍", "くら", 1955780, 1),
    ("鞠", "まり", 1226280, 1),
    ("頬", "ほお", 1584160, 1),
    ("頷く", "うなずく", 1574310, 1),
    ("顰める", "しかめる", 1574340, 1),
    ("飴", "あめ", 1153520, 1),
    ("饐える", "すえる", 1574490, 1),
    ("馳せる", "はせる", 1949560, 2),
    ("騙す", "だます", 1574550, 1),
    ("髭", "ひげ", 1601810, 1),
    ("鮎", "あゆ", 1586720, 1),
    ("鮭", "さけ", 1579300, 1),
    ("鯉", "こい", 1271650, 1),
    ("鯖", "さば", 1299610, 1),
    ("鰻", "うなぎ", 1172500, 1),
    ("鳩", "はと", 1478330, 1),
    ("鳶", "とび", 1008670, 1),
    ("鴨", "かも", 1209250, 1),
    ("鷲", "わし", 1562630, 1),
    ("鷹", "たか", 1415510, 1),
    ("鼠", "ねずみ", 1397840, 1),
    ("齧る", "かじる", 1610640, 1),
)


def aligned_kun(row):
    """Only the initial kanji takes ruby. Every following kana must be literal."""
    word, reading = row["surface"], row["reading"]
    ending = word[1:]
    spans = row["segments"]
    if (row["alignmentStatus"] != "unique" or not spans or spans[0][0] != word[0]
            or spans[1:] != ([[ending, ending]] if ending else [])
            or not spans[0][1] or spans[0][1] + ending != reading):
        raise ValueError(f"expected unique kun alignment for {word}")
    return spans[0][1], spans[0][1] + ("." + ending if ending else "")


def select(conn, facts, xml, choices):
    preferred = {(word, reading): (str(entry), sense) for word, reading, entry, sense in choices}
    if len({word[0] for word, *_ in choices}) != len(choices):
        raise ValueError("duplicate non-Jōyō character")
    eligible = current_pairs(xml, preferred, with_locators=True, preferred_senses=preferred)
    if eligible != preferred:
        raise ValueError(f"unavailable non-Jōyō spelling, reading or sense: {sorted(preferred.keys() - eligible.keys())}")

    result = {}
    for i, row in enumerate(facts, 1):
        pair = row["surface"], row["reading"]
        if pair not in preferred:
            continue
        word, reading = pair
        c = word[0]
        if c in result or not 0 < (row["globalRank"] or 0) <= RANK_LIMIT:
            raise ValueError(f"expected one ranked fact for {word}")
        target, kun = aligned_kun(row)
        entry, sense = preferred[pair]
        ref, selector, revision = vocabulary.mnemonic_target(conn, c)
        item = dict(word=word, reading=reading, kunReading=kun, targetReading=target, readingOffset=0,
                    entryID=int(entry), sense=sense, globalRank=row["globalRank"], factRow=i,
                    reference=ref, selector=selector, textRevision=revision)
        vocabulary.check_nonjoyo(conn, c, item)
        result[c] = item
    if len(result) != len(choices):
        raise ValueError(f"missing non-Jōyō facts: {sorted({word for word, *_ in choices if word[0] not in result})}")
    return result


def load_inputs(facts, audit, reference_id=vocabulary.NONJOYO_JMDICT):
    registry = yamlio.load(Path(__file__).resolve().parents[1] / "sources/registry.yaml")
    refs = {item["id"]: item for item in registry["references"]}
    archive = facts.read_bytes()
    if hashlib.sha256(archive).hexdigest() != FACTS_SHA256:
        raise ValueError("normalized reading facts do not match the pinned archive")
    normalized = json.loads(gzip.decompress(archive))
    hashes = {name: refs[COMPOUND_SOURCE_REFERENCES[role]]["snapshotHash"] for name, role in FACT_INPUTS.items()}
    if normalized["sourceHashes"] != hashes:
        raise ValueError("normalized reading facts disagree with the registered input snapshots")
    xml, _ = load_lexical_audit(audit, refs[reference_id])
    return refs, normalized["pairs"], xml


def generate(conn, facts, audit):
    refs, pairs, xml = load_inputs(facts, audit)
    return {
        "sources": {ref: refs[ref]["snapshotHash"] for ref in vocabulary.NONJOYO_SOURCES},
        "normalizedFactsSHA256": FACTS_SHA256,
        "characters": select(conn, pairs, xml, CHOICES),
    }


def serialize(evidence):
    # Keep the asset within Reader's size limit, with one reviewable line per glyph.
    lines = [f'    "{c}": ' + json.dumps(row, ensure_ascii=False, separators=(",", ":"))
             for c, row in sorted(evidence["characters"].items())]
    return ('{\n  "sources": ' + json.dumps(evidence["sources"]) +
            ',\n  "normalizedFactsSHA256": "' + evidence["normalizedFactsSHA256"] +
            '",\n  "characters": {\n' + ",\n".join(lines) + '\n  }\n}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("learner", type=Path)
    parser.add_argument("facts", type=Path)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    uri = args.learner.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        print(serialize(generate(connection, args.facts, args.audit)))
