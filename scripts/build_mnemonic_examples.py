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
    "亀": ("亀", "かめ", "1224260", 1),
    "交": ("交わる", "まじわる", "1271700", 2),
    "保": ("保護", "ほご", "1513530", 1),
    "値": ("値段", "ねだん", "1600160", 1),
    "写": ("写す", "うつす", "1588320", 1),
    "利": ("利益", "りえき", "1549470", 1),
    "劣": ("劣る", "おとる", "1558400", 1),
    "勤": ("勤勉", "きんべん", "1241060", 1),
    "匹": ("数匹", "すうひき", "1373240", 1),
    "区": ("地区", "ちく", "1421020", 1),
    "午": ("正午", "しょうご", "1377080", 1),
    "半": ("半分", "はんぶん", "1479890", 1),
    "却": ("退却", "たいきゃく", "1411360", 1),
    "原": ("野原", "のはら", "1537360", 1),
    "参": ("参加", "さんか", "1302090", 1),
    "収": ("収入", "しゅうにゅう", "1330790", 1),
    "可": ("許可", "きょか", "1232880", 1),
    "吉": ("大吉", "だいきち", "1623500", 1),
    "呪": ("呪文", "じゅもん", "1330160", 1),
    "喪": ("喪", "も", "1399250", 1),
    "委": ("委ねる", "ゆだねる", "1156090", 1),
    "孤": ("孤児", "こじ", "1266810", 1),
    "宝": ("宝", "たから", "1516160", 1),
    "容": ("容器", "ようき", "1545370", 1),
    "宿": ("宿", "やど", "1337190", 1),
    "寿": ("長寿", "ちょうじゅ", "1430020", 1),
    "専": ("専門", "せんもん", "1389880", 1),
    "屋": ("花屋", "はなや", "1194560", 1),
    "崇": ("崇拝", "すうはい", "1372870", 1),
    "差": ("差異", "さい", "1291340", 1),
    "帝": ("皇帝", "こうてい", "1280490", 1),
    "帯": ("帯", "おび", "1410410", 1),
    "干": ("干す", "ほす", "1603510", 1),
    "弁": ("雄弁", "ゆうべん", "1542560", 1),
    "式": ("式典", "しきてん", "1319100", 1),
    "念": ("念願", "ねんがん", "1469390", 1),
    "悔": ("後悔", "こうかい", "1269510", 1),
    "慮": ("考慮", "こうりょ", "1281170", 1),
    "戒": ("戒律", "かいりつ", "1200700", 1),
    "提": ("提げる", "さげる", "1436310", 1),
    "敗": ("敗れる", "やぶれる", "1472510", 1),
    "料": ("料金", "りょうきん", "1554280", 1),
    "更": ("更新", "こうしん", "1279370", 1),
    "有": ("所有", "しょゆう", "1343390", 1),
    "期": ("期間", "きかん", "1220550", 1),
    "材": ("材木", "ざいもく", "1296660", 1),
    "束": ("花束", "はなたば", "1194790", 1),
    "栄": ("栄える", "さかえる", "1173860", 1),
    "楽": ("音楽", "おんがく", "1183720", 1),
    "権": ("権威", "けんい", "1258090", 1),
    "池": ("池", "いけ", "1421700", 1),
    "法": ("法律", "ほうりつ", "1517480", 1),
    "源": ("源", "みなもと", "1263360", 1),
    "滞": ("滞る", "とどこおる", "1410920", 1),
    "漆": ("漆", "うるし", "1320520", 1),
    "漠": ("砂漠", "さばく", "1593800", 1),
    "潜": ("潜水", "せんすい", "1391330", 1),
    "灰": ("灰", "はい", "1201860", 1),
    "照": ("照らす", "てらす", "1350840", 1),
    "率": ("比率", "ひりつ", "1483680", 1),
    "球": ("球", "たま", "1240530", 1),
    "由": ("経由", "けいゆ", "1251670", 1),
    "略": ("略称", "りゃくしょう", "1552030", 1),
    "的": ("的", "まと", "1437270", 1),
    "紋": ("紋章", "もんしょう", "1536120", 1),
    "練": ("練習", "れんしゅう", "1559160", 1),
    "縦": ("縦", "たて", "1335640", 1),
    "臣": ("臣下", "しんか", "1364990", 1),
    "苦": ("苦い", "にがい", "1244310", 1),
    "藤": ("藤", "ふじ", "1449910", 1),
    "衝": ("衝突", "しょうとつ", "1351560", 1),
    "親": ("親", "おや", "1365040", 1),
    "豆": ("豆", "まめ", "1450030", 1),
    "費": ("費用", "ひよう", "1484620", 1),
    "退": ("退く", "しりぞく", "1595084", 1),
    "都": ("都会", "とかい", "1444970", 1),
    "量": ("量る", "はかる", "1600650", 1),
    "鉛": ("鉛", "なまり", "1178500", 1),
    "錠": ("錠前", "じょうまえ", "1357130", 1),
    "鎖": ("鎖", "くさり", "1291730", 1),
    "陥": ("陥没", "かんぼつ", "1216140", 1),
    "領": ("領土", "りょうど", "1554790", 1),
    "麻": ("麻", "あさ", "1524290", 2),
    "黄": ("黄", "き", "1181760", 1),
    "鼓": ("太鼓", "たいこ", "1408280", 1),
}


def generate(conn, directory):
    joyo_main_table.verify_projection(conn)
    hashes = check_sources(conn, directory)
    base = Path(__file__).resolve().parents[1] / "data/learner"
    prior = learner_vocabulary.combined(
        conn, *((base / name).read_bytes() for name in learner_vocabulary.ALL_ASSETS))
    pairs = {(w, k): (entry, sense) for w, k, entry, sense in MATCHES.values()}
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
    for c, (word, reading, entry, sense) in sorted(MATCHES.items()):
        pair = word, reading
        choices = [x for x in compound | kun if x[:3] == (c, word, reading)]
        if c not in prior or len(choices) != 1 or len(rows[pair]) != 1 or not ranks[pair]:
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
        reference, selector = learner_vocabulary.mnemonic_target(conn, c)
        result[c] = dict(previous=[prior[c]["word"], prior[c]["reading"]],
                         reference=reference, selector=selector, example=item)
    return {"sources": hashes, "characters": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as conn:
        print(json.dumps(generate(conn, args.directory), ensure_ascii=False, indent=2))
