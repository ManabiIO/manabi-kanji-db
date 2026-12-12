"""Reconstruct the word choices for existing mnemonic targets using pinned lexical evidence."""
import argparse
from collections import defaultdict
from contextlib import closing
import csv
import gzip
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile

from kanjidb import joyo_main_table, learner_vocabulary
from scripts.build_card_vocabulary import (INPUTS, check_sources, compound_candidates, kun_candidates,
                                           reading_offset)
from scripts.build_compound_reading_usage import current_pairs, RANK_LIMIT


# Choose by the story's sense. These words do not add a reading to the character.
# A specific entry and sense must independently pass all lexical checks.
MATCHES = {
    "上": ("上", "うえ", "1352130", 1),
    "下": ("下", "した", "1184140", 1),
    "久": ("久しい", "ひさしい", "1227340", 1),
    "乏": ("乏しい", "とぼしい", "1584130", 1),
    "亀": ("亀", "かめ", "1224260", 1),
    "了": ("完了", "かんりょう", "1211630", 1),
    "交": ("交わる", "まじわる", "1271700", 2),
    "保": ("保護", "ほご", "1513530", 1),
    "値": ("値段", "ねだん", "1600160", 1),
    "光": ("光", "ひかり", "1272780", 1),
    "兵": ("兵隊", "へいたい", "1506590", 2),
    "写": ("写す", "うつす", "1588320", 1),
    "凝": ("凝固", "ぎょうこ", "1239120", 1),
    "利": ("利益", "りえき", "1549470", 1),
    "劣": ("劣る", "おとる", "1558400", 1),
    "勤": ("勤勉", "きんべん", "1241060", 1),
    "匹": ("数匹", "すうひき", "1373240", 1),
    "区": ("地区", "ちく", "1421020", 1),
    "医": ("名医", "めいい", "1531370", 1),
    "午": ("正午", "しょうご", "1377080", 1),
    "半": ("半分", "はんぶん", "1479890", 1),
    "占": ("占拠", "せんきょ", "1389480", 1),
    "却": ("退却", "たいきゃく", "1411360", 1),
    "原": ("野原", "のはら", "1537360", 1),
    "参": ("参加", "さんか", "1302090", 1),
    "収": ("収入", "しゅうにゅう", "1330790", 1),
    "可": ("許可", "きょか", "1232880", 1),
    "吉": ("大吉", "だいきち", "1623500", 1),
    "呪": ("呪文", "じゅもん", "1330160", 1),
    "喪": ("喪", "も", "1399250", 1),
    "壮": ("壮健", "そうけん", "1399370", 1),
    "奨": ("奨励", "しょうれい", "1347550", 1),
    "委": ("委ねる", "ゆだねる", "1156090", 1),
    "威": ("威圧", "いあつ", "1156210", 1),
    "孤": ("孤児", "こじ", "1266810", 1),
    "宝": ("宝", "たから", "1516160", 1),
    "容": ("容器", "ようき", "1545370", 1),
    "宿": ("宿", "やど", "1337190", 1),
    "寿": ("長寿", "ちょうじゅ", "1430020", 1),
    "専": ("専門", "せんもん", "1389880", 1),
    "屋": ("花屋", "はなや", "1194560", 1),
    "崇": ("崇拝", "すうはい", "1372870", 1),
    "巡": ("巡回", "じゅんかい", "1342070", 1),
    "差": ("差異", "さい", "1291340", 1),
    "帝": ("皇帝", "こうてい", "1280490", 1),
    "帯": ("帯", "おび", "1410410", 1),
    "常": ("常", "つね", "2020520", 1),
    "干": ("干す", "ほす", "1603510", 1),
    "弁": ("雄弁", "ゆうべん", "1542560", 1),
    "式": ("式典", "しきてん", "1319100", 1),
    "志": ("志", "こころざし", "1309050", 1),
    "念": ("念願", "ねんがん", "1469390", 1),
    "悔": ("後悔", "こうかい", "1269510", 1),
    "患": ("患う", "わずらう", "1212200", 1),
    "慮": ("考慮", "こうりょ", "1281170", 1),
    "戒": ("戒律", "かいりつ", "1200700", 1),
    "提": ("提げる", "さげる", "1436310", 1),
    "損": ("破損", "はそん", "1471380", 1),
    "敗": ("敗れる", "やぶれる", "1472510", 1),
    "数": ("数", "かず", "1580820", 1),
    "料": ("料金", "りょうきん", "1554280", 1),
    "斜": ("斜め", "ななめ", "1322400", 1),
    "更": ("更新", "こうしん", "1279370", 1),
    "有": ("所有", "しょゆう", "1343390", 1),
    "期": ("期間", "きかん", "1220550", 1),
    "材": ("材木", "ざいもく", "1296660", 1),
    "束": ("花束", "はなたば", "1194790", 1),
    "栄": ("栄える", "さかえる", "1173860", 1),
    "楽": ("音楽", "おんがく", "1183720", 1),
    "権": ("権威", "けんい", "1258090", 1),
    "歓": ("歓声", "かんせい", "1213000", 1),
    "汚": ("汚す", "よごす", "1178960", 1),
    "池": ("池", "いけ", "1421700", 1),
    "法": ("法律", "ほうりつ", "1517480", 1),
    "源": ("源", "みなもと", "1263360", 1),
    "準": ("基準", "きじゅん", "1591210", 1),
    "滞": ("滞る", "とどこおる", "1410920", 1),
    "漆": ("漆", "うるし", "1320520", 1),
    "漠": ("砂漠", "さばく", "1593800", 1),
    "潜": ("潜水", "せんすい", "1391330", 1),
    "灰": ("灰", "はい", "1201860", 1),
    "照": ("照らす", "てらす", "1350840", 1),
    "独": ("単独", "たんどく", "1417780", 1),
    "率": ("比率", "ひりつ", "1483680", 1),
    "球": ("球", "たま", "1240530", 1),
    "由": ("経由", "けいゆ", "1251670", 1),
    "画": ("画家", "がか", "1197120", 1),
    "略": ("略称", "りゃくしょう", "1552030", 1),
    "的": ("的", "まと", "1437270", 1),
    "砕": ("砕く", "くだく", "1295170", 1),
    "範": ("模範", "もはん", "1533690", 1),
    "粘": ("粘る", "ねばる", "1469700", 1),
    "紋": ("紋章", "もんしょう", "1536120", 1),
    "統": ("統べる", "すべる", "1449660", 1),
    "練": ("練習", "れんしゅう", "1559160", 1),
    "縦": ("縦", "たて", "1335640", 1),
    "翻": ("翻す", "ひるがえす", "1523340", 1),
    "臓": ("内臓", "ないぞう", "1458740", 1),
    "臣": ("臣下", "しんか", "1364990", 1),
    "興": ("余興", "よきょう", "1544040", 1),
    "艶": ("艶", "つや", "1177680", 1),
    "苦": ("苦い", "にがい", "1244310", 1),
    "葬": ("葬る", "ほうむる", "1402130", 1),
    "蒸": ("蒸気", "じょうき", "1356930", 1),
    "藤": ("藤", "ふじ", "1449910", 1),
    "行": ("旅行", "りょこう", "1553170", 1),
    "衝": ("衝突", "しょうとつ", "1351560", 1),
    "衰": ("衰える", "おとろえる", "1372430", 1),
    "裂": ("裂ける", "さける", "1558610", 1),
    "複": ("重複", "ちょうふく", "1579980", 1),
    "覇": ("覇者", "はしゃ", "1470960", 2),
    "親": ("親", "おや", "1365040", 1),
    "諸": ("諸国", "しょこく", "1344270", 1),
    "豆": ("豆", "まめ", "1450030", 1),
    "費": ("費用", "ひよう", "1484620", 1),
    "退": ("退く", "しりぞく", "1595084", 1),
    "週": ("毎週", "まいしゅう", "1524690", 1),
    "部": ("部分", "ぶぶん", "1499490", 1),
    "都": ("都会", "とかい", "1444970", 1),
    "酸": ("酸味", "さんみ", "1304390", 1),
    "量": ("量る", "はかる", "1600650", 1),
    "鉛": ("鉛", "なまり", "1178500", 1),
    "錠": ("錠前", "じょうまえ", "1357130", 1),
    "鎖": ("鎖", "くさり", "1291730", 1),
    "鎮": ("鎮める", "しずめる", "1594280", 1),
    "陥": ("陥没", "かんぼつ", "1216140", 1),
    "険": ("険しい", "けわしい", "1260530", 1),
    "静": ("静まる", "しずまる", "1594270", 1),
    "面": ("面", "おもて", "1584680", 3),
    "順": ("順序", "じゅんじょ", "1342340", 1),
    "領": ("領土", "りょうど", "1554790", 1),
    "鳴": ("鳴く", "なく", "1532870", 1),
    "麻": ("麻", "あさ", "1524290", 2),
    "黄": ("黄", "き", "1181760", 1),
    "鼓": ("太鼓", "たいこ", "1408280", 1),
}


# These two-kanji words fill empty slots. Keep them separate so regeneration
# cannot silently turn an addition into a replacement (or vice versa).
ADDITIONS = {
    "京": ("上京", "じょうきょう", "1352980", 1),
    "仁": ("仁義", "じんぎ", "1369670", 1),
    "仙": ("仙人", "せんにん", "1387170", 1),
    "併": ("併合", "へいごう", "1506110", 1),
    "侶": ("伴侶", "はんりょ", "1478430", 1),
    "倹": ("倹約", "けんやく", "1256010", 1),
    "債": ("負債", "ふさい", "1498080", 1),
    "億": ("一億", "いちおく", "1161190", 1),
    "党": ("政党", "せいとう", "1376060", 1),
    "典": ("式典", "しきてん", "1319100", 1),
    "凸": ("凹凸", "おうとつ", "1179280", 1),
    "凹": ("凹凸", "おうとつ", "1179280", 1),
    "剣": ("刀剣", "とうけん", "1446490", 1),
    "勲": ("勲章", "くんしょう", "1247240", 1),
    "千": ("千円", "せんえん", "1388780", 1),
    "呈": ("贈呈", "ぞうてい", "1403570", 1),
    "哲": ("哲学", "てつがく", "1437610", 1),
    "善": ("善悪", "ぜんあく", "1394300", 1),
    "囚": ("囚人", "しゅうじん", "1330470", 1),
    "圏": ("圏外", "けんがい", "1257090", 1),
    "垣": ("垣根", "かきね", "1204800", 1),
    "堆": ("堆積", "たいせき", "1409780", 1),
    "墾": ("開墾", "かいこん", "1202690", 1),
    "壌": ("土壌", "どじょう", "1445380", 1),
    "姻": ("婚姻", "こんいん", "1289650", 1),
    "媒": ("媒介", "ばいかい", "1473380", 1),
    "孔": ("鼻孔", "びこう", "1486960", 1),
    "孝": ("孝行", "こうこう", "1277880", 1),
    "尺": ("尺度", "しゃくど", "1324130", 1),
    "層": ("高層", "こうそう", "1283690", 1),
    "岐": ("岐路", "きろ", "1219840", 1),
    "崖": ("断崖", "だんがい", "1419580", 1),
    "庁": ("庁舎", "ちょうしゃ", "1427600", 1),
    "庸": ("凡庸", "ぼんよう", "1523660", 1),
    "廷": ("宮廷", "きゅうてい", "1228460", 1),
    "悦": ("喜悦", "きえつ", "1218780", 1),
    "惰": ("怠惰", "たいだ", "1410730", 1),
    "捗": ("進捗", "しんちょく", "1366140", 1),
    "斑": ("斑点", "はんてん", "1481340", 1),
    "斥": ("排斥", "はいせき", "1472400", 1),
    "旬": ("上旬", "じょうじゅん", "1353410", 1),
    "朗": ("朗読", "ろうどく", "1560730", 1),
    "枚": ("枚数", "まいすう", "1524630", 1),
    "某": ("某所", "ぼうしょ", "1519730", 1),
    "栽": ("栽培", "さいばい", "1294910", 1),
    "樹": ("樹木", "じゅもく", "1330400", 1),
    "毒": ("毒薬", "どくやく", "1455640", 1),
    "氏": ("氏名", "しめい", "1311060", 1),
    "氾": ("氾濫", "はんらん", "1481420", 1),
    "沃": ("肥沃", "ひよく", "1615430", 1),
    "渓": ("渓流", "けいりゅう", "1250960", 1),
    "滋": ("滋養", "じよう", "1316800", 1),
    "漁": ("漁師", "りょうし", "1233010", 1),
    "爽": ("爽快", "そうかい", "1399530", 1),
    "牧": ("牧場", "ぼくじょう", "1584250", 1),
    "猟": ("狩猟", "しゅりょう", "1328760", 1),
    "班": ("班長", "はんちょう", "1481650", 1),
    "疫": ("疫病", "えきびょう", "1576550", 1),
    "痢": ("下痢", "げり", "1186540", 1),
    "県": ("県立", "けんりつ", "1258940", 1),
    "矯": ("矯正", "きょうせい", "1237800", 1),
    "碁": ("囲碁", "いご", "1155990", 1),
    "磁": ("磁気", "じき", "1316990", 1),
    "礁": ("岩礁", "がんしょう", "1217350", 1),
    "祉": ("福祉", "ふくし", "1501060", 1),
    "禅": ("座禅", "ざぜん", "1291910", 1),
    "秒": ("秒針", "びょうしん", "1490440", 1),
    "穀": ("穀物", "こくもつ", "1287280", 1),
    "童": ("児童", "じどう", "1315060", 1),
    "箋": ("便箋", "びんせん", "1512640", 1),
    "累": ("累計", "るいけい", "1555970", 1),
    "紺": ("濃紺", "のうこん", "1469920", 1),
    "緻": ("緻密", "ちみつ", "1570520", 1),
    "翌": ("翌年", "よくねん", "1547520", 1),
    "肺": ("肺炎", "はいえん", "1472880", 1),
    "胃": ("胃腸", "いちょう", "1158610", 1),
    "腎": ("腎臓", "じんぞう", "1370110", 1),
    "腸": ("胃腸", "いちょう", "1158610", 1),
    "華": ("華美", "かび", "1195610", 1),
    "藍": ("藍色", "あいいろ", "1549410", 1),
    "融": ("融解", "ゆうかい", "1542580", 1),
    "訃": ("訃報", "ふほう", "1572550", 1),
    "訟": ("訴訟", "そしょう", "1397740", 1),
    "謁": ("拝謁", "はいえつ", "1472240", 1),
    "賀": ("祝賀", "しゅくが", "1337410", 1),
    "賂": ("賄賂", "わいろ", "1562520", 1),
    "賃": ("運賃", "うんちん", "1172820", 1),
    "賓": ("来賓", "らいひん", "1548230", 1),
    "賠": ("賠償", "ばいしょう", "1474110", 1),
    "赦": ("恩赦", "おんしゃ", "1183180", 1),
    "農": ("農業", "のうぎょう", "1470660", 1),
    "遵": ("遵守", "じゅんしゅ", "1342180", 1),
    "遷": ("変遷", "へんせん", "1511260", 1),
    "邸": ("邸宅", "ていたく", "1436820", 1),
    "郵": ("郵便", "ゆうびん", "1605680", 1),
    "郷": ("郷里", "きょうり", "1238540", 1),
    "酎": ("焼酎", "しょうちゅう", "1350670", 1),
    "鋳": ("鋳造", "ちゅうぞう", "1426860", 1),
    "陳": ("陳列", "ちんれつ", "1432210", 1),
    "陶": ("陶器", "とうき", "1450610", 1),
    "陸": ("陸地", "りくち", "1644320", 1),
    "随": ("追随", "ついずい", "1432550", 1),
    "韓": ("韓国", "かんこく", "1216170", 1),
    "髄": ("骨髄", "こつずい", "1288610", 1),
    "麺": ("麺類", "めんるい", "1533620", 1),
}


def generate(conn, directory):
    joyo_main_table.verify_projection(conn)
    hashes = check_sources(conn, directory)
    base = Path(__file__).resolve().parents[1] / "data/learner"
    prior = learner_vocabulary.combined(
        conn, *((base / name).read_bytes() for name in learner_vocabulary.ALL_ASSETS))
    if MATCHES.keys() & ADDITIONS.keys() or prior.keys() & ADDITIONS.keys():
        raise ValueError("mnemonic addition conflicts with existing vocabulary")
    selections = MATCHES | ADDITIONS
    pairs = {}
    for word, reading, entry, sense in selections.values():
        if pairs.setdefault((word, reading), (entry, sense)) != (entry, sense):
            raise ValueError(f"conflicting senses for shared word {word}")
    with gzip.open(directory / INPUTS["compound-jmdict-permitted-pairs"]) as xml:
        eligible = current_pairs(xml, pairs, with_locators=True, preferred_senses=pairs)
    if eligible != pairs:
        raise ValueError(f"unavailable JMdict sense for {sorted(pairs.keys() - eligible.keys())}")

    ranks = defaultdict(list)
    with (directory / INPUTS["compound-jiten-global-ranks"]).open(encoding="utf-8-sig", newline="") as stream:
        for item in csv.DictReader(stream):
            pair = item["Word"], item["Form"]
            if pair in pairs and 0 < int(item["Rank"]) <= RANK_LIMIT:
                ranks[pair].append(int(item["Rank"]))
    rows = defaultdict(list)
    with ZipFile(directory / INPUTS["compound-furigana-alignments"]) as archive:
        for i, row in enumerate(json.loads(archive.read("JmdictFurigana.json").decode("utf-8-sig")), 1):
            pair = row["text"], row["reading"]
            if pair in pairs:
                rows[pair].append((i, row))

    compound = set(compound_candidates(conn, set()))
    kun = set(kun_candidates(conn, set())) | set(kun_candidates(conn, set(), standalone=True))
    result = {}
    for c, (word, reading, entry, sense) in sorted(selections.items()):
        pair = word, reading
        choices = [x for x in compound | kun if x[:3] == (c, word, reading)]
        if (c in MATCHES and c not in prior) or len(choices) != 1 or len(rows[pair]) != 1 or not ranks[pair]:
            raise ValueError(f"missing or ambiguous evidence for {c} in {word}")
        choice, = choices
        rt = choice[3]
        (i, row), = rows[pair]
        offset = reading_offset(row, c, rt)
        if offset is None:
            raise ValueError(f"unaligned reading for {c} in {word}")
        item = dict(word=word, reading=reading, targetReading=rt, readingOffset=offset, furiganaRow=i,
                    entryID=int(entry), sense=sense, globalRank=min(ranks[pair]))
        if choice in compound:
            spans = row["furigana"]
            if len(spans) != 2 or any(not x.get("rt") for x in spans):
                raise ValueError(f"expected two separate readings for {word}")
            item["compoundReadings"] = [x["rt"] for x in spans]
        else:
            item["kunReading"] = rt if word == c else rt + "." + word[1:]
        if c in ADDITIONS and choice not in compound:
            raise ValueError(f"expected an attested compound for {c}")
        reference, selector, revision = learner_vocabulary.mnemonic_target(conn, c)
        previous = [prior[c]["word"], prior[c]["reading"]] if c in MATCHES else None
        result[c] = dict(previous=previous, reference=reference, selector=selector,
                         textRevision=revision, example=item)
    return {"sources": hashes, "characters": result}


def serialize(evidence):
    """Keep each character on one line for review within the learner asset size limit."""
    sources = json.dumps(evidence["sources"], ensure_ascii=False)
    rows = ",\n".join(
        f'    {json.dumps(c, ensure_ascii=False)}: {json.dumps(row, ensure_ascii=False)}'
        for c, row in sorted(evidence["characters"].items())
    )
    return '{\n  "sources": ' + sources + ',\n  "characters": {\n' + rows + '\n  }\n}'


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as conn:
        print(serialize(generate(conn, args.directory)))
