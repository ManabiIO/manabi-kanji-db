# Recognizing words on priority cards

The December 27 review started with the 438 priority cards without aligned
examples in the [December 26 learner build](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-b190b45bfea8fb072d7537a674e9ad99179aa92b).
The ranked screen identified 179 cases needing a sense decision, 204 outside
the frequency cutoff, 14 lesson conflicts and 41 without a qualifying pair,
dictionary reading, modern sense or distinct span. These are reasons to
keep the existing aligned slot empty. The original lesson decisions stand.

## What a reader can show

* For 434 cards, display the whole word and a short English gloss. Keep
  the kana together. A word may use another sense or reading of the kanji.
  For instance 霜（しも）means frost. A component lesson for ソウ does
  not explain that reading.
* For 劉, the surname story and the historical name 劉邦（りゅうほう）
  have different locators in [Nipponica](https://kotobank.jp/word/%E5%8A%89%E9%82%A6-149785).
  The headword and opening identify Liu Bang. The credited family tree
  supplies evidence for the family name.
* For 啞, 瘦 and 眞, show the dictionary's spelling 唖然, 痩せる or 写真,
  respectively, under a heading such as “Look up this spelling”. The
  search-only keys occur in the same JMdict entries. Never present them
  as examples or silently replace the card's original scalar.

Read `usage_json` as an array of flags and keep any cautions visible.
`rare-spelling` and `old-spelling` qualify a written form. `rare-term`,
`dated`, `historical` and `formal-literary` qualify its sense.
`usually-kana` describes spelling preference. `special-reading` and
`ateji` warn against dividing a reading. Other tags identify an idiom,
company or organization. Absence of a flag is no frequency guarantee.
The current selection includes 86 usually-kana entries, 24 rare spellings
and eight older spellings. Categories overlap.

## Another spelling for the same word

Keep the rare or older form visible when it contains the character the
reader is learning. Use `word_context_spelling` alongside it. For example,
show “Also written 醤油” beside 醬油（しょうゆ）. The 27 rows with
`kind='spelling'` give another written form without a JMdict spelling
warning. The five rows with `kind='kana'` give the selected reading as a
written form, such as において for に於いて, when the sense explicitly
carries `usually-kana`. Keep that flag even when the alternative contains
kanji, as with 蝦 and 海老.

A spelling link makes no frequency comparison. Never apply it to a whole
character inventory. For instance 斃れる and 倒れる share the reading
たおれる in the cited sense of dying. In another context, 倒れる can simply
mean falling over.

## Evidence and review

Edit the literal's record in `data/coverage/word-contexts-*.yaml`.
The source reference resolves through `sources/registry.yaml`.
Use the precise spelling, complete reading, JMdict entry ID and one-based
sense. Do not add a target sound, stroke or component role to this table.
One record covers only one Japanese word sense. A new aligned example
replaces its recognition row to keep the two paths disjoint.

The author chooses a useful encounter with the character. A separate
reviewer checks the exact reading, sense, English gloss and restrictions.
The initial English batch used agent authors and agent reviewers. Rows
marked `project` use a JMdict gloss verbatim, with separate editorial
review. All JMdict selections and adaptations retain CC BY-SA 4.0.
The historical name is an original identification from a citation-only
reference. See the [source notice](../source-notices/VOCABULARY-EVIDENCE-NOTICE.md).

Run the source replay with the December 25 archive matching SHA-256
`65f686bf82c1345c2f39a13100a861e44f4a843648437e6035bc2b6b73134ce4`.

```sh
python -m scripts.audit_word_contexts /path/to/JMdict_e.gz
```

The replay checks the spelling, reading restrictions, sense restrictions,
display flags, direct gloss imports and any search aliases in the same
entry. It cannot decide whether an adapted English gloss is good teaching
material. Review the name in its separate cited passage. For an edit, use
`kanjidb.word_context.revision(literal, item)` for the exact reviewed
choice. After independent review update the date, rationale and approval
digest in `kanjidb/word_context.py`. The digest covers the ordered JSON
serialization of all reviewed rows, including the date. Inspect the
changed rows before accepting the new digest. Re-run the source replay.

For a spelling change, edit `data/coverage/word-spellings.yaml`. Bind
`contextRevision` to the reviewed word's revision and retain the exact
JMdict citation through that parent. The replay checks the alternate
against both reading and sense restrictions. It also checks these
restrictions on lookup keys. Obtain an independent review of the spelling
in this sense and update the rationale, reviewer and date. The spelling
approval digest covers the complete sorted JSON document using
`json.dumps(doc, ensure_ascii=False, sort_keys=True).encode()`. Review
the diff before accepting a new digest.

Qualification with `verify-learner --require-word-contexts --require-word-spellings` checks both
the table and the compressed cards. Exactly one path must cover each
requested scalar. `scripts.audit_priority_gaps` keeps its aligned reading
worklist and reports the extra counts under `contextCounts` and
`withoutEither`.

## Mnemonic comparison

For repeatable sampling, seed Python's Random with `int("6bd5237b", 16)`.
Draw ten from each sorted list of unaligned priority characters, Jōyō first.
The draw was 境逓阪幅舶曽罷潮袋汰 and 轡卯條媚昌朶峙榴芒嘯.
Eight WaniKani and three KanjiDamage lessons were publicly readable. The
seven Koohii study pages checked required sign-in. No community story text
was taken from those services.

[WaniKani’s 境](https://www.wanikani.com/kanji/%E5%A2%83) and
[KanjiDamage’s 境](https://www.kanjidamage.com/kanji/523-border-%E5%A2%83)
both use three smaller cues. Our reviewed structure binds two, soil and
end. This review kept the boundary at the end of the plowed soil. For 舶 the existing white liner beside a small boat already gives a
concrete size contrast. This review kept it. For 轡 the two independent
thread groups now hitch a toy car to the bit. These comparisons inform
editorial choices only. The source of each visual binding remains its
versioned Japanese structure.

## Follow-up story review

The next review covered 435 stories from the
[December 27 snapshot](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-e0cfac63b33423200457553c9808a81410840052).
Start with the 71 stories whose target reference does not begin with
`kanjidic2-`, plus 境, 逓, 榴 and 汰. Exclude these from the two requested
cohorts above. With Python's `random.Random(0xe0cfac63)`, draw 180 from
the remaining sorted Jōyō literals and then 180 from the remaining sorted
non-Jōyō literals. For the public comparison, reset the generator to that
seed and draw 12 from each sorted sample in the same order.

The draw was 覆渋償且郷兼千否可村謙萎 and 亮倶筐喋涜謗吊炙壕燭茫焉.
We could inspect 13 WaniKani lessons and ten KanjiDamage lessons. The
first three Koohii pages in each group required sign-in. The comparison
looked at which shapes authors chose to name and whether their cues could
be recalled as a scene. No outside story text entered the dataset. This
was an editorial comparison without learner retention measurements.

* [WaniKani](https://www.wanikani.com/kanji/%E6%B8%8B) and
  [KanjiDamage](https://www.kanjidamage.com/kanji/1649-bitter-flavor-%E6%B8%8B)
  both use a stop cue for 渋. Here, the drinker stops because astringent tea
  puckers their lips. Ice and water play different parts in that experience.
* For 償, [KanjiDamage](https://www.kanjidamage.com/kanji/1629-compensate-for-%E5%84%9F)
  also uses a person and a prize. [WaniKani](https://www.wanikani.com/kanji/%E5%84%9F)
  gives the person a more specific role. Our revision makes the prize
  something the person can offer to replace the meal they spoiled.
* [WaniKani's 兼](https://www.wanikani.com/kanji/%E5%85%BC) uses one
  visual cue. Our structure has two independent poles. They get different
  jobs during simultaneous tent pitching. In contrast, the two pieces of
  丁 around the mouth in 可 still stand for a single city block.

The review changed 158 scenes, including 81 Jōyō, 72 of the first
1,000 non-Jōyō and five others. A distinct agent reviewed each accepted
revision against its target sense and the existing occurrence bindings.
The edits preserve the target selectors and vocabulary examples. For
instance, the new birthmark story for 痣 has a patient show a birthmark
to a nurse during a visit for an illness. It avoids suggesting that an
illness caused the birthmark. The cork in 膣 supports an anatomical model.
It no longer represents a physical obstruction.
