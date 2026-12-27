# ManabiIO Kanji DB

Manabi Kanji DB builds an offline kanji dictionary for Manabi Reader and a
separate SQLite edition for research and editing. Both use exact Unicode
scalar identities, including compatibility characters.

## Build the Reader dictionary

From a checkout with Python 3.11 or later and the dependencies in
`requirements.txt`, run:

```sh
python -m kanjidb fetch-learner-inputs --cache ~/.cache/manabi-kanji
python -m kanjidb build-learner --cache ~/.cache/manabi-kanji --output dist/manabi-kanji.sqlite
```

The first command verifies the checked-in KANJIDIC2 XML and content-addressed
Reader explainer, then caches the pinned KanjiVG source. The second command runs
offline and prints the completed file's SHA-256. These exact dictionary inputs
are retained in this repository because the official KANJIDIC2 download changes
daily and the versioned Reader archive is not reliably downloadable. The
resulting SQLite is self-contained.

`radicalForms` indexes all 214 classical families using Unicode's pinned
CJKRadicals crosswalk. Each family includes its canonical Japanese glyph and
any separately sourced display variants. Up to three example characters are
selected by their exact KANJIDIC2 classical-radical assignment, preferring
ranked or graded records; these are family lookups, not claims that the radical
is a semantic component in every example. Written-form pairs such as 竜/龍
remain in their own classical families.

Open the file read-only. Verify the release SHA-256 and check
`PRAGMA application_id` (`0x4D4B4442`) and `PRAGMA user_version` (1).
Look up a Unicode scalar in `kanjidic_glyph` and inflate its raw DEFLATE
payload to `decoded_size` bytes of UTF-8 JSON. It includes the grouped
multilingual KANJIDIC2 entry and separately named Japanese reading-display
overrides. `kanjidic_reading` indexes onyomi, kunyomi and name readings for reverse lookup. The original
four-level JLPT number is preserved.

For drawings and explanations, join `explainer_glyph.block_id` to
`explainer_block.id`, inflate one block and read the JSON byte range starting
at `byte_offset` for `byte_length` bytes. Some dictionary entries have no
verified drawing. The geometry contains each displayed part's exact occurrence
and strokes. `component_membership` indexes visible forms and separately
indexes canonical components by their attested role. `form` is the drawn shape;
`canonical` preserves a reviewed component identity when it differs, such as 月
as 肉 in 胴 and 腸. A moon-shaped occurrence remains indexed as 月. Query the
canonical identity and role without losing the displayed form:

```sql
SELECT char(scalar) AS character, form, group_id
FROM component_membership
WHERE canonical = '肉' AND role = 'Meaning'
ORDER BY scalar;
```

Approved fictional
stories with matching source occurrences appear in the optional `memoryAid`
field. Media previously packaged in Reader keep their individual source,
attribution and qualification. An asset's presence in the research catalogue
does not add it to the learner dictionary.

The `asset` table contains the font, exportable notices and provenance.
`manifest.json` there identifies the content generation and input hashes.
The SHA-256 of the finished SQLite is the download checksum. The Reader
migration's `Scripts/install_learner_database.py` takes the SQLite as a local
file and generates a pin with a SHA-256 in the download filename. Pass the
GitHub release's `releases/download/snapshot-<commit>/` URL as `--base-url`
when using that release as the download host. After installing, run this from
the database checkout with the path Reader will open and the checksum from
that revision's `learner-checksum.txt`.

```sh
python -m kanjidb verify-learner /path/to/installed/manabi-kanji.sqlite --sha256 "$expected_sha256" \
  --require-current-history-ids --require-visual-names \
  --require-official-joyo-examples --require-historical-references --require-historical-catalogue \
  --require-priority-cohort --require-japanese-structure
```

The verifier opens that file read-only, checks SQLite integrity, and confirms
that all 214 radical families have consistent display records and examples,
the 川 historical drawing is present, and metadata citations resolve within the
database. It also decodes every dictionary and explainer record, checks their
indexes against the manifest and compressed payloads, and compares the component
membership index with the actual cards. For each English memory aid the verifier
checks the approved fictional text, its target citation, and the drawing's
exact groups, forms and stroke IDs. It reports both displayed and unmapped
stories. A missing or outdated scene on a matching drawing fails verification.
For snapshots with `meaningFamilyPreviews` and `soundFamilyPreviews` counts,
the verifier reconstructs reverse family membership and compares every preview
with the receiving card, including the dictionary on-reading for sound clues.
Older snapshots without those counts retain their previous verification scope.
Qualify the standalone SQLite without adjacent SQLite journal, WAL, or shared-memory files. The current-projection
flags require these new layers. When qualifying an older snapshot, use the
checksum from its own release and omit the current-projection flags.

The radical display head is the first form in both metadata views.
When the Japanese display glyph differs from the Unicode radical identity,
`canonicalGlyph` carries that identity, as in 川/巛 and 青/靑.

### Japanese character structure

The `japanese_structure` table records BabelStone IDS data with an explicit
Japanese source flag, matched to the exact KANJIDIC2 scalar. It describes
written layout, not component meaning, sound, stroke order, or history. Exact
encoded operands and their paths can be queried separately:

```sql
SELECT char(scalar) AS character, status, ids, source_flags, source_line,
       source_field, reference_id
FROM japanese_structure
WHERE scalar = unicode('巽');

SELECT char(scalar) AS character, position_path
FROM japanese_ids_component
WHERE component_scalar = unicode('己')
ORDER BY scalar, position_path;
```

The source-specific waiver and upstream lineage are recorded in
[`JAPANESE-STRUCTURE-NOTICE.md`](source-notices/JAPANESE-STRUCTURE-NOTICE.md).

### Editorial priority cohort

The learner indexes all 2,136 Jōyō characters and the 1,500 most frequent
non-Jōyō characters in the pinned Jiten kanji ranking. It intersects Jiten's
Japanese media corpus with exact KANJIDIC2 scalars, excludes grades 1–6 and 8
from the non-Jōyō selection, and breaks rank ties by Unicode scalar.
KANJIDIC2's newspaper frequency ranking covers 464 entries outside Jōyō.
The Jiten snapshot provides the broader coverage needed for this selection.
The two frequency ranks remain in separate columns.

Positions 1–1,000 retain the previous edition’s selection. The next 500
run from 畠 (Jiten rank 3,110) to 榮 (3,648). Each of the 3,636 characters
must have its own explainer glyph and at least one Japanese on or kun
reading. A name reading alone cannot satisfy that check. The rank is a
measure of occurrence in the corpus, including names and quotations.
It does not imply that every character is usual in modern Japanese prose.

KanjiVG supplies the forms of 鹼, 潑, 囊 and 俠 directly. For 你, 吧 and
﨑, the [drawing manifest](sources/kanjivg-priority-variants/manifest.json)
identifies Manabi adaptations of KanjiVG parts. We checked the arrangements
against Japanese IDS and the stroke counts against KANJIDIC2. For example,
﨑 has 山 next to 竒. Substituting the eleven-stroke 崎 would erase a
distinction in names.

```sql
SELECT char(p.scalar) AS character, p.cohort, p.cohort_position,
       p.kanjidic_grade, p.kanjidic_frequency_rank, p.jiten_rank,
       p.jiten_source_line, r.url, r.snapshot_hash
FROM learner_priority_character p
JOIN reference r ON r.id = p.jiten_reference_id
WHERE p.cohort = 'frequent-non-joyo'
ORDER BY p.cohort_position;
```

```sh
python scripts/audit_component_coverage.py --learner --priority-cohort dist/manabi-kanji.sqlite
```

Add `--summary-only` for totals. The `priority` total is the sum of `joyo` and
`frequent-non-joyo`. Each row gives membership, corpus rank and source
location, available evidence, and missing audit features. Sound-family previews
also consider priority characters without a newspaper rank when an example
matches the word, pronunciation, character position and aligned reading and
has a positive word rank. This brings examples such as 曖昧 and 覚醒 into
the families for 愛 and 星.

For meaning links, a newspaper-ranked peer keeps precedence. If none qualifies,
a priority peer can supply the example when the exact Japanese group and all
its strokes match a single unchanged component with a meaning role. Its label
must match the plain gloss in the supported, revision-pinned formation evidence
for that character. For example, 卵 now links to the egg component in 孵.
The clue describes that component. The whole character means “hatch” or “incubate.”

Membership marks the editorial target. Approval-backed history requires an exact English
origin claim on the card. Approval-backed mnemonics require displayed text
that matches an approved fictional story. An IDS structure or historical
form reference can be available while either kind of text is still missing.

[Frequency data and attribution](source-notices/JITEN-KANJI-FREQUENCY-NOTICE.md)

### Inspecting learner coverage

Run `python scripts/audit_component_coverage.py --learner dist/manabi-kanji.sqlite`
to print a JSON report for Jōyō characters ordered by KANJIDIC2 frequency.
Each entry gives its grade and the packaged evidence for meaning clues, useful
sound clues, whole-character lessons and fictional memory aids. It also reports
reviewed histories, historical lessons, family previews and changed-form labels.
For example, 中 can point to 忠 as a sound-family peer, and 国 can explain
the replacement of 或 even when neither card has a meaning clue. The summary
counts each character once per feature and lists how many have none of the
reported features. Formation
review reasons identify cases that need a source or an exact Japanese occurrence.

In the all-dictionary audit, each card’s `displayedOriginClaims` lists approved English origin claim IDs whose text appears on that character’s picture, formation, or history lesson. The cohort count includes each character once. A dedicated history entry also has to identify the matching claim. Historical image references are counted separately.

In `written_form_pair`, `official_status = 'joyo-listed-print-form'` means the
main table places this exact pair together in the character column.
`official_page` gives the physical PDF page and `official_reference_id` links
to the government source. Section 6 of the table's instructions describes
the parenthesized character as a historical print form. Each pair retains
its original Wiktionary intake citation. Other pairs remain unverified.
The transcription in `data/joyo-printed-form-pairs.tsv` preserves exact
Unicode scalars, including compatibility characters.

Meaning, sound and picture families use canonical component identities. The
Meaning reverse lookup for the positional person radical 亻 also lists cards
whose person component is drawn as 亻 and identified as 人. Use
`component_membership.form` or the drawing’s `visibleRelated` field to find
glyphs that share a visible shape.

The `--all-dictionary --summary-only` options on the learner audit count all exact
KANJIDIC2 scalars. The report includes the jōyō and outside-jōyō totals and
individual grade cohorts. The overlapping `frequency-top-100` and
`frequency-top-500` cohorts use the KANJIDIC2 newspaper frequency rank. They
show how often explanations cover frequently encountered characters, including
ranked entries outside jōyō. Entries without a rank still count in their grade
and dictionary totals. The report counts each character once per feature. Features
can overlap. Drawings outside the dictionary are counted separately. A card
vocabulary example, a reading example with an approved aligned citation,
and a third-column official Jōyō example have separate counts. The audit
counts the TE00039 references, the additional seal-script catalogue references,
and their union, each by exact dictionary scalar. All three include entries
without drawings or explainer cards. Historical art in radical metadata stays
separate from these per-character counts.

To find all dictionary members of a classical radical family, including entries
without drawings, query `kanjidic_classical_radical` by `radical_number`.
For example, `SELECT char(scalar) FROM kanjidic_classical_radical WHERE radical_number=75 ORDER BY scalar`
lists the tree family. Use the same number to read the cited teaching name in
`learner-metadata.json` under `radicalDetails`. The assignment comes from the
pinned dictionary's `radical/rad_value[@rad_type='classical']` for that literal.

Some drawn parts also carry an English visual name. The optional
`visualNameClaim` on a component identifies its approved English visual-name
claim in `approved_claim` and its sources through `claim_evidence`. The part
retains its `Part` role, original group ID and strokes. Projection requires general naming evidence and a single marked Japanese radical
group whose exact form belongs to the same classical family. Split groups, variants, competing names and reviewed holds
stay out of this projection.

Selected component meaning and sound clues carry `claimID`, `claimRevision`, and
`textRevision` alongside their label and explanation in `roleContent[role]`.
For example, the meaning clue for 言 in 読 links to `semantic-function-u8aad-u8a00`.
Look up the English row in `approved_claim` using the ID and both revisions,
then follow `claim_evidence` to the cited passage and drawing occurrence.
Consumers of earlier snapshots should treat these three fields as optional.

### Vocabulary on the kanji card

All 3,136 requested characters have an English mnemonic and a way to see
the character in use or look up its dictionary spelling. The type matters.

| Group | Aligned example | Whole word | Historical name | Dictionary redirect |
| --- | ---: | ---: | ---: | ---: |
| 2,136 Jōyō | 2,045 | 91 | 0 | 0 |
| First 1,000 frequent non-Jōyō | 653 | 343 | 1 | 3 |

The original `example` field remains limited to words with a supported reading
for the individual character. Another 58 such examples fall outside the two
groups, for 2,756 in total. For the other 438 priority cards, consumers can
query `word_context` in the learner SQLite by Unicode scalar.

```sql
SELECT kind, word, reading, gloss, usage_json, reference_id, entry_id, sense
FROM word_context WHERE scalar = unicode('珈');
```

Display the word, its full reading and gloss together, with the usage flags.
For example, 珈琲（コーヒー）means coffee. Its pronunciation belongs to the
whole word. Keep it separate from a sound lesson or a mnemonic for 珈.
For a `dictionary-redirect`, show the dictionary headword, such as 写真 for
眞. The search key 寫眞 only locates the entry. The historical name 劉邦 has
a Japanese reading and a Nipponica citation. Older snapshots may lack this table.
The research SQLite uses `literal` in place of `scalar`.

For all 24 rare and eight older spellings, the optional
`word_context_spelling` table adds a way to recognize the same word.
For instance, 廣告 and 広告 both read こうこく and mean “advertisement”.
Keep the original card and its usage warning. The link applies to this
word and sense only.

```sql
SELECT c.word, c.reading, c.gloss, c.usage_json, s.kind, s.form
FROM word_context AS c
LEFT JOIN word_context_spelling AS s
  ON s.scalar = c.scalar AND s.context_revision = c.revision
WHERE c.scalar = unicode('廣');
```

The [recognition review](docs/word-contexts.md) explains the spelling cautions,
editorial review and archive replay. The [gap audit](docs/mnemonic-review.md#finding-words-for-the-remaining-cards)
still reports the 438 characters without aligned examples. It also counts
those without either kind of support. The [sense review](docs/mnemonic-review.md#checking-alternative-senses)
preserves earlier choices.

The initial selection combines 118 inherited words, 229 compounds from sound lessons,
454 kun words with okurigana, 237 single-kanji words without okurigana
and 605 examples with separate readings for both kanji.
Three [mnemonic reviews](docs/mnemonic-review.md#checking-the-word-against-the-scene)
replace 418 spelling and reading pairs (including 91 inherited ones),
fill 249 empty slots and verify 30 unchanged pairs. These 697 choices and the 587
non-Jōyō additions cite the exact approved story revision and its selected
meaning. The [priority review](data/coverage/priority-review-2026-12-26.json)
fills 134 more slots, including 51 where the word must also demonstrate the
sound lesson. The [official table choices](data/coverage/joyo-table-choices.yaml)
add 32 more examples, including 14 with a matching sound lesson. For these
cards the word appears under the target reading in the 2010 Jōyō table.
It can qualify even when neither frequency sample ranks it in the top 50,000.
The [sound pattern review](docs/mnemonic-review.md#choosing-another-word-for-the-same-sound)
adds 18 more Jōyō examples. These keep the lesson’s existing example
and use a second word to connect the same reading to the scene.
A [review of 35 revised stories](docs/mnemonic-review.md#matching-revised-scenes-to-words)
adds 29 examples and renews three existing choices. Ten of the new
examples also illustrate the reading of a sound component. For example,
油 pairs a squeaky hinge with 潤滑油（じゅんかつゆ）, lubricating oil.
A [follow-up review](docs/mnemonic-review.md#revisiting-held-senses-without-changing-a-lesson)
fills 64 slots with words previously held back. For example, 慕 now
shows a dancer the narrator longs for, giving 恋慕（れんぼ）a romantic context.
All 2,756 examples have
a JMdict entry and sense and an aligned reading for the target character.
For example, 空 shows 空（から）for the empty space carved in a rock.
The evidence records the dictionary sense. Reader receives the spelling and reading.
Reader can prefer an exact spelling and reading among its dictionary results.
Individual displays depend on the matches available in the installed dictionary.

#### Frequent non-Jōyō examples

The [non-Jōyō selection](data/learner/card-vocabulary-nonjoyo.json) adds
155 standalone words and 131 words with okurigana. For 嬉しい（うれしい）,
嬉 takes うれ and the written しい supplies the rest. Each example must
match an exact KANJIDIC2 kun reading, a unique alignment and a top 50,000
spelling and reading pair in Jiten’s global sample. Some words also appear
frequently in kana. The example shows how to read this spelling when it
occurs. It makes no recommendation about the preferred spelling.

The build keeps sound lessons and existing examples intact. Among the new
examples, 54 cards such as 噂（うわさ）teach a meaning and explicitly withhold
a suggested pronunciation for the sound component. Any default reading,
useful reading or sound example blocks this exception.

The [second selection](data/learner/card-vocabulary-reader.json) fills
301 more slots, including 51 for characters ranked 1,001–1,500.
Of these, 225 qualify in Jiten's global top 50,000 and 76 more qualify
in its novel sample. A null rank means the pair did not qualify in that
sample. Frequency ranks apply to the spelling and reading together. They
say nothing about how often a particular sense is used.

Each target occupies its own segment in a unique alignment. In
口を噤む（くちをつぐむ）, 噤 takes つぐ after くちを, with む written
separately. The target must match its KANJIDIC2 on or kun reading,
including any dictionary ending. A sound lesson also requires the exact
word, kana and target reading in the lesson's examples. This applies to
52 of the additions. The remaining 249 include 23 meaning cards that
explicitly withhold a sound suggestion. The `binding` field is the SHA-256
of the compact UTF-8 JSON array of reference ID, selector and story text
revision. Recheck the word against the scene before renewing a binding.

The manifest counts 708 new slots in `nonJoyoCardVocabularyAdditions`,
including 53 from the priority review, 20 of the 29 `reviewedSceneExamples`
and 48 of the 64 `reviewedRevisitedExamples`. The three earlier
non-Jōyō slots (桐, 躾 and 辻) are among the 118 inherited words.
These counts exclude all inherited slots.

To reproduce the selection, use the [ManabiDictionaries reading facts](https://github.com/ManabiIO/ManabiDictionaries/blob/796e891ec485bae8749fb6a6b660a0d632cc24d3/SourceData/KanjiExplanation/japanese-reading-facts.json.gz)
and the December 25, 2026 `JMdict_e.gz` archive saved as `JMdict_e-2026-12-25.gz`.
The upstream URL rotates. The script checks both input hashes. Each
`factRow` is a one-based index into the normalized `pairs` array. Each
`sense` is a one-based index within the December entry.

```sh
python -m scripts.build_nonjoyo_vocabulary LEARNER.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz | cmp - data/learner/card-vocabulary-nonjoyo.json
python -m scripts.build_reader_vocabulary LEARNER.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz | cmp - data/learner/card-vocabulary-reader.json
python -m scripts.build_priority_vocabulary LEARNER.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz | cmp - data/learner/card-vocabulary-priority.json
python -m scripts.build_priority_vocabulary LEARNER.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz --table | cmp - data/learner/card-vocabulary-joyo-table.json
python -m scripts.build_priority_vocabulary LEARNER.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz --pattern | cmp - data/learner/card-vocabulary-sound-pattern.json
python -m scripts.build_priority_vocabulary LEARNER.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz --scenes | cmp - data/learner/card-vocabulary-scenes.json
python -m scripts.build_priority_vocabulary LEARNER.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz --revisited | cmp - data/learner/card-vocabulary-revisited.json
```

#### On readings in compounds

The 229 on-reading examples cover 223 distinct spelling and reading pairs. The
card’s `example` contains the written word and its full reading. For example,
想 and 像 both show 想像（そうぞう）. The evidence for 想 identifies そう,
while the evidence for 像 identifies ぞう. These placements leave the 106
independently approved reading examples in `approved_reading_example` unchanged.

For each on-reading addition, the sound component already gives that exact word, whole
reading and character reading. The Jōyō table lists the complete word under
that on-reading, which must also occur in the kanji’s dictionary entry.
The source table does not supply a full kana transcription of every word.
We check the spelling and reading together against October 2026 JMdict,
require an applicable modern sense, and use a single JmdictFurigana row
that reconstructs both strings and assigns the reading to the target alone.
The spelling and reading must also rank in the first 50,000 pairs in the
pinned Jiten global sample. If several qualify for one slot, generation
stops for review.

[WaniKani on 想](https://www.wanikani.com/kanji/想) includes 想像する in its
vocabulary list. [Kanshudo on 像](https://www.kanshudo.com/kanji/像) groups
想像 under ゾウ. We use the same noun on both cards so a learner can
trace the two sounds through one word. Word context also matters for
restricted readings. [Kanshudo on 壇](https://www.kanshudo.com/kanji/壇)
lists 土壇場 under タン. The official table indents タン and gives 土壇場
as its example. The new card shows 土壇場（どたんば） and leaves the
dictionary reading order intact.

An independent agent checked all 229 selections. The
[selection file](data/learner/card-vocabulary.json) ships as the
`card-vocabulary.json` asset. Its `sources` keys resolve to the database
references and its `characters` entries give the one-based furigana row,
target reading, JMdict entry ID and one applicable sense number, and
Jiten global rank. The zero-based `readingOffset` counts Unicode scalars in
the full kana reading. In 経緯（けいい） the second い belongs to 緯, so
the offset is 2. The verifier checks the pinned evidence, original slots,
displayed pairs, sound examples, dictionary readings and official groups.
To reproduce the file, use a qualified learner database and the pinned
`JMdict_e.gz`, `JmdictFurigana-2.3.1+2026-10-25.json.zip` and `jiten-global.csv`.

```sh
python -m scripts.build_card_vocabulary LEARNER.sqlite ARCHIVE_DIRECTORY | cmp - data/learner/card-vocabulary.json
```

#### Kun readings with okurigana

For 帰る the word reading is かえる, the reading of 帰 in this word is かえ,
and る is already written. [WaniKani on 帰](https://www.wanikani.com/kanji/帰)
uses both 帰る and 帰す. The [kun selection file](data/learner/card-vocabulary-kun.json)
preserves the dictionary boundary as `かえ.る` for 帰る. Reader receives the
same `word` and `reading` fields as before. The additional evidence ships
as `card-vocabulary-kun.json`.

The generator preserves existing examples. It skips cards that teach a
reading or have a sound component with reading evidence. For each
remaining card it looks for an unindented official kun reading and an
exact example consisting of the kanji and its written ending. The full
reading, spelling and kana assigned to the kanji must match the dotted
dictionary reading and a single furigana row. The same JMdict eligibility
checks apply. We limit the selection to the first 5,000 pairs in the
Jiten global sample. The highest-ranked eligible pair wins unless a
reviewer chose another eligible pair. Rank ties require review.

An independent agent checked the 387 word choices and their kana boundaries.
We chose 好む over the higher-ranked 好く as a clearer standalone verb.
[WaniKani on 好](https://www.wanikani.com/kanji/好) also teaches 好む and
好き. The official examples for すく include 好き嫌い and 好きな絵.
Neither is an exact standalone example of 好き under this rule.

Seven pairs use explicit sense locators where the spelling helps distinguish
an intended sense. For example, 早い and 速い share はやい and JMdict
entry 1404975. We cite sense 2 for 早い (early) and sense 1 for 速い (fast).
A preferred sense still has to pass the entry, spelling, reading and usage
checks. Replay against the same three archives with

```sh
python -m scripts.build_card_vocabulary --kun LEARNER.sqlite ARCHIVE_DIRECTORY | cmp - data/learner/card-vocabulary-kun.json
```

#### Single-kanji words

[WaniKani on 床](https://www.wanikani.com/kanji/床) leads with “floor” and
also lists “bed”. [Kanshudo on 床](https://www.kanshudo.com/kanji/床) pairs
ゆか with “floor” and とこ with “bed”. Both readings have the same written
example in the official table. The [selection](data/learner/card-vocabulary-standalone.json)
uses 床（ゆか）. In the [revised story](data/coverage/mnemonic-standalone-review-2026-12-12.json)
planks from a tree make a dry floor under a shelter.

These 152 entries fill vacant slots after both earlier selections. Each kanji
must occur by itself under an unindented official kun reading. Its undotted
KANJIDIC2 reading must match the whole word and the single ruby span.
The same JMdict checks, Jiten top 5,000 limit and sound lesson exclusions
apply. An independent agent reviewed the 153 candidates. We left out
者（もの） because JMdict notes that it rarely stands alone without a qualifier.

Three choices cite a more specific JMdict sense. [脚（あし）](https://www.wanikani.com/kanji/脚)
denotes the leg, while the first sense favors 足 for the foot. For 街（まち）
the second sense, downtown or main street, explicitly requires 街. For
様（さま） we cite the noun meaning “appearance” or “manner”. Rank counts
the spelling and reading together across senses, including the honorific
suffix. These locators document the choice. Reader receives the spelling
and reading and looks up its own dictionary results.

```sh
python -m scripts.build_card_vocabulary --standalone LEARNER.sqlite ARCHIVE_DIRECTORY | cmp - data/learner/card-vocabulary-standalone.json
```

#### Two-kanji words with both readings checked

[WaniKani on 者](https://www.wanikani.com/kanji/者) includes 医者（いしゃ）.
That word lets us show 者 in context. The official table lists 医者 under
シャ, and the furigana row assigns い to 医 and しゃ to 者. A word can
also help with two different cards. [Kanshudo on 法](https://www.kanshudo.com/kanji/法)
lists 方法（ほうほう）. The two ほう readings sound identical. The
[compound evidence](data/learner/card-vocabulary-compound.json) records
the first at offset 0 on 方 and the second at offset 2 on 法.

The generator considers cards still empty after the earlier selections
and leaves sound lessons alone. The official table must list the whole
word under the target reading. Both kanji need unindented readings
that also occur exactly in KANJIDIC2. A single furigana row must assign
those readings to the two kanji in order. This excludes readings shared
across a whole word and unlisted changes in sound. We require a modern
JMdict sense and take the highest-ranked eligible pair in the Jiten
top 5,000. An independent agent checked all 255 placements covering 232
distinct spelling and reading pairs. Both cards using 旦那 cite sense 2
of JMdict entry 1418410 for “husband”.

```sh
python -m scripts.build_card_vocabulary --compound LEARNER.sqlite ARCHIVE_DIRECTORY | cmp - data/learner/card-vocabulary-compound.json
```

#### When pronunciation changes in a compound

[WaniKani on 輩](https://www.wanikani.com/kanji/輩) lists はい and gives
both 後輩（こうはい） and 先輩（せんぱい）. Replacing はい with ぱい
everywhere would get one of those words wrong. [Kanshudo on 列](https://www.kanshudo.com/kanji/列)
includes 列車（れっしゃ）, where the change happens in the first kanji.

The [additional selections](data/learner/card-vocabulary-expanded.json)
fill 350 more slots with 341 distinct spelling and reading pairs. This pass uses
the top 15,000 pairs in the pinned Jiten global sample to
include words such as 列車 and 鉛筆. All four earlier selections take
precedence. The same official example, dictionary, JMdict and furigana
checks apply. In 317 placements both readings match directly. The other
33 have an explicit entry for that word in `COMPOUND_FORMS`.

| Word | Dictionary readings | Furigana spans | Reading on the target kanji |
| --- | --- | --- | --- |
| 先輩 | せん + はい | せん + ぱい | 輩 → ぱい |
| 列車 | れつ + しゃ | れっ + しゃ | 列 → れっ |
| 結局 | けつ + きょく | けっ + きょく | 局 → きょく |

For these words, `dictionaryReadings` records the forms checked against
the Jōyō table and KANJIDIC2. The `compoundReadings` spans reconstruct
the word exactly, and `targetReading` follows the actual pronunciation.
The card still carries just the spelling and full kana reading. These
examples leave the dictionary reading lists and sound lessons unchanged.

```sh
python -m scripts.build_card_vocabulary --expanded LEARNER.sqlite ARCHIVE_DIRECTORY | cmp - data/learner/card-vocabulary-expanded.json
```

#### Matching additional kun words to their stories

[WaniKani on 円](https://www.wanikani.com/kanji/円) leads with yen and
includes 円い（まるい）. Reader’s example is 円い. The round yen coin
rolls out of the frame while a square stamp stays wedged inside.
[Kanshudo on 縁](https://www.kanshudo.com/kanji/縁) distinguishes the
edge or hem (ふち) from a connection (えん). Our example is 縁（ふち）,
so the red thread now follows the edge of a hole in a quilt. The
[review record](data/coverage/mnemonic-additional-kun-review-2026-12-12.json)
links nine revised stories to the example words and dictionary senses.

The [additional kun selection](data/learner/card-vocabulary-additional-kun.json)
fills 152 remaining slots, 85 with a single kanji and 67 with written
okurigana. The generator takes both kinds of words together, after all
five earlier selections. It keeps the same sound lesson exclusions,
unindented Jōyō examples, KANJIDIC2 boundaries and exact furigana checks.
It considers pairs in the Jiten global top 50,000. For each card it
chooses the highest-ranked eligible pair, with one editorial choice.
The story for 疎 shows someone shunning visitors, so we chose the verb
疎む（うとむ） over the adjective 疎い（うとい）.

An independent agent checked all 157 candidate cards. We held back
童（わらべ）, marked dated in JMdict, and 亡い（ない）, which the official
table says usually appears as 亡き. The general sense “good” for 善い
did little to distinguish that spelling. For 且つ and 又 the cited uses
are usually written in kana. We also reviewed which sense to cite when
JMdict lists more than one.

| Word | JMdict entry and sense | What to check |
| --- | --- | --- |
| 辛い（からい） | 1365850, 1 | Spicy, also listed by [WaniKani](https://www.wanikani.com/kanji/辛). 辛い（つらい） has a separate entry. |
| 兼ねる（かねる） | 1256520, 2 | Serving two roles works on its own. Sense 1 needs a preceding verb stem. |
| 謹む（つつしむ） | 1598000, 3 | The reverent sense specifies 謹む. The first two senses favor 慎む. |
| 搾る（しぼる） | 1594520, 2 | The orange in the story gives juice. Wringing a towel usually takes 絞る. |

```sh
python -m scripts.build_card_vocabulary --additional-kun LEARNER.sqlite ARCHIVE_DIRECTORY | cmp - data/learner/card-vocabulary-additional-kun.json
```

### Historical print references

The SQLite view `historical_form_reference` indexes CODH’s seal-script
examples from the 1873 Chen Changzhi print of 說文解字, TE00039. Query by the
exact Unicode scalar in `kanjidic_glyph`. A character can have more than one
occurrence. Each row gives the original scan and crop coordinates, a CODH
description page, the crop URL, and work-level license and attribution.
This source applies even when the character has no KanjiVG drawing.

The layer records CODH’s assignment in this edition. The selected dataset
includes editorial assignments and may use approximate head-character
matches. Use the contextual description and the original scan for each
reference. The learner packages the reference metadata, with images linked
at the provider. The catalogue leaves one crop’s dimensions unspecified, and
the view returns null dimensions for that row. The layer does not establish
Japanese etymology, modern usage or a sequence between forms. The notice is
stored as `source-notices/CODH-TE00039-history.txt`.

```sql
SELECT description_url, media_url, original_scan_url, x, y, width, height
FROM historical_form_reference
WHERE scalar = 0x4E0B
ORDER BY work_id, scan_id, x, y;
```

The `historical_print_reference` view also searches 36 additional CODH
CC BY-SA 4.0 work indexes, alongside TE00039. It gives one record per
published catalogue part and source-assigned scalar, with the exact
book entry, gallery section, and source reference. Records marked
`seal-script-scan-coordinates` also have individual scan and crop
records in `historical_form_reference`. For the other works, the gallery
provides the publisher's scans or crops. Join their `work_id` to
`historical_catalogue_work.id` for the original holder, scan publisher,
catalogue URLs and pinned work-index digest.

```sql
SELECT work_id, title, reference_kind, assignment_method, assigned_crop_count,
       catalogue_entry_url, gallery_url, reference_id
FROM historical_print_reference
WHERE scalar = 0xFA19
ORDER BY work_id;
```

The scalar must match the CODH assignment exactly. For example, 神 maps to
TE00002 and TE00033 and 神 has different work entries. CODH can assign a
head character by approximation or by interpretation. Two series for
偏類六書通 reflect different grouping policies and may share images.
These references document the provider's seal-script examples. Claims about
a character's historical origin are recorded separately in
`approved_claim`. See [the source notice](source-notices/CODH-TENSHO-catalogue.txt).

### Updating the reading policy

Routine builds use the checked-in `data/learner/reading-display.json`.
To regenerate it after an intentional source update, use the pinned
ManabiDictionaries policy and its exact JMdict archive:

```sh
python scripts/generate_learner_reading_policy.py \
  --policy-source /path/to/ManabiDictionaries \
  --reading-cache /path/to/pinned-lexical-cache \
  --kanjidic sources/kanjidic2-2026-332.xml.gz \
  --output data/learner/reading-display.json
```

Compound-reading frequency qualifiers are based on the share of distinct
ranked compound spelling–reading pairs in the documented sample. Words often
repeated in the corpus do not receive extra weight in that share. The audit
records the exact JMdict archive and the XML inflated from that archive.

Each qualifier in the SQLite asset `learner-metadata.json` names its `evidenceAsset`
and `evidenceID` and includes both cohort summaries (`globalSample` and
`novelSample`) and their source IDs (`compoundReadingReferences`). For example, `決/ケツ` selects the record with `reading = ケツ`
in `characters["決"]` of `compound-reading-evidence.json`. Its global counts are
in `candidateCount`, `alignedCount` and `forms`. The novel counts are in
`novelSample`. Both use the rows in `cohortRows`. A non-null rank includes the
pair in that cohort, a non-null `alignedReading` includes it in the aligned
count, and `matchingForm` identifies a counted pronunciation.

The evidence asset’s `sourceReferences` map resolves through the same SQLite
`reference` and `source` tables as other citations. Match Jiten’s Word, Form
and Rank to the row’s word, reading and cohort rank. The qualified JMdict entry
has `ent_seq = entryID` and the one-based `qualifiedSense`. The matching
JmdictFurigana record has the same text and reading. `factRow` is the one-based
index in the pinned normalized facts’ `pairs` array. For 決定／けってい, for
example, the October snapshot ranks the pair 1,902 globally and 2,380 in novels.
JMdict entry 1254380, sense 1, admits the pair and the target span gives ケッ.

To regenerate the checked-in file, run
`python -m scripts.build_compound_reading_usage LEARNER.sqlite japanese-reading-facts.json.gz JMdict_e.gz OUTPUT.json`.
The learner input SHA-256 and both JMdict audit hashes are recorded under
`inputs`. The normalized facts and their four source hashes are checked before
publication. Jiten and EDRDG’s download endpoints change over time, so replay
requires the recorded snapshot bytes.

The manual main qualification workflow compares two learner builds byte for
byte, compresses them with the pinned Brotli encoder, and runs the verifier
on the decoded copy after confirming byte equality. Publication requires both
the research and learner jobs to qualify. With publication selected, GitHub
includes the research archive and checksum, `manabi-kanji-<sha256>.sqlite`,
its `manabi-kanji-<sha256>.sqlite.br` transfer, and a checksum file for each
learner asset. Both learner filenames use the SHA-256 of the raw SQLite;
`learner-brotli-checksum.txt` records the compressed bytes' separate hash.

Reader's Downloadables client inflates the `.br` object before verifying the
installed SQLite checksum. Serve that object directly without HTTP
`Content-Encoding`. Keep the raw asset available for existing pins and
offline consumers.

The Linux/amd64 Python image is pinned by digest because the SQLite writer
and zlib can change the raw download hash across environments.

### Packing a published snapshot for Reader

The optional Reader packer converts an already qualified v1 SQLite release to
schema v2. Install it in a virtual environment with `pip install '.[reader-pack]'`.
Use the published SHA-256 of the original raw SQLite and a new output directory.

```sh
python -m kanjidb.reader_pack /path/to/published.sqlite \
  --sha256 SOURCE_SQLITE_SHA256 --output /path/to/reader-pack
```

The output contains the content-addressed SQLite, its `.br` transfer, and a
`receipt.json` with the original and packed hashes and sizes. The installed
SQLite remains a single file. Standard builds and release publications continue
to generate v1.

The Reader v2 SQLite keeps application ID `0x4D4B4442` and sets both
`PRAGMA user_version` and the manifest `formatVersion` to `2`. `kanjidic_glyph`
keeps the scalar primary key and each record's decoded size. Its `block_id`
and zero-based `byte_offset` identify the record in `kanjidic_block`. Each
block uses raw DEFLATE (RFC 1951, without a zlib header or checksum) and contains
up to 16 records or 64 KiB of decoded data. Explainer blocks use Brotli. Blocks
are split at glyph boundaries to target at most 32 glyphs and 128 KiB of
decoded data. A larger individual glyph occupies its own block. `explainer_glyph` retains its original
schema and indexes the resulting blocks by ID, zero-based byte offset, and
record byte length.

Before writing output, the packer verifies SQLite integrity and foreign keys,
compares each decoded glyph to its source bytes, checks the other tables and
views, and verifies a full transfer round trip. The dataset generation,
readings, citations, provenance, notices, and licenses carry through from the
selected source.

### Historical standalone learner artifact receipt (2026-12-01)

Reader previously used
[`manabi-kanji-ec6b7ae600625daac138f13022529d23b4da9dcb43d8c948f46b406f94cb813a.sqlite`](https://manabi.io/media/dictionaries/kanji/manabi-kanji-ec6b7ae600625daac138f13022529d23b4da9dcb43d8c948f46b406f94cb813a.sqlite),
22,401,024 bytes with SHA-256
`ec6b7ae600625daac138f13022529d23b4da9dcb43d8c948f46b406f94cb813a`.
It was pinned by `ManabiDictionaries` commit
`a252d8f1b1cf9341e92699b5898b0a58a320191d` in
`Sources/ManabiDictionaries/DebugKanjiAssets.generated.swift`. The server
returned HTTP 200 with the expected content length on 2026-12-01. The installed
consumer copy passed `verify-learner`, including 783 metadata citations,
13,108 dictionary records, 6,681 explainer glyphs, and 14,074 component
memberships.

Producer source is merged commit
`97af7395b65629601cd964bb58989929c919bbbc` (tree
`e166a441dd59ed1f3db4103f7f210debcafed62b`), the merge of [PR #17](https://github.com/ManabiIO/manabi-kanji-db/pull/17), whose head
was `d40569ebe06ed54f926f34e200f4c3f823357327`. Two task-owned rebuilds of
that exact source tree on macOS 27.0.1 arm64 using Python 3.14.6, PyYAML 6.0.3,
SQLite 3.53.4, and zlib 1.2.12 were byte-identical to the published asset at the
same SHA; the output passed `verify-learner`. The build inputs were
KANJIDIC2 `65f1fd6bac364ceab956b4b3716a9951edf89308e4ec43afdd91d7984e9034b4`,
the explainer archive `707c16fb4fbf0ce4301052bdee86bf7effcd349c5006e7fd935e97062296134d`,
and KanjiVG `6131533e905365c1c0b0aa763eb24c53483e12874e15b654c94f07b7bfd36365`.
A separate rebuild with Python 3.13.5 and SQLite 3.47.1 produced SHA-256
`cfb6591c08feb007ad6b87962e96890b3637cf854d23194b532c64b44a82ee5c` at the
same file size and with the same validated records. Comparison found identical
schema and table rows except for the manifest's `generation`; the 60 differing
bytes were that field and SQLite's header writer-version bytes. This records
why the SQLite writer version is part of the artifact identity.

## Research and authoring edition

The `build` and `package` commands below create the research overlay. Its
YAML files record Japanese glyph structures, component labels, occurrence
roles, readings, historical evidence and mnemonic stories. The overlay joins
to KANJIDIC2 by exact literal and codepoint. Claims identify the source
revision, selector and rights scope. The approved learner views exclude
unresolved candidates.

## Licenses

| Material | License |
| --- | --- |
| Community data, original stories, localizations and docs | [CC BY-SA 4.0](LICENSE-DATA) |
| New code, schemas, importers, validators, build tools and tests | [MIT](LICENSE-CODE) |
| Imported fields and assets | Their recorded source grant and notice; no blanket relicensing |

KanjiVG source notices retain CC BY-SA 3.0. Public-domain and CC0 source work
is identified at its own field or asset boundary. The data license does not
change third-party rights or make source software grants applicable to data.

## Commands

Install the pinned Python dependency with `python3 -m pip install -r requirements.txt`,
then run these commands from the repository root:

```sh
python -m unittest discover -s tests
python -m kanjidb validate
python -m kanjidb build --output dist/kanji.sqlite
python -m kanjidb verify-reproducible
python -m kanjidb package --output dist/manabi-kanji-db-release.zip
python -m kanjidb audit-citations
python -m kanjidb audit-citations --refresh
```

Validation and build share the same strict YAML reader and semantic checks.
The citation refresh command creates a finite review queue; retrieval success
does not approve a source or claim. It never edits authored content.
For MediaWiki URLs pinned with `oldid` or `Special:PermanentLink/<revision>`,
the queue also checks that redirects retain the same wiki and revision ID.
Changed, lost, ambiguous, or cross-wiki pins are marked for manual review;
even a matching pin verifies transport identity only, not the cited passage or
the claim's truth.

## Data layout

- `sources/registry.yaml` records source grants and exact public references.
- `data/` stores source pinned character identities and visible structures.
- `data/joyo-appendix.yaml` stores official whole word readings and exact JMdict entry links.
- `data/coverage/` records import totals, source dispositions and component
  lookup gaps; `data/imports/` contains unpublishable source candidates.
- `content/` stores authored, revisioned claims and localized text.
- `intake/` holds typed unresolved provenance and rights work, excluded from
  approved learner projections.
- `source-notices/` preserves the upstream notices required for redistributed
  source material.
- `schemas/` documents the YAML contracts.

The project adapted 80 English component labels from Kanji Alive's radical
names and meanings. In 13 cases the source uses the same Unicode character as
the displayed Japanese form. For 51 more, the review matched the radical number
and checked a selected English meaning in KANJIDIC2. For the other 16, KanjiVG
identifies the component as a character's radical and KANJIDIC2 gives the
classical radical number for that character. Each label cites a Japanese glyph
group and its strokes. A claim about a component's role in a particular kanji
requires its own evidence.
Kanji Alive's CC BY 4.0 attribution and license scope are recorded in
[`source-notices/README.md`](source-notices/README.md) and
[`source-notices/KANJI-ALIVE-CC-BY-4.0.txt`](source-notices/KANJI-ALIVE-CC-BY-4.0.txt).

Sources and user authored claims are separate: a source importer updates only
its own `data/imports` area and never replaces content under `content/`.
Translations point to one exact localized revision. Independently authored
text in another locale does not depend on English wording. Fictional mnemonic
scenes are labeled as fiction and bind to exact component occurrences and
source backed labels. See the [review guide](docs/mnemonic-review.md) for
examples of distinguishing similar shapes and checking which meaning a scene cues.

## Scope and attribution

The [reuse catalogue](sources/reuse-scopes.json) records field and asset restrictions across
45 researched sources. The [registry](sources/registry.yaml) records the pins used by the database.
The [coverage manifests](data/coverage) identify imported donor rows, public passage bindings,
component naming gaps, example-reading decisions, 181 claims approved and 11 held in the Nov 27
donor review receipt, and source candidates awaiting review. The Dec 1 donor-review addendum
preserves that receipt and records the later hold on 男's donor origin and its exact 力 occurrence.
The current learner disposition therefore has 180 approved donor lessons and 12 held revisions.

### Using a research snapshot

Verify the archive checksums, then open the SQLite file read-only and check
`PRAGMA user_version` against the supported `databaseSchemaVersion` in the
release manifest. Join Reader's existing KANJIDIC2 entry to `character` by exact
literal and codepoint.

Use `current_approved_claim` for localized learner text. In database schema version 4,
join an occurrence claim's `(subject_structure_id, subject_id)` to
`occurrence` on `(structure_id, occurrence_id)`. For a mnemonic, follow each
`story_occurrence` to its versioned structure, occurrence ID, and reviewed label.
For a citation, follow `claim_evidence.reference_id` to `reference` and then to `source`.

To show a mnemonic with its component cues, select the story by character and
locale, then follow each binding's `label_claim_id`. For example, the English
stories for 明 and 胆 both contain a visible 月. The story for 明 selects “moon”
and the story for 胆 selects “flesh”. Looking up labels by 月 alone would offer
both cues for both stories. This query also returns two rows for the two 木 in 林.

```sql
SELECT m.subject_literal, m.id AS story_id, m.text AS story_text,
       b.ordinal, b.structure_id, b.occurrence_id, o.visible_form,
       cue.text AS component_cue
FROM current_approved_claim AS m
JOIN story_occurrence AS b ON b.claim_id = m.id
JOIN occurrence AS o ON (o.structure_id, o.occurrence_id) = (b.structure_id, b.occurrence_id)
JOIN current_approved_claim AS cue ON cue.id = b.label_claim_id AND cue.locale = m.locale
WHERE m.subject_type = 'character' AND m.kind = 'mnemonic' AND m.locale = 'en'
  AND m.subject_id IN ('明', '胆', '林')
ORDER BY m.subject_literal, m.id, b.ordinal;
```

To find approved component-role claims by the exact visible form, use the indexed
`approved_component_role` view. This reports reviewed semantic functions,
historical phonetic roles, and modern Japanese sound clues attached to the exact
structure and occurrence:

```sql
SELECT character_literal, structure_id, occurrence_id, role_kind, claim_id, text
FROM approved_component_role
WHERE visible_form = '青'
ORDER BY role_kind, character_literal;
```

This result is distinct from visible membership: `visible_component_occurrence`
lists every glyph occurrence, whether or not a reviewed claim assigns a function.
Join `claim_evidence` and `reference` by `claim_id` and `reference_id` to inspect
the exact citation selectors behind each role.

Approved reading examples are available in the `approved_reading_example`
view. It exposes the attested word and whole-word reading, zero-based Unicode
scalar offset, exact target ruby and reading, JMdict entry ID and applicable
sense indices, and the JMdict/Furigana reference IDs and source row:

```sql
SELECT character_literal, word, word_reading, target_scalar_offset,
       ruby, target_reading, jmdict_entry_id, applicable_sense_indices_json
FROM approved_reading_example
WHERE character_literal = '晴'
ORDER BY word, word_reading;
```

The YAML contract retains its established selector strings for compatibility.
Validation parses those selectors and checks the word, whole-word reading,
target character, offset, ruby, and target reading against one another while
leaving claim prose and locale independently authored. Only an exact
single-character ruby span can support an individual character reading;
grouped word-level ruby is not apportioned across characters. The verifier
checks approved alignments against the exact pinned archives:
`python scripts/verify_reading_examples.py JMdict_e.gz JmdictFurigana.json.zip`.

Database schema version 5 adds the 2010 Jōyō Kanji appendix word-reading overlay
and an indexed character-membership relation. Version 6 adds normalized
word-reading alignments for approved reading examples while retaining the
version 5 tables and views.
`official_joyo_appendix_reading` retains the exact spelling, reading, source
row ordinal, and whether the pair is primary, an alternate explicitly given in a note,
or a printed example. Its `jmdict_entry_id` links to the matching JMdict entry
sequence; the overlay does not copy dictionary readings or meanings. Keep the
reading-to-entry association when joining JMdict so its `re_restr` and
`re_nokanji` fields remain authoritative for the exact spelling/reading pair.
Apply `stagk` and `stagr` if a dictionary view also displays sense text. The
appendix is word-level attestation and does not provide character reading
alignments. `joyo_appendix_character` records each Jōyō kanji's zero-based
Unicode scalar offset in the full spelling. It preserves repeated characters
as separate occurrences and counts kana such as okurigana in the offset. This
is spelling membership only; it does not assign any portion of a word reading
to a character.

For example, this lookup returns the specific word and exact location of every
official appendix spelling containing 日, keeping 一日 and 今日 distinct:

```sql
SELECT r.spelling, r.reading, c.spelling_offset, r.role
FROM joyo_appendix_character AS c
JOIN joyo_appendix_reading AS r ON r.id = c.reading_id
WHERE c.character_literal = '日'
ORDER BY r.spelling, c.spelling_offset, r.reading;
```

### Official Jōyō main-table vocabulary

Research schema version 7 and the standalone learner database include all
2,136 characters from the 2010 Cabinet Notification main table, with 4,388
character-reading rows and 4,378 rows with printed examples. The
`official_joyo_main_table_reading` table stores the on or kun label under
which each example group appears. `example_text` preserves the complete
group with its punctuation, phrases, printed annotations and source line
breaks. Treat `character_reading` as a label for the individual kanji.
The table supplies no separate whole-word pronunciation, dictionary sense,
frequency or character alignment. Use `official_joyo_appendix_reading`
for the separately attested word readings in the appendix.

`is_indented = 1` preserves the notification's one-character indent for
special or narrowly used readings. The notification says these generally
apply only to the named prefecture when the remarks identify a prefecture.
`official_joyo_main_table_entry.notes` preserves the corresponding fourth
column at the character level, including distinctions between kanji, variant
pronunciations, prefecture names and printed-form references. The third
column is empty for ten reading rows, where `example_text` is NULL.
The gaps occur under 茨 いばら, 岡 おか, 宮 ク, 京 ケイ, 埼 さい, 升 ショウ,
朕 チン, 栃 とち, 阜 フ and 弥 や.

The indexed lookup below returns the groups for the character heading you
select, in source order. `pdf_page` counts physical pages starting at 1,
`pdf_page_row` counts character headings within that page and
`reading_ordinal` counts readings within the character. The entry also keeps
the HTML source line, and each reading records its one-based line in the
reading cell and the first line of its example group in the example cell.
The two entry reference IDs join to `reference.id`.

```sql
SELECT r.character_reading, r.reading_kind, r.is_indented, r.example_text,
       e.notes, e.pdf_page, e.pdf_page_row, r.reading_ordinal
FROM official_joyo_main_table_reading AS r
JOIN official_joyo_main_table_entry AS e USING (character_literal)
WHERE r.character_literal = '行'
ORDER BY r.reading_ordinal;
```

Reproduce and compare the canonical TSV from a saved copy of the pinned
official index with
`python -m kanjidb import-joyo-main-table official-reading-index.html --check`.
See the source notice for the exact snapshots and verification procedure.
[Official Jōyō vocabulary source notice](source-notices/JOYO-MAIN-TABLE-VOCABULARY.md)

Initial structural coverage follows the pinned KanjiVG release and the
KANJIDIC2 identity baseline. Each release includes the generated database,
input manifest, checksums, schema, attribution and source notices. Review
counts distinguish imported candidates, Japanese applicability, editorial
approval, redistribution permission, and current publication eligibility.
