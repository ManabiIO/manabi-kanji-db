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

Qualification with `verify-learner --require-word-contexts` checks both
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
