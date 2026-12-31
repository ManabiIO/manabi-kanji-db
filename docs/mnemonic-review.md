# Reviewing a kanji mnemonic

Start with the exact Japanese target and the visible occurrences in the learner’s glyph. A story for 間 can teach “interval” by showing sunlight cross between two gateposts. Showing the instant the sun appears at the gate leaves the learner to guess what time span to remember.

1. Cover the target word and read the scene. Write down the first meaning it brings to mind. For 曜, “Tuesday” cues a day of the week. Counting seven days can lead to “week.”
2. Point to each bound occurrence in the glyph. Ask what each one does in the scene. In 轟, three separate cars rev in turn and their engines make the roar. Each 車 has its own occurrence ID.
3. Compare a nearby form. For 問, 間, and 聞, the mouth, sun, and ear inside the gate should lead to three different answers. Keep a short existing story when it already makes the distinction.
4. For a reading mnemonic, identify the exact reading and verify it against the cited Japanese source. The stories screened in this review all targeted meanings. Historical sound roles and modern Japanese readings have their own evidence.
5. Draft from the project’s sourced cues. A reviewer can compare another course’s treatment of the same character and give a cue-level brief to a separate author. Use original wording and scenes. Record the target, occurrence IDs, exact text revision, outcome, and reviewer.

## What can the reader supply?

Read the mnemonic alongside the glyph, the visible parts and any picture
lesson. Cover the last phrase and read it again. If the same image and
target survive, prefer the shorter line. Try this on 犬. The [picture
lesson](https://en.wiktionary.org/w/index.php?title=%E7%8A%AC&oldid=94100401#Glyph_origin)
already supplies the profile, and the glyph shows where the dot sits.
“A big dog with a drop of drool” answers the open question about the drop.
Specifying a lip asks the reader to remember a new detail without helping
them recognize a dog. In 未 and 末, by contrast, the length of the upper
branch helps distinguish the two drawings. Keep that clue.

Use the published learner snapshot to see the story next to the example,
whole-character lessons, takeaway and captions. Equivalent text appears
once. Omit `--neighbors 犬` to include the entire corpus.

```sh
python -m scripts.audit_mnemonic_cues "$LEARNER_SQLITE" --context --neighbors 犬
```

The [follow-up review](../data/coverage/mnemonic-context-2026-12-31.json)
screened all 3,669 cards. Of these, 1,822 have nearby explanatory text or
a caption, and 163 have a whole-character lesson. An agent compared
possible cuts on 1,521 cards written by other contributors. We also read
the remaining 2,148 stories. The final 126 cuts include 87 Jōyō, 33 of
the first thousand frequent non-Jōyō and six others.

A second reader checked 104 of the initial cuts. We restored six clues,
including the names the bamboo cover keeps dry in 簿. The names tell you
what kind of book it is and connect it to 名簿. A separate review of
eight outstanding proposals accepted six and kept the original lines for
旦 and 花. See `followUp` in the review record for the decisions and
disagreements. We reviewed the earlier questions about labels and senses
separately below.

## December 31 corpus review

The [review record](../data/coverage/mnemonic-corpus-2026-12-31.json)
covers all 3,669 approved English stories at the recorded commit.
Agents checked each scene against its target and visible cues. A different
agent reviewed each replacement. This was an editorial review. We have
no learner recall measurements for these changes.

| Group | Checked | Rewritten | Kept |
| --- | ---: | ---: | ---: |
| Jōyō | 2,136 | 1,417 | 719 |
| First 1,000 frequent non-Jōyō | 1,000 | 583 | 417 |
| Other approved stories | 533 | 365 | 168 |

In 欅, “The roots of the zelkova tree hoist the
sidewalk” uses a familiar sight to make the tree and the lift part of one
image. We kept the middle bar shorter than its neighbors in 三. In 蝶,
folding the wings explains how the butterfly disappears into the foliage.

## When a dictionary meaning makes a poor visual cue

The [component review](../data/coverage/mnemonic-cues-2026-12-31.json)
revisited all 73 questions from the corpus review. We revised 36 of
those stories and 14 others that used the same cues. The [follow-up](../data/coverage/mnemonic-recall-eca684be.json)
records the decisions on the remaining 37 entries. See its
`openCueQuestions` for any unresolved drafts. A draft that still needs
review leaves the previous approved story in place.

* In 祖, “My ancestor’s portrait rests on a shelf beside the altar.”
  The crossbars of 且 support that image. In 阻 a shelf of rock juts
  from the hill and obstructs the path. We checked all 18 drawings
  individually before using [shelf](../content/labels/visual-u4e14-shelf.yaml).
* In 嫌 the woman dislikes the tickle of beetle feet. The two short
  strokes above 兼 suggest antennae. Four drawings support the
  [beetle](../content/labels/visual-u517c-beetle.yaml) image.
* In 嗜 and 鰭, the smaller groups 老 and 日 give us an old man and
  the sun. Using both groups covers exactly the strokes previously
  bound to 耆. Each image works without attributing any impairment to age.

The new names have occurrence-level evidence. The old component labels
remain in the source tree with their previous reviews and a withheld
status. The selected meanings of standalone characters remain unchanged.
In 廉 the story still targets “bargain” while 清廉 illustrates the reading
レン in a different sense.

### Checking the sense against Japanese usage

In [桔](../content/stories/en/story-en-u6854.yaml), the label on the plant
gives the full name *kikyō*. Kanjipedia’s entries for
[桔](https://www.kanjipedia.jp/kanji/0001341400) and
[桔梗](https://www.kanjipedia.jp/kotoba/0001341700) identify the plant
name and its reading. The flower grows beneath the tree in the story.

In [湘](../content/stories/en/story-en-u6e58.yaml), the selected
KANJIDIC2 meaning changed from the second to the first. The Japanese
[湘 entry](https://www.kanjipedia.jp/kanji/0003411100) identifies a
river in China. We retained the ショウ example 湘南電車. The two
child groups of 相 each play a role in the new scene. The eye follows
the tree as the water rises.

In 匹, both parts of 匸 form a single pen. The two tips inside let the
reader count kittens. We compared a random sample of twelve flagged
cards against public listings. We found three exact WaniKani entries
and one KanjiDamage entry, covering three distinct characters. Kanji
Koohii required sign-in. The follow-up records the seed and URLs.
These comparisons informed review questions only.

## When a rewrite loses a clue

In 驕 the tall horse looks down on the ponies. Refusing to share their
bucket also suggests haughtiness, but loses the link between height and
attitude. We kept the earlier scene. In 閉 the goat has a talent for
undoing latches. The reader has a reason to keep the gate closed with
a padlock.

The [December 29 review](../data/coverage/mnemonic-recall-2026-12-29.json)
sampled 180 Jōyō and 180 frequent non-Jōyō stories. A separate check of
16 stories that use three revised visual names brought the total to
373 distinct stories. An agent compared 68 anonymous pairs and preferred
59 rewrites and nine originals. We restored seven originals. The record
explains the two other decisions. These judgments concern editorial
quality. They do not measure how much learners remember.

For the first 12 draws in each cohort, we found nine exact public
WaniKani lessons and six on KanjiDamage, all in the Jōyō draw.
[WaniKani](https://www.wanikani.com/kanji/%E9%96%89) and
[KanjiDamage](https://www.kanjidamage.com/kanji/587-close-store-%E9%96%89)
both connect the gate in 閉 with a skill. For 飛,
[one lesson](https://www.wanikani.com/kanji/%E9%A3%9B) uses a single cue
and [the other](https://www.kanjidamage.com/kanji/1533-fly-%E9%A3%9B)
uses several. Our measuring box gives the trapped moth something to
fly out of. All six Koohii study links required sign-in. The comparison
record contains only lookup results and editorial decisions.

## Repeating a random review

Choose a seed before opening any cards. Keep the output with the snapshot
revision so that later edits can be checked against the same draw.

```sh
python scripts/sample_mnemonics.py manabi-kanji.sqlite --seed 20e6f7d444d7580a8ea6326bf458478d7a0fc082ba3189be1824eb574c44696f
```

The sampler draws 48 Jōyō stories, 32 from the first 1,000 ranked non-Jōyō
characters and 16 from the remaining approved English stories. Editing the
prose leaves the selection order unchanged. A change to cohort membership
can change the draw.

The [December 25 review](../data/coverage/mnemonic-recall-2026-12-25.json)
records all 96 draws, including lookup misses, the revisions that changed
during review and the 17 additional cards selected by component. WaniKani
had 46 exact lessons with public mnemonics. KanjiDamage had 37, all among
those 46. Six sampled Koohii links and three controls led to sign-in. The
[public 好 example](https://kanji.koohii.com/learnmore#studying) shows how
one familiar relationship can connect both shapes. We could not assess the
sampled community stories. These comparisons guide editing and give no
measure of learner retention.

The [December 26 review](../data/coverage/mnemonic-recall-2026-12-26.json)
records the next 96 draws. Of the 48 Jōyō characters, 45 had an exact
WaniKani lesson and 39 had a KanjiDamage lesson. Only four of the other
48 had a WaniKani lesson and one had a KanjiDamage lesson. The six Koohii
links tested again required sign-in. A missing comparison tells us little
about the quality of a story.

For 医, the doctor now detects a concealed wound from a limp. A learner
can recover the profession from the observation. For 越, the raiders carry
stolen arms across a drawbridge. Check an ambiguous English cue against the
cited sense of the component before drafting.

The [next 96 cards](../data/coverage/mnemonic-recall-2026-12-26b.json)
included 雀. In its drawing, stroke 4 and strokes 5–11 form **one** 隹.
A perching bird and a nesting bird would give the learner two objects to
look for. Compare 哭, where the two 口 groups each have their own strokes.

The follow-up checked all 126 stories with interleaved parts. It flagged
16 possible overcounts. The receipt records the exact historical revision
and review fingerprint for each of 41 restored scenes. The
[114 proposals](../data/coverage/mnemonic-proposals-2026-12-26.json)
preserve the original drafts. Independent agent review and comparison with
the intervening Round 5 edits led to 83 updates. Of these, 66 use the
proposed text and 17 use separately reviewed revisions. We kept the
current scenes for 31 characters, including 表 and several whose component
bindings changed. Review the current YAML and its fingerprint before
reusing a draft.

### Checking vocabulary against the final story

We checked [122 word candidates](../data/coverage/priority-vocabulary-2026-12-26.json)
against the scenes in the December 26 snapshot. The first pass admitted
63 Jōyō and 16 non-Jōyō examples. We held 43 for further review.
For example, 哭 uses the empty bed of a lost dog to make the
grief in 慟哭 apparent. In 眈, a player watches the goalie for a chance
to shoot, the opportunity that makes 虎視眈々 a good fit. A high rank
alone can be misleading. For instance, 仔細 means details and gives
little help recalling the animal offspring in 仔.

The original packet records the pending state at intake. To replay it,
use `--proposals` with the [pre-review SQLite](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-81f26e754a1ffae1dcf32df585e0c0ac22c58701).
For the approved subset, use the corresponding current release and the
[pinned inputs](../README.md#frequent-non-jōyō-examples).

```sh
python -m scripts.build_priority_vocabulary manabi-kanji.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz | cmp - data/learner/card-vocabulary-priority.json
```

Replay checks the scene revision, JMdict entry and sense, ranks, ruby
segments, dictionary reading and sound lesson. An installation needs an
empty slot. On an already built database the displayed example must match
exactly. The manifest count `reviewedPriorityExamples` overlaps the two
cohort addition counts. Do not add it to the total.

### Finding words for the remaining cards

The [screening report](../data/coverage/priority-gaps-35147426.json)
starts with all 636 empty slots in the [December 26 snapshot](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-351474268659b3b86e9fbadba06ef655215dc86c).
To reproduce that report, use that SQLite with the same pinned reading
facts and JMdict archive used above. For an updated worklist substitute a
newer learner database and save the output separately.

```sh
python -m scripts.audit_priority_gaps manabi-kanji.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz
```

Each character gets the furthest stage reached by any spelling and reading
in the pinned inputs. A candidate can advance without agreeing with the
scene. For example, 仔細 passes the reading checks for 仔 while missing
the animal sense. The first applicable sense is a locator for review.

| Reason | Cards | What remains to check |
| --- | ---: | --- |
| noPair | 1 | Find the glyph in another spelling and reading source. |
| noUniqueSpan | 9 | Check for repeated glyphs, grouped ruby or ambiguous alignment. |
| noDictionaryMatch | 7 | Resolve the target span against a Japanese dictionary reading. |
| lessonConflict | 14 | Find a pair demonstrating the sound actually taught. |
| noModernPair | 23 | Check spelling, reading and sense restrictions in the selected JMdict edition. |
| outsideRankLimit | 221 | No qualifying rank in either sample. This says nothing about whether the reading exists. |
| needsReview | 361 | Check the scene, specific sense and current Japanese usage. |

The last group includes previously withheld pairs. The audit cannot approve
a word. The [follow-up decisions](../data/coverage/priority-review-2026-12-26.json)
add 13 ranked matches to existing stories and 21 previously withheld words to
independently reviewed new scenes. That left 602 empty slots. Across the
two passes, 73 Jōyō and 40 non-Jōyō additions were accepted. The remaining
22 of the 135 proposals were held at that point.

The `rankedCharacters` list points to the frozen screening report. For each
of those characters, the build checks the chosen spelling, reading, sense
and scene binding against that report. A change in rank never renews an
approval.

For 感 the speaker experiences an emotion, and 感じる gives the matching verb.
For 滲 the dye spreads through cloth. The spelling 滲む demonstrates
にじ with the written ending む. Kana spelling is common too.

The [follow-up story sample](../data/coverage/mnemonic-followup-35147426.json)
draws 24 characters from stories changed between 81f26e75 and 35147426.
Take the sorted Git paths, exclude the recorded characters, then call
Python's `random.Random(seed).sample(pool, 24)`. WaniKani had 14 exact
lessons and KanjiDamage had 10. The four sampled Koohii pages required
sign-in. The comparisons concern the clarity of the cue, with no
measurement of learner retention.

For 泣, both courses connect wetness to standing. Our puddle comes from
the tears, so the learner can work back from the water to crying. For 頑,
the courses use different cues for 頁. Here a hiker shakes their head at
every detour, making stubbornness visible at the trail’s starting point.

The receipt records eleven earlier scenes selected after rechecking their
bindings, including two follow-up corrections outside the draw. Independent
agent review approved 35 new scenes. The receipt records the revisions
that needed another pass. Only the final approved fingerprints appear
in the review ledger. For 蛭, the insect overhead cues 虫 while the
leech clings to an ankle.

### Choosing another word for the same sound

The lesson for 溶 uses 溶岩 (lava) to illustrate ヨウ. Its mnemonic
shows sugar dissolving in water. 溶解 (dissolution) gives the same
sound and lets a learner work back to the scene. The card now displays
溶解 and the component lesson keeps both words.

We screened the [fb7b14a4 database](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-fb7b14a4c8461686ae630354caad3f0c5e72fb0b)
for additional words in the same component’s reading pattern. An agent
[reviewed 57 cards](../data/coverage/sound-pattern-review-fb7b14a4.json)
with 196 eligible dictionary senses. The [18 approved decisions](../data/coverage/sound-pattern-choices.yaml)
cover Jōyō cards. The reviewer withheld 39 cards. For instance, 果汁
means fruit juice and the scene for 汁 shows soup.

To repeat the screening, use the earlier database and the
[pinned archives](../README.md#frequent-non-jōyō-examples).

```sh
python -m scripts.audit_priority_gaps manabi-kanji.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz --patterns
```

Compare each array with `locators` in the review. Each tuple gives the
one-based reading fact row, JMdict entry number and one-based sense.
The zero-based `choice` identifies the selected tuple. A null choice
keeps all the candidates out. Screening works on copies of the cards.
It cannot authorize a change to a lesson.

The build requires the same mnemonic revision and binding, a vacant
vocabulary slot and an active reading lesson on the exact stroke group.
It checks the sole existing example against `lessonPair` and the added
pair against the reading pattern, including target glyph, position,
aligned reading and global rank. Verification requires both examples
in order. `reviewedPatternExamples` is included in the cohort totals.
Use `build_priority_vocabulary --pattern` on the resulting release for
a byte comparison with the distributed asset.

#### Story review and public comparison

Three previously reviewed scenes earned fresh approval after checking
the same occurrence and meaning bindings. The scene for 倒 returns to
a collapsing shelf from 03ba6c35. The stories for 油 and 肝 from 825ca54d
use rainbow swirls on harbor water and a personal vow to stay dry.
The latter removes an overstatement about clearing every toxin.
The [fourteen drafts](../data/coverage/sound-scene-proposals-fb7b14a4.json)
were pending at that snapshot. The [follow-up](#matching-revised-scenes-to-words)
records the outcome for each one.

For an independent comparison of cue choices, Python
`Random("manabi-2026-12-26-sound").sample(sorted(characters), 16)`
drew 借蓮潮混溶落論煽悲課露吐肝汰慢褒 from the 57. We could inspect
15 public WaniKani lessons and 12 KanjiDamage lessons. Six Koohii
probes required sign-in. We compared cue choices without importing
wording or measuring retention.

* [WaniKani](https://www.wanikani.com/kanji/肝) and
  [KanjiDamage](https://www.kanjidamage.com/kanji/225-liver-肝) both
  draw on dryness for 肝. Our flesh cue for 月 also connects to the
  separately sourced formation lesson about 肉.
* For 溶, [WaniKani](https://www.wanikani.com/kanji/溶) uses a large
  wave and [KanjiDamage](https://www.kanjidamage.com/kanji/1522-melt-溶)
  uses liquid. Our water cue lets a learner visualize dissolution.
  The exact JMdict sense matters because 溶解 can also mean melting.

### Matching revised scenes to words

The [review record](../data/coverage/scene-review-ba217162.json) follows
14 proposed revisions and 21 more frequent non-Jōyō scenes from
[ba217162](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-ba2171622529d6c4ce700680144d00156911b899).
A different agent reviewed each author's work against the selected
meaning, stroke groups, labels and proposed word. Seven scenes changed
before final approval, including three from the original fourteen.
In 張 the archer draws the bow and feels their nerves stretch through
a long silence. 緊張感 describes that tension. In 紙 the pen catches
on a loose thread as the writer signs a surname, tearing the sheet.

The [new choices](../data/coverage/scene-choices.yaml) fill nine Jōyō
and twenty frequent non-Jōyō slots. Each locator in the review records
the one-based reading fact row, JMdict entry and one-based sense.
Ten words also pass the sound pattern checks above. 倫, 型 and 紙
retain their previous words with [renewed bindings](../data/coverage/sound-pattern-choices.yaml).
Three stories still have no card example. The available sense for 呷る
means gulping, while the knight in 呷 can only sip. The screened sense
of 尤も expresses degree, while the story for 尤 makes a safety measure
seem reasonable. 肝 retains its formation lesson on flesh. The sound
projection for 肝臓 would require a reading takeaway on 干.

To replay the new asset, use
[`build_priority_vocabulary --scenes`](../README.md#frequent-non-jōyō-examples).
The review file records the disposition at that point in time.
Current approvals and exact bindings live in the claim and choice YAML.

#### Public cue comparison

Using one Python `Random("manabi-refine-ba217162")` instance, sample ten
sorted characters from the 21 additional scenes, then six from the
sorted fourteen original drafts. The draw was 愾烏尤咥拗撼函呷嬲淹
and 悲踏肝港褒紙. We found seven WaniKani lessons and five KanjiDamage
lessons. All six Koohii probes required sign-in. The comparison covers
visible cues only. No competitor stories entered the collection.

* [WaniKani](https://www.wanikani.com/kanji/踏) uses foot, water and
  sun for 踏. Our foot lands in a birdbath during a garden waltz,
  connecting the final step to the dance sense of 舞踏.
* For 港, [WaniKani](https://www.wanikani.com/kanji/港) uses three cues
  and [KanjiDamage](https://www.kanjidamage.com/kanji/1555-harbor-港)
  uses water. The ferry follows a lane marked by buoys into the harbor.
  The direction of travel distinguishes 入港 from departure.
* [WaniKani](https://www.wanikani.com/kanji/烏) also uses a bird for
  烏. A single stolen fry gets the whole flock scrambling. That gives
  the learner a picture for the disorder in 烏合の衆.

### Revisiting held senses without changing a lesson

The [5c1aade2 snapshot](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-5c1aade286efbc1608700fc4f5ff22fe286a6383)
had 245 empty vocabulary slots with at least one ranked candidate.
The [review record](../data/coverage/revisited-review-5c1aade2.json)
accounts for all 245. An agent other than the author approved 86 revised
stories, including 64 with a [new word](../data/coverage/revisited-choices.yaml).
The other 22 stories keep their vocabulary slots open. The remaining
159 characters have no new approval from this review.

Rerunning the audit after [the new component lessons](https://github.com/ManabiIO/manabi-kanji-db/pull/167)
leaves 179 ranked candidates. Two of the earlier 245, 撥 and 葵, now
need examples that also match ハツ and キ. Their matching words
撥弦楽器 and 葵花 fall outside the ranking cutoff. The word for 廣
also changed screening categories. Its lesson still uses 廣告, but we
found no eligible modern pair for the card under the current rules.

The earlier decision remains in the [sense review](../data/coverage/priority-senses-3b12ec41.json).
For each new word, follow the one-based reading fact row, JMdict entry
and one-based sense back to its earlier hold. Check the story, spelling
and reading together. The learner sees the spelling and reading without
a sense number. An exact locator can still leave a learner guessing.

| Card | Decision | What changed |
| --- | --- | --- |
| 慕 | 恋慕（れんぼ） | At dusk the narrator longs for the dancer who stole their heart. The earlier longing for family missed the romantic sense. |
| 紀 | 世紀（せいき） | Thread binds a hundred years of diaries. The chronicle now covers a century. |
| 昂 | 昂揚（こうよう） | The reader breaks the letter’s seal and learns of an acceptance. Their spirits rise. |
| 蓑 | 隠れ蓑（かくれみの） | The raincoat makes its wearer invisible. Sense 3 supplies this particular garment. |
| 翠 | Withhold 翡翠（ひすい） | The story shows a kingfisher. The same spelling and reading can lead the learner to jade. |
| 羹 | Withhold 羊羹（ようかん） | The dessert would distract from the hot soup. |

For the 26 words with a sound lesson, the existing component example
must already supply the exact spelling, reading and kana aligned to
the character. The remaining 38 words require a card eligible for a
general example or a meaning card that withholds pronunciation.
Neither route adds a reading to a component. Replay with
[`build_priority_vocabulary --revisited`](../README.md#frequent-non-jōyō-examples).
A new approval must cite the story revision and binding. Recheck both
when a contributor edits the scene.

#### Comparing cues on the open cards

Using one Python `Random("manabi-5c1aade2-review")` instance, call
`sample(sorted(characters), 12)` on the Jōyō portion of the original
245, then the frequent non-Jōyō portion. The samples were 嫁諧慕混般梗何紀雌沸瞭弦
and 傅惣戮檀几隕楚辟誅杞翡嗟. We found ten public WaniKani lessons
and six KanjiDamage lessons. All were in the Jōyō sample. Six Koohii
probes required sign-in. This comparison concerns cue selection only.

* For 紀, [WaniKani](https://www.wanikani.com/kanji/紀) and
  [KanjiDamage](https://www.kanjidamage.com/kanji/722-century-紀)
  both connect string or thread to the self. A bound run of diaries
  lets us keep those cues and show the difference between a chronicle
  and a century.
* For 何, [WaniKani](https://www.wanikani.com/kanji/何) uses a leader
  and a lip ring. [KanjiDamage](https://www.kanjidamage.com/kanji/62-what-何)
  uses a person and possibility. Our masked visitor needs permission
  to enter. The demand for identification gives 誰何 a specific use.
* For 沸, [WaniKani](https://www.wanikani.com/kanji/沸) uses a large
  wave and a dollar. A kettle and a wager keep the scale small enough
  to see the water bubbling before it boils.

### Using the official example for the exact reading

The [table decisions](../data/coverage/joyo-table-choices.yaml) add 32
Jōyō examples to [5eb1f011](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-5eb1f011bebbca8576a1afcdb2576133486855a8).
Eleven cards had previously been held in the ranked sense review.
Those decisions still describe the earlier candidates. For 叙, the new
word is 叙述 (narration), which fits a reader giving an account of events.
The earlier 叙事詩 would require a clue for an epic poem. For 臼, 石臼
shows a stone mortar. 脱臼 means dislocation.

Only this selection can use the official example in place of a qualifying
rank in the Reader vocabulary check. Join the character and one-based
`readingOrdinal` to `official_joyo_main_table_reading`. Require the same
on or kun reading, an unindented row and a complete listed spelling.
The PDF and reading index references are pinned in the asset. Full kana,
the individual reading span and the modern sense need separate evidence.
Check them against the pinned reading facts, KANJIDIC2 and JMdict.
A missing rank makes no claim about how rare the word is.

The build also checks the reviewed story revision and text binding.
For example, 委嘱 fits a narrator commissioned to judge a contest.
An earlier draft entrusted someone with keys, which missed the sense of
assigning work. An independent agent reviewed the rewritten scene and
the exact example again. Fourteen of the 32 examples must also match
an active sound lesson. The manifest field `reviewedTableExamples`
counts a subset of the Jōyō additions. Use the [replay command](../README.md#frequent-non-jōyō-examples)
with `--table` to check the installed words.

After installation the gap audit found 549 empty priority cards.
The 134 Jōyō gaps include 90 with a ranked match to review, 30 outside
the samples, 12 conflicts with the sound lesson, one ambiguous span
and one without a modern dictionary match. The first 1,000 non-Jōyō
have 415 gaps, including 202 with a ranked match and 173 outside the
samples. Rerun the audit when component roles change.

### Checking what the insect represents

In fourteen revised stories, 虫 supplies an insect distinct from the animal
being recalled. For 蜘 a landing insect shakes the web and alerts the spider.
For 蛇 there is a buzz in one boot and a snake in the other. An agent reviewed
all fourteen and returned five for revision before approval.

For comparison we drew 詣冶煮祥租佳俸楷墳坂 and 蛇蠣蠍蜃蜥蝦 using Python
`Random("manabi-2026-12-26-animal")` and successive samples of ten and six
from the sorted initial 28 choices (the final 32 without 哺塁塑衷酪, plus 畝)
and the sorted fourteen characters 蠍蠣蚯蝦蛇蛟蛤蜘蝎蝸蚓蜃蛛蜥.
Eight WaniKani and two KanjiDamage lessons exposed a public mnemonic.
Six Koohii probes required sign-in. These are observations about cues,
without a retention study or any import of competitor stories.

[WaniKani on 蛇](https://www.wanikani.com/kanji/蛇) uses three cues including
an insect. Our second cue is “other”, so the two boots give that word a job.
[WaniKani on 煮](https://www.wanikani.com/kanji/煮) and
[KanjiDamage on 煮](https://www.kanjidamage.com/kanji/261-simmerstew-煮)
use different cues for the cook and the heat. In our revision someone
stokes the fire and the soup boils over onto the narrator’s boots. The
consequence makes the action easier to picture.

### Checking alternative senses

The [sense review](../data/coverage/priority-senses-3b12ec41.json)
covers the 327 empty cards that had a ranked match in the
[previous learner database](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-c7b92c0a190135249a1692a9b2cefdcc5cabc302).
We reviewed the current story text after the edits through 3b12ec41 and
checked the six restored stories against their final wording. Agent reviews
selected eight Jōyō and thirteen non-Jōyō examples. The remaining 306
decisions point to words or scenes that need more work. Another 221 cards
fell outside the frequency samples and 54 stopped earlier in the audit.

After projecting the sound lessons in 5eb1f011, 伍, 咽 and 沽 no longer have a
ranked pair that fits their lesson. The updated screening counts are 303
cards with a ranked match, 224 outside the samples and 54 with other gaps.
That left 581 gaps. Screening counts include previously rejected pairs.

Each `locators` tuple gives the one-based reading fact row, JMdict entry
number and one-based sense. The zero-based `choice` selects a tuple. A null
choice withholds every candidate for that character. To reproduce all 663
tuples from the previous database and the pinned archives, compare the
output below to each character’s `locators` array.

```sh
python -m scripts.audit_priority_gaps --senses manabi-kanji.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz
```

For 徐, walking slowly made 徐々に a better example than the earlier
proposal 徐行. For 又, the extra bridge fits the fourth sense of また.
For 油, 油断 means carelessness and leaves the oil unexplained. It stays
out. The two cards for 魑 and 魍 share the same sense of 魑魅魍魎, each
with its own reading span. An example illustrates a particular spelling
and reading. A common spelling can differ from the selected one.

Cross-check the proposed sound selections even when the last published
database shows no lesson. For 狗, the newer 句 lesson teaches ク as in
走狗. The family dog in the story fits いぬ, but that reading would not
illustrate ク. We withheld the example and kept the sound lesson.

The [comparison sample](../data/coverage/mnemonic-followup-3b12ec41.json)
uses the two recorded seeds. Sort the 327 characters by Unicode scalar
within each cohort and draw 12 with Python’s `random.Random(seed).sample`.
All eight exact WaniKani and five exact KanjiDamage matches were Jōyō.
Six Koohii pages required sign-in. No comparison text was imported.

For 縮, the two public lessons divide the right side at different levels.
Our card uses the whole inn as the place where washing makes a sweater
shrink. For 混, a shared family tea blend gives descendants a reason to
mix something with water. For 嘯, the wolf gives the howl an audible source
even without a public comparison. These are editorial judgments. The
sample does not measure recall.

### Naming a shape for a story

Use `mnemonic-visual-name` on every `claimText` binding for a nickname
specific to a scene. Cite the KanjiVG reference, group and complete stroke
set for each occurrence you use. Keep `visible-japanese-form` evidence on
the subject. A nickname can appear in several scenes if each occurrence has
its own binding. It stays out of general radical naming. For example,
[用 as a drying rack](../content/labels/visual-u7528-drying-rack.yaml)
helps tell a story about a second use for a household object. The ordinary
radical label remains available in 甬.

Trace a split group before counting props. In 頤, strokes 1, 2 and 7 form
one open crate. In 彗, two complete groups of four strokes give the comet
two antennas to pass between. The corpus audit flags explicit counts and
phrases such as “one open crate inside an open crate” for review.

## Checking the word against the scene

For 薄, a faint mist naturally suggests 薄い. That example would lose the
ハク sound lesson. The revised story climbs above the mist into thin air,
and 希薄（きはく）illustrates both the selected meaning and the reading.
For 福, check the **sense number** too. The first sense of 祝福 covers
a general blessing. The second has a specific religious context.

To reproduce [the seven substitutions](../data/learner/mnemonic-recall.json),
use the reviewed learner snapshot, the normalized facts and the December
JMdict archive described in the [vocabulary notices](../source-notices/VOCABULARY-EVIDENCE-NOTICE.md).

```sh
python -m scripts.build_recall_vocabulary manabi-kanji.sqlite japanese-reading-facts.json.gz JMdict_e-2026-12-25.gz | diff -u data/learner/mnemonic-recall.json -
```

Retain the prior pair when extending a sound lesson. Require the same
component group, default reading and exact ranked example in the existing
reading pattern. Grouped ruby for 果物 cannot establish which part belongs
to 果. The example 果実（かじつ）has a separate span for each character.

For [frequent non-Jōyō examples](../README.md#frequent-non-jōyō-examples),
check who performs the action. A horse galloping on its own misses the rider
in 馳せる（はせる）, sense 2. Likewise, 熾す（おこす）asks someone to light
a fire. Check the nouns just as closely. For 蟹（かに）, the crab
chases the insect represented by 虫. The cue and the animal are separate.

Independent agents reviewed the 286 selected examples against the scenes.
Eleven revised scenes received a further review of the exact wording and
glyph bindings. The offering in the story for 贄 stays without an example
because the selected JMdict sense is archaic. Recheck each binding when
the scene, selected meaning or lexical evidence changes.

In the second selection, independent agent review covered 301 additional
examples and the exact wording of 22 revised stories. The examples include
words seen in novels. Check the sense even when both the spelling and the
reading are familiar.

| Card | What to check |
| --- | --- |
| 痺 | The kneeling helper loses sensation in the shins. 麻痺（まひ）takes sense 2, numbness. |
| 洩 | Pulling the plug lets liquid escape. 漏洩（ろうえい）takes sense 2. Sense 1 concerns information. |
| 藁 | The threshed stalks become straw. Mown grass would point to hay. |
| 湛 | The reservoir holds a full supply through drought. Spilling over would cue 溢れる. |
| 躊 and 躇 | Both show 躊躇（ちゅうちょ）. The first character takes ちゅう and the second takes ちょ. |
| 楓 | Leave the example open. The card depicts a maple, while the lesson's 楓（ふう）is a sweetgum. |

The [example matches](../data/learner/mnemonic-examples.json) replace
135 general vocabulary choices and fill 105 empty slots after ranking. A word
can be common and have the right reading while still cueing an unrelated
sense. Compare the action in the scene with the word the reader will see.

| Story cue | Earlier choice | Selected word | Why it fits |
| --- | --- | --- | --- |
| 交 neighbors mingle | 交わす | 交わる（まじわる） | JMdict 1271700 sense 2 covers associating with people. Sense 1 concerns crossing. |
| 写 tracing paper | 写る | 写す（うつす） | Tracing the strokes produces a copy. |
| 参 attending a meeting | 参る | 参加（さんか） | The attendee takes part. |
| 収 weekly coins | 収まる | 収入（しゅうにゅう） | The tally tracks income. |
| 束 tied clippings | 約束 | 花束（はなたば） | The clippings form a bundle. |
| 楽 ice chiming in a tree | 楽しい | 音楽（おんがく） | The story recalls music. |
| 池 water from a spout | 電池 | 池（いけ） | The pond works as a word on its own. |
| 照 mirror and fire | 照れる | 照らす（てらす） | The mirror illuminates the map. |
| 率 ice cubes and herbs | 軽率 | 比率（ひりつ） | The two counts make a ratio. |
| 由 travel via a station | 理由 | 経由（けいゆ） | The cited source uses the same example for this sense. |
| 略 shortened field labels | 侵略 | 略称（りゃくしょう） | The mapmaker uses abbreviations. |
| 苦 tea made with old grass | 苦しい | 苦い（にがい） | The taste is bitter. |
| 親 spotting a parent in a crowd | 親しい | 親（おや） | The actor is a parent. |
| 都 a growing village | 都合 | 都会（とかい） | The scene contrasts the village and the city. |

The table shows the first 14 selections. The remaining 121 use the same
evidence checks. These cases explain the decisions a frequency ranking
alone cannot make.

* **Position or motion.** The oracle in 上 points above the bar.
  In 下 the oracle points below it. 上（うえ）and 下（した）
  name those positions. 上がる and 下がる would imply movement.
* **Whole object or related word.** In 亀 the shell walks away, so the word
  is 亀（かめ）, a turtle. A crack in the shell could suggest 亀裂. In 的
  the archer aims at a physical target, 的（まと）. A purpose, 目的, is
  a different kind of goal.
* **One example slot.** [WaniKani on 料](https://www.wanikani.com/kanji/料)
  includes 料理 and 料金. The rice in the ferry scene is payment for the
  crossing, so the example is 料金（りょうきん）. [Its 干 page](https://www.wanikani.com/kanji/干)
  includes both 干渉 and 干す. The socks drying on the line call for 干す（ほす）.
* **A spell or a curse.** [Kanshudo on 呪](https://www.kanshudo.com/kanji/呪)
  includes 呪文 and 呪う. [WaniKani](https://www.wanikani.com/kanji/呪)
  also includes 呪う. The words spoken by the stone mouth unlock a gate.
  Choose 呪文（じゅもん）for this spell. Nobody is being cursed.
* **Count the right thing.** [WaniKani on 匹](https://www.wanikani.com/kanji/匹)
  includes 一匹. Reader’s rabbit keeper now gets 数匹（すうひき）,
  “several animals,” in place of 匹敵, “to rival.” The evidence for
  数匹 supports ひき in that word. The counter changes sound in 一匹（いっぴき）.
* **Select the sense within the word.** The rope maker uses 麻（あさ）.
  JMdict entry 1524290 distinguishes the plant in sense 1 from fiber
  in sense 2. The story specifically uses the fiber. For 源 the river
  leads to 源（みなもと）, its source, instead of 資源, resources.
* **Check how something is carried.** The hand in 提 holds a lantern
  hanging down, as in 提げる（さげる）. The nurse in 担 carries a
  gosling in one hand. 担ぐ would put it on her shoulder. Leave that
  card for a joint story and word review.
* **Revisit the story.** [Kanshudo on 計](https://www.kanshudo.com/kanji/計)
  includes 計る and [WaniKani](https://www.wanikani.com/kanji/計) includes
  計画. For measuring a wrist, 測る is the usual spelling. Keep 計画 and
  review the proposed cycling route below. The same English gloss
  can hide a spelling distinction in Japanese.

### Check the Japanese word, including the sense number

* **Who makes the sound?** [WaniKani on 鳴](https://www.wanikani.com/kanji/鳴)
  includes both 鳴る and 鳴く. A train whistle can sound, 汽笛が鳴る.
  In this scene a bird makes the noise, 鳥が鳴く. The whistle is only
  a comparison. The example now gives 鳴く（なく）.
* **What sets the standard?** [WaniKani on 準](https://www.wanikani.com/kanji/準)
  includes 準備 and 基準. In the approved scene, pieces of ice conform
  to one outline. In the draft, a bird measures the water against its
  knees. 基準（きじゅん）gives the standard in both cases. 準備 means
  preparation. For a sequence of turns in 順 we chose 順序（じゅんじょ）,
  also on [WaniKani’s 順 page](https://www.wanikani.com/kanji/順).
* **Who won?** [Kanshudo on 覇](https://www.kanshudo.com/kanji/覇)
  includes 制覇. [WaniKani](https://www.wanikani.com/kanji/覇)
  also lists 覇者. The person wearing the belt is a sports champion,
  覇者（はしゃ）, JMdict 1470960 sense 2. For 兵, [the same course](https://www.wanikani.com/kanji/兵)
  has both 兵器 and 兵隊. The soldiers sharing an ax need 兵隊（へいたい）,
  entry 1506590 sense 2. 兵器 would describe equipment.
* **Which reading?** The stage mask in 面 is おもて, JMdict 1584680
  sense 3. This is a theatrical use. A search for 面 alone also returns
  つら for a face. The example carries its own reading so the two
  dictionary entries stay distinct.

### Giving a card its first example

We found 204 empty cards with a two-kanji Jōyō example that also passed
the dictionary, furigana and top-50,000 frequency checks. For 105 of
those cards we selected a word after reading the scene. For example, the
dog’s radio loses its signal in 圏, so the card shows 圏外（けんがい）,
“out of range.” The scene for 旬 groups the first ten days of the month.
[WaniKani’s 旬 lesson](https://www.wanikani.com/kanji/旬) includes 上旬,
中旬 and 下旬. Only 上旬（じょうじゅん）names the part of the month
shown in that scene.

Two pairs of cards share an example. The reading offset counts kana from
zero. It points to the part of the word that belongs to this character.

| Example | First character | Second character |
| --- | --- | --- |
| 凹凸（おうとつ）, unevenness | 凹, the dip, おう at 0 | 凸, the bump, とつ at 2 |
| 胃腸（いちょう）, stomach and intestines | 胃, stomach, い at 0 | 腸, intestines, ちょう at 1 |

[Kanshudo on 凹](https://www.kanshudo.com/kanji/凹) and
[凸](https://www.kanshudo.com/kanji/凸) both include 凹凸.
[WaniKani on 胃](https://www.wanikani.com/kanji/胃) and
[腸](https://www.wanikani.com/kanji/腸) both include 胃腸. The readings
above come from the project’s pinned Japanese lexical sources.

The reading alone can give a false match. The scene for 脊 follows a
skeleton bending. 脊髄 names the spinal cord, a different structure.
The illustration for 伐 shows felling a tree. The available words
征伐 and 殺伐 do little to recall that action. We left both cards open.

The original evidence stays in the database. Each entry records the
previous pair or `null` for a new slot. The builder checks this against
the six vocabulary assets and verifies the approved reference, selector,
text revision and word reading. Reassess the match whenever the story
changes, even if its dictionary meaning stays the same. The first pass leaves
sound lessons and donor examples alone.

### Checking the inherited words against the current stories

The [second pass](../data/learner/mnemonic-context.json) revisits 83 inherited
examples and 43 ranked choices, and adds 14 first examples. Read the story
before selecting a reading. Then check the sense of the word with that reading.

| Cue in Reader | Earlier example | Selected example | What the learner can recover |
| --- | --- | --- | --- |
| 目 peeking through a shutter | 目的 | 目（め） | An eye. The compound means “purpose.” |
| 社 altar under the pines | 社会 | 社（やしろ） | A Shinto shrine. |
| 間 sunlight between gateposts | 人間 | 間隔（かんかく） | The interval during which the light passes through. |
| 空 carving a hole | 空気 | 空（から） | The empty space. The same spelling read そら means “sky.” |
| 月 one full lunar cycle | 月曜 | 月（つき） | Sense 2 counts a month. Sense 1 names the moon. |
| 休 cyclist leaning against a tree | 休日 | 休む（やすむ） | Sense 2 covers taking a break during a ride. |
| 載 journal printing a report | 載る | 載せる（のせる） | The journal publishes it, JMdict 1600270 sense 9. The report itself appears in print, 載る. |
| 那 shutters closing on the final sound | 旦那 | 刹那（せつな） | The entire word means an instant. 那 supplies the final な. |
| 聞 ear inside a gate | 新聞 | 前代未聞（ぜんだいみもん） | The last two kana demonstrate モン shared with 門. 新聞 uses ブン. |
| 篤 horse refusing food | — | 危篤（きとく） | The compound describes a critical medical condition. |

The spelling and reading are the only example fields sent to Reader. A pinned
sense lets reviewers check a selection. A dictionary lookup may still show
other senses. For the 246 cards with a default sound and a vocabulary
example, check that the kana aligned to this character demonstrate that sound.
A sound elsewhere in the word cannot satisfy this check. For an inherited replacement,
check the old pair against the donor archive before projection. During
verification, reconstruct all 118 original pairs from unchanged examples
and the recorded prior pairs and compare their digest with the donor pin.
Each replacement still occupies one slot.

### When the character itself is the word

The [third pass](../data/learner/mnemonic-readings.json) adds 38 first
examples, replaces 44 words and checks 27 unchanged inherited pairs. The
earlier search required the complete word in the Jōyō example column.
That can miss common words such as 駅（えき）. For the 82 new selections,
check every character’s reading against both an unindented Jōyō row and
KANJIDIC2. JMdict supplies the word and sense. Require a unique furigana row
and a Jiten global rank of 50,000 or better. The official reading alone
cannot establish that the character works as a word.

| Scene | Selected word | Editorial decision |
| --- | --- | --- |
| 象 lifting a pig | 象（ぞう） | The animal is the elephant. 対象 uses しょう and means a target or subject. |
| 表 showing shirt sizes | 表（ひょう） | The object is a chart. おもて would suggest a surface. |
| 度 reading a thermometer | 度（ど） | JMdict 1445160 sense 1 measures degrees. Sense 2 counts occurrences. |
| 気 in the frosty morning | 空気（くうき） | The character contributes き in the word for air. 天気 refers to weather. |
| 情 feeling sympathy | 同情（どうじょう） | 情報 also uses じょう but means information. The blue component has no default reading lesson here. |
| 銅 metal shavings | 銅貨（どうか） | A copper coin gives the material and the exact ドウ example in the sound lesson. 銅像 means a bronze statue. |
| 蜜 in a honeycomb | 蜜（みつ） | The comb holds honey, sense 2. Sense 1 is nectar. |
| 礼 bending at the altar | 礼（れい） | Sense 3 is a bow. Sense 1 expresses thanks. |

For the 27 retained examples, preserve both the spelling and the reading.
Check only the target character against KANJIDIC2. For instance, in
学校（がっこう）the lesson for 校 needs こう at offset 2. The changed sound
of 学 does not give 学 a new dictionary reading. The archive check
still reconstructs the full word and its reading.

The accompanying story review keeps the original component bindings.
For 脈 the wrist pulse is felt over an artery. The earlier draft in
`982540cd` connects branching vessels beneath the flesh to that pulse.
For 甲 the tail protrudes below the square shell. Compare 由, where the
line projects above it, and 申, where it projects at both ends.

Reproduce all three passes using the
[lexical archives](../README.md#vocabulary-on-the-kanji-card).

```sh
python -m scripts.build_mnemonic_examples LEARNER.sqlite ARCHIVE_DIRECTORY | cmp - data/learner/mnemonic-examples.json
python -m scripts.build_mnemonic_examples LEARNER.sqlite ARCHIVE_DIRECTORY --context | cmp - data/learner/mnemonic-context.json
python -m scripts.build_mnemonic_examples LEARNER.sqlite ARCHIVE_DIRECTORY --readings | cmp - data/learner/mnemonic-readings.json
```

### Reviewing the proposed replacement stories

The [contrast candidates](../content/candidates/contrast) remain outside
the learner export. Check the 45 visual labels before approving stories
that use them. Each label cites its dictionary or radical source and the Japanese
stroke groups where it appears. A visual cue alone makes no historical
claim. When accepting a replacement, retire the previous approval for that
character and locale so the learner still gets a single story.

* **Action.** Cover the word. In 入る the narrator enters the tent. In 抜ける
  a strip slips out on its own. In 割れる the roof splits before the knife
  touches it. Check who makes the action happen.
* **Components.** Compare 筆, 箱 and 等. The bamboo handle carries the brush,
  the bamboo lid hides all but one eye and two bamboo poles hold the temple
  banner level. The lower part should still distinguish the three.
* **Competing images.** In [朦](https://www.kanjipedia.jp/kanji/0006736300)
  the moon barely lights the grass. In [朧](https://www.kanjipedia.jp/kanji/0007374600)
  haze hides the boundary between a dragon and the moon. In
  [朔](https://www.kanjipedia.jp/kanji/0002569400) the new moon starts the
  lunar month. Keep flesh for body imagery where it helps, as in 肌.
* **Lookalikes.** Compare 萌 with 蒔 and 吼 with 哮. Ask a reviewer to
  identify the distinguishing parts from the story before showing the glyph.
* **Count the cues.** In 計, 言 supplies a word and 十 marks the tenth
  stop. Choosing the 口 inside 言 would highlight three strokes twice
  and leave 十 untouched.
  In 箋, check that the two spears pinning the letter paper highlight separate 戈 groups.
* **Meaning in context.** [WaniKani](https://www.wanikani.com/kanji/篤)
  and [Kanshudo](https://www.kanshudo.com/kanji/篤) both list 危篤. The
  horse that can barely raise its head cues serious illness more directly
  than a caretaker taking a job seriously. In 飼, keeping a kitten means
  taking responsibility for feeding it every day. That gives the decision
  in 飼う more weight than a single meal would.
* **A model for others.** [Kanshudo on 範](https://www.kanshudo.com/kanji/範)
  includes 範囲. [WaniKani](https://www.wanikani.com/kanji/範) includes
  both 範囲 and 模範. A car approved as the example for later cars
  illustrates 模範（もはん）. 範囲 means scope.
* **Partial matches.** The farmers in 籍 record their membership in a
  book. 書籍 names a book. It cannot by itself teach membership. In 顧
  the adviser is 顧問. The learner must still get “look back” from the
  action in the story. The word comes from a separate sound lesson.

### Check the drawing and the Japanese usage

* In 嫌, check the whole 兼 on the right. Juggling two jobs
  concurrently explains the woman’s frown. In 頂, the last city
  block gives the hiker a starting point. His head clears the fog
  at the summit.
* In 筋 check the six strokes of 肋 against the rib braced against
  bamboo. In 管 the bureaucrat controlling the irrigation uses all
  eight strokes of 官. In 籍 the farmer’s plough is 耒, with six
  strokes. A tree label would explain only four of them.
* In 頃 the page shows the speaker as a baby, as in 子供の頃, “when I
  was a child.” JMdict 1579080 sense 1 distinguishes the suffix ごろ,
  as in 七時ごろ, “around seven o’clock.” For an approximate duration
  such as twenty minutes, use 二十分くらい.
* Read 瑠璃 aloud as るり. The second kana belongs to 璃. Both
  characters select lapis lazuli. In 瑠 the blue gem can detain
  visitors at a display. In 璃 the rare beast is carved from the
  blue gem and the necklace is jade. Check that a learner can tell
  which material the compound names.

### When the smaller shape gives the wrong hint

**頁 and 貝.** In 頭, 顔 and 額, all nine strokes on the right belong
to 頁. The seven-stroke 貝 inside it led to three shell stories. The
[WaniKani lessons for 頭](https://www.wanikani.com/kanji/頭),
[顔](https://www.wanikani.com/kanji/顔) and [額](https://www.wanikani.com/kanji/額)
reuse a single component for the full right side. We checked the extent of
that component and chose our own cue from Japanese radical data.

In 頭 a burst beanbag spills beans on your **head**. In 顔 a lad
lifts his head so a painter can sketch his **face**. In 額 a visitor
bumps his **forehead**. In 顎 shouting through twin megaphones makes
you jut out your **jaw**. Check the whole 咢 on the left of 顎.

The “head” label selects one of two meanings in row 280 of
[Kanji Alive’s Japanese Radicals](https://kanjialive.com/credits/)
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
[Unicode radical 181](../sources/CJKRadicals-17.0.0.txt) maps ⾴ to 頁.
KANJIDIC2 gives “page” and “leaf” for the standalone character. The
stories use “head” in 題 for the position of the debate topic at
the head of the agenda. In 頃, 顕 and 類 a page does useful work.
Clip the page to a rack in direct sun in 顕 to see letters appear.
These fictional uses do not determine a component’s historical role.

**王 and 玉.** The lessons from [WaniKani on 理](https://www.wanikani.com/kanji/理) and
[現](https://www.wanikani.com/kanji/現) use the standalone 王 cue.
Reader explains the jade connection on both cards. Check the drawn
王 against the exact group with `original="玉"` in KanjiVG. Some
stories select that original form through an explicit crosswalk.
A group’s original form alone cannot tell us which story to use.

* Compare 珀 and 皇 with their answers hidden. Both contain 王 and 白.
  In 珀 the white jade tray brings out the color of the amber. In 皇
  the white robe is above the king. The emperor wears it.
* In 班 a camp squad recognizes its knife by two jade inlays.
  In 斑 two jade plaques frame letters. A smudge rubs off, while
  the spot stays. Highlight the two groups separately and check
  what stands between them.
* Compare 琥珀, 珊瑚 and 瑪瑙 in pairs. The jade clasp frames an
  amber tiger. The foreign divers bring branching coral. The horse
  splits a pebble to expose bands of agate. Hide the material name
  and use the color, shape or texture to recover it.
* In 環 a ring slips off a finger. In 璧 protect a flat ring of
  jade from scratches. Check the flat shape against the selected
  Kanjipedia sense before shortening the scene.

The corpus report lists `meaningConflicts` when a story uses “king”
on a 王 group Reader explains as jade or “page” on a 頁 group it
explains as head. Compare the exact group ID. A sound clue or a
meaning on a different group gives no reason to change the story.

### Recognizing a whole jar or a whole ghost

On 酌, 酬 and 酵 start with the same seven strokes of 酉. The label
“sake jar” selects one meaning from row 252 of
[Kanji Alive’s Japanese Radicals](https://kanjialive.com/credits/)
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
Unicode radical 164 links ⾣ to 酉. The vessel can hold something else.
The lids come off a row of reused jars in 酪 to reveal dairy products.

* In 酌 the finger hooks the handle and a single drop lands on the cloth.
  In 酬 the potter pays a **reward** for three days of work. The painter
  marks each day with its own dot. Check all three groups against the
  Japanese drawing. Both [WaniKani](https://www.wanikani.com/kanji/酬)
  and [Kanshudo](https://www.kanshudo.com/kanji/酬) include 報酬, the
  example on this card. The approved scene has the customer repay a debt.
* In 酵 the old man and child listen to fermentation. The visible 耂
  has four strokes. KanjiVG gives 老 as its original form. The same two
  people appear in 孝 and 教, where the child helps a parent sit down
  or learns to draw. Only 酵 includes the jar.
* [WaniKani on 魂](https://www.wanikani.com/kanji/魂) and its lesson on
  [酵](https://www.wanikani.com/kanji/酵) use recurring components.
  Compare the full ten strokes of 鬼 across 魂, 魄 and 醜. The spoken
  secret in 魂 and white ghost in 魄 cue different images for a soul.
  In 醜 the distorted reflection of a ghost in a jar supplies the
  adjective “ugly.” The cue applies to a fictional image.
* In 魅 the ghost paints a short stripe across the treetop. Compare
  the stripe in 未. The Japanese drawing nests 木 inside 未. The tree
  label covers the four strokes of 木 and the stripe cues the first
  stroke of 未. That stroke has no label of its own.

In 酸 the judge puckers after a sip. 酸味（さんみ）names that sour
taste, while the earlier 酸素 means oxygen. In 魔 the example comes
from a sound lesson, so we kept 邪魔（じゃま）. A single demon
under a hemp curtain blocks the doorway. The ten strokes of 鬼 match
Reader’s meaning label for this group. “Demon” comes from row 295 of
[Kanji Alive’s Japanese Radicals](https://kanjialive.com/credits/),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Unicode
radical 194 links ⿁ to 鬼.

For standalone 鬼（おに）, the pinned word is JMdict 1224190 sense 1,
an ogre or demon. A spirit of the dead belongs to sense 2. The draft
selects the KANJIDIC2 meaning “devil.” The scarecrow in a private rice
field sprouts human legs. A horn sweeps to the left through its hat.
All ten strokes have a cue. Keep “ghost” as a fictional visual label in
the soul stories, where it helps distinguish a visit from the dead.

### Checking the order and number of shapes

Cover the character and ask what to draw first. In 呆 the mouth gapes in
amazement as the apples bite the tree. Drawing the mouth below the tree
would give 杏, where an apricot goes from the tree into a mouth. Check
the order even when the two stories use exactly the same labels.

For repeated cues, follow each highlighted group to its actual strokes.

| Drawing | What to check |
| --- | --- |
| 形 | The first 干 covers strokes 1–3. KanjiVG marks the other 干 as partial. It contains only stroke 4, a vertical line. Leave that stroke unlabeled. The clay dries once and 彡 supplies the brush hair. |
| 栞 | Two complete 干 groups cover strokes 1–3 and 4–6 above 木. A pair of dry maple leaves becomes a bookmark. |
| 衷 | The first part of 衣 contains one stroke. Keep it with the remaining part of the same garment. |
| 晶 and 唱 | Three suns appear in the crystal. In the chant, the mouth replaces one sun and the two remaining suns mark morning and afternoon. |

The validator and the learner audit check for a single partial stroke
bound as an additional copy of a complete multi-stroke form. Check the
descendants of an SVG group even if the group itself has no direct strokes.
Groups marked with `part` are handled together by the split-component check.

### Shortening a scene

Hide the answer and check what explains it. On 酔, a drunk friend counts
ten jars when there are only nine. Keep the painted jar on the apron. It
explains the extra count. On 確, keep the click when the bird taps a grape.
That sound confirms the fruit is made of stone.

Check the number of objects before cutting repeated words. In 州, three
separate ink drops mark a map along a single river. The six stroke groups
supply four objects. In 歪, the two parts of 正 give one instruction to
correct the warped shelf. In 灌, two hungry mouths open under one bird.

### Screening every English story

After validating the repository and qualifying the learner database, run
the [corpus check](../scripts/audit_mnemonic_corpus.py) with the same
[lexical archives](../README.md#vocabulary-on-the-kanji-card) used by the build.
For snapshots with non-Jōyō additions, keep the December JMdict archive as
`JMdict_e-2026-12-25.gz` alongside October’s `JMdict_e.gz`. The two archives
can assign different numbers to the same sense.

```sh
python -m scripts.audit_mnemonic_corpus LEARNER.sqlite ARCHIVE_DIRECTORY --summary-only
```

Omit `--summary-only` to inspect any character. Each record includes the
approved text, target citation, drawing groups, labels, uncovered strokes
and example if present. A replacement appears alongside the approved
scene. For both versions, compare the fictional label with the same
group’s meaning when Reader supplies one.

Use `over24Words` to find the longest scenes first. The per-story
`length` field reports whitespace-separated words, visible objects and
the suggested maximum from the [editorial guide](../CONTRIBUTING.md#style-guide-for-concise-memorable-stories).
The `aboveSuggestedMaximum` count uses 14 words for one or two objects
and 18 for three or four. The guide sets no maximum for five or more.
These flags prompt a recall check. Keep details that distinguish a
meaning or account for a visible shape.

The screen checks for empty or duplicate scenes, the answer character
in the story, missing or split groups, strokes bound twice, mismatched
forms and incorrect reading spans. It treats repeated shapes such as
the two 幺 in 幾 as separate occurrences. A small number of bound strokes
is a reason to read a scene, not grounds to reject it.

| Earlier English corpus screen (3,636 stories) | Approved |
| --- | ---: |
| Stories | 3,636 |
| Cited component occurrences | 8,197 |
| Distinct visual labels | 908 |
| Cues with a meaning on the same group in Reader | 1,269 |
| Strokes covered out of 41,787 | 41,116 |
| Stories with less than a quarter of the drawing bound | 0 |

The audit resolves 3,408 targets in the pinned KANJIDIC2 2026-332 XML.
It preserves citations for 137 earlier KANJIDIC2 targets, two Kanji Alive
targets, 88 Kanjipedia targets and one Nipponica target. These 228 require
checking against their own editions. A gloss at the same position in a
different edition cannot verify the original wording.

The 1,800 examples in that screen use 1,744 distinct spelling and reading pairs. Each
pair has an eligible JMdict entry and one matching JmdictFurigana row.
The audit checks the exact selected entry and sense, furigana row number,
kana and offset for every example. A valid pair can still illustrate the
wrong sense. A reviewer must compare the word with the scene.

### Reading the scenes flagged by the drawing check

The first 147 proposals addressed 17 of the 78 stories with few bound
strokes. We read the remaining 61 with their drawings. A second check
also caught 齬 because its “I” and “person” labels competed with 俄.
A tooth out of line in the apple bite now uses the entire 齒 in 齬.
The startled person facing a mirror in 俄 has 亻 and 我.

* **A single missing line.** In [鳴](https://www.wanikani.com/kanji/鳴)
  the bird calls. Compare the upper body of 鳥 with 烏 in
  [嗚](https://www.kanshudo.com/kanji/嗚), where the crow returns to
  an empty chair. The mourner tries to speak and weeps. The public
  examples 鳴く and 嗚咽 help distinguish the sounds.
* **Hunger and food.** [WaniKani on 飢](https://www.wanikani.com/kanji/飢)
  includes 飢える and 飢餓. [Kanshudo on 餓](https://www.kanshudo.com/kanji/餓)
  also includes 飢餓. For 飢 the table has less food each night. For 餓
  the narrator tries to call out “I do!” but is too weak. In 飯 the
  cook reverses the bowl to leave a dome of cooked rice. The same
  eight strokes of 飠 anchor all three. The labels use 食, the original
  form recorded on each of those exact groups.
* **Two endings.** A badger appears at a boundary in both 墾 and 懇.
  Soil below leads to clearing farmland in 墾. A heart-shaped biscuit
  below leads to a cordial welcome in 懇. The cover in 覆 protects a
  piano each time rain interrupts practice. Lifting it lets the pianist
  resume, 復. The drawing records 襾 as the original form of 覀 here.
* **Usage.** [WaniKani](https://www.wanikani.com/kanji/幽) and
  [Kanshudo](https://www.kanshudo.com/kanji/幽) include 幽霊. The draft
  selects “faint” for 幽 and shows the path through the ghost. In 表
  the letters on the clothing chart represent sizes, connecting the
  chart to 表す. In 前 the place card with a name sits in front of the
  knife. 名前 supplies a reading, while the position comes from the scene.

The boundary, cover, badger and fighting labels use rows 214, 223, 236
and 292 of [Kanji Alive’s Japanese Radicals](https://kanjialive.com/credits/)
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
The tests check their symbol identities and Unicode radical numbers
138, 146, 153 and 191. These are visual cues for fiction.

Four proposals still fall below a quarter. In 氷 the dot sits at the
upper left of the splash. KanjiVG splits 水 across two groups. In 年
the leftward sweep clears snow from three horizontal year marks. In
衰 the peg above a rail and the rip across the coat distinguish the
shape. In 飛 the tail sweeps left and two wings with paired feathers
sit on the right. The extra details belong to the scenes. The highlights
stay on the groups the drawing can support.

### Reproducing the comparison

Run the project validator first, then compare the local drafts with a
qualified learner database. The comparison leaves all stored claims intact.

```sh
python -m kanjidb validate
python scripts/audit_mnemonic_cues.py LEARNER.sqlite --compare-candidates --summary-only
```

Omit `--summary-only` to read both versions and see the example word,
exact group IDs and labels. A `meaningLabel` beside a proposed cue comes
from the same group in Reader. A sound label or a group nested inside
that group cannot supply this field. Compare the images even if two
labels differ only slightly. A tree in 格 can be a useful visual cue
alongside a wood label.

We checked the 209 proposed replacements against all 3,136 English stories.
In the approved set, 134 of those 209 had the same ordered sequence of visible
forms and label IDs as at least one other character. Substituting all the
drafts in memory leaves eight such cases. Repeated occurrences count
separately. This check ignores unbound strokes, so the next step is to
compare the scenes.

| Characters | What distinguishes the proposed scene |
| --- | --- |
| 計 and 訊 | Both have 言 and 十. Stop ten on the route plan has a single word beside it. The detective in 訊 asks a ten-word question. |
| 固 and 古 | The candy hardens in a square mold. The tortoise’s birthday candles have no frame. The outer 囗 in 固 is split across two groups, so only the intact 十 and 口 receive labels. |
| 司 and 否 | The line above the director’s mouth jumps when the director speaks. The witness’s denial prompts a line through a statement. |
| 本, 未 and 末 | Look for the short mark near the base, the short stripe at the top or the wide upper branch. All three use the same tree label. |

The comparison also checks the forms alone and the English labels
alone in any order. It keeps repeated occurrences. Counts below include
only the reviewed characters, even when the other story is outside the
review set.

| Same cues as another story | Approved | With drafts |
| --- | ---: | ---: |
| Forms and label IDs in order | 134 | 8 |
| English labels in any order | 146 | 8 |
| Visible forms in any order | 140 | 11 |

Read `sameFormsAnyOrder` and `sameLabelsAnyOrder` to see the other
characters too. A full group can resolve a misleading similarity. With
just food and mouth, 飼 competes with 喰 and 餉. The shelter director
in 飼 now uses the whole 司. By contrast, 月 and 艹 still occur in
both 朦 and 臓. The moon in the first scene and flesh in the second
give learners different ways to recall the same visible shape.

Together the proposed groups cover 2,333 of 2,641 strokes, compared with 1,094
in the corresponding approved stories. All 24 jōyō characters with a
non-root 竹 group in this drawing set would gain a bamboo cue. The
[candidate tests](../tests/test_mnemonic_candidates.py) check the 45
new labels against their sources and drawings and catch overlap.
These comparisons measure the coverage of the drawings. They cannot
establish a learning advantage.

These checks draw on the teaching approaches described by
[Kanji Damage](https://www.kanjidamage.com/) for distinguishing similar
forms, [WaniKani](https://knowledge.wanikani.com/getting-started/how-wanikani-works/)
and [Kanshudo](https://www.kanshudo.com/how-to-master-the-kanji) for reusable
components, and [Migaku](https://migaku.com/blog/japanese/how-to-learn-kanji)
for learning through vocabulary. [Kanji Koohii](https://kanji.koohii.com/)
illustrates the value of considering alternate scenes. The drafts use
original wording and imagery. Comparing these methods does not measure
learner retention.

## Comparing a story with Reader’s kun example

Read the [example word](../data/learner/card-vocabulary-kun.json) with its
okurigana and check the selected JMdict sense. Ask who does what in the
story. With 負ける, the narrator loses the contest. With 関わる, the
neighbor gets involved. A scene where the narrator defeats a rival or
recruits a neighbor would reverse the learner’s point of view.

A character can support several useful stories. [WaniKani’s 断 lesson](https://www.wanikani.com/kanji/断)
emphasizes cutting off, which fits 断つ. Reader’s example is 断る. We kept
the rice and ax, then made the diner refuse the offer to cut the rice ball.
[WaniKani’s 分 lesson](https://www.wanikani.com/kanji/分) leads with “part”.
In the current scene the knife divides a pizza into eight wedges. Reader
now shows 分ける（わける）, the action that gives each friend a part.
The earlier example 分かる（わかる）means “to understand.”

The [December 12 review](../data/coverage/mnemonic-kun-meaning-review-2026-12-12.json)
records the 13 revised stories, exact KANJIDIC2 meanings and word sense
locators. The match can be partial. For 申す, “have the honor to” supplies
the formal register while the speaker bows and says the introduction.
The phrase alone would leave the act of speaking unclear.

## Checking a meaning against a compound

Read the [compound](../data/learner/card-vocabulary-compound.json) first.
What does this character contribute to the word? Then check whether the
scene brings that meaning to mind. The [December 12 review](../data/coverage/mnemonic-compound-review-2026-12-12.json)
records the previous selector, the new one and the dictionary sense for
each example.

**才 and 歳** both had stories about birthdays. [WaniKani on 才](https://www.wanikani.com/kanji/才)
includes both age and 才能. Reader’s example is 才能（さいのう）, so the
singer now performs a whole opera from memory. The microphone stand
still cues the strokes. 歳 keeps the birthday and height marks.

**透 and 排** both had plausible meanings that sent the learner toward
another word. [WaniKani on 透](https://www.wanikani.com/kanji/透)
includes 透明, and [its 排 entry](https://www.wanikani.com/kanji/排)
includes 排除. For 透 the narrator walks into glass so clear that grains
are visible through it. For 排 one hand holds a gate whose two rows of
teeth keep beetles out. A straight row of blocks would cue 排列 instead.

### Giving repeated shapes different jobs

[WaniKani on 営](https://www.wanikani.com/kanji/営) emphasizes management.
[Kanshudo on 営](https://www.kanshudo.com/kanji/営) lists 経営, Reader’s
example. To distinguish 営 from 売, ask what changes after the scene.
Selling the last peaches empties a stall. Counting the customers waiting
before dawn changes the bakery’s opening hours. The two mouths in 営
have separate roles. One counts the queue and the other announces
the decision.

The [same review](../data/coverage/mnemonic-institutions-review-2026-12-12.json)
also covers 院. [WaniKani on 院](https://www.wanikani.com/kanji/院)
gives “institution” and includes 病院, also listed by
[Kanshudo](https://www.kanshudo.com/kanji/院). The hill and roof locate
the hospital. Its wards and departments work together as one institution.

### Choosing a meaning for a compound

[WaniKani on 編](https://www.wanikani.com/kanji/編) leads with knitting
and includes 編集. [Kanshudo](https://www.kanshudo.com/kanji/編) also
lists 編集. Reader’s example is 編集. The thread can serve
both meanings. Pinning pages to a door and tracing the plot in thread
makes the effect of editing visible when one chapter comes out.

[WaniKani on 俳](https://www.wanikani.com/kanji/俳) teaches haiku and
lists both 俳句 and 俳優. Reader’s example is 俳優, also listed by
[Kanshudo](https://www.kanshudo.com/kanji/俳). Compare the two rows of
teeth in 俳, 排 and 扉. In 俳 the teeth give an actor two grins.
In 排 they keep beetles from passing through a gate. In 扉 they serve
as handles on a dentist’s door.

[Review decisions and example words](../data/coverage/mnemonic-expanded-review-2026-12-12.json)

## Checking a citation against the right character

The Kanjipedia reference ID combines the entry number with the code point
of the character being taught. Check both. The [entry for 淵](https://www.kanjipedia.jp/kanji/0000460700)
also supports the variant 渕. A search for the headword alone would miss
that connection. The [entry for 奈良漬](https://www.kanjipedia.jp/kotoba/0005372000)
uses the place name 奈良 and gives the story for 奈 its context.

The validator compares the ID with the character, the entry path with
the URL, and the selected passage with the registered locator. The
Nipponica family name citation is limited to 劉 and its registered
passage. These checks establish which passage the author selected.
A reviewer still has to read it and assess the meaning.

## Comparing stories that use the same cues

Run the audit against a qualified standalone learner database. To compare stories
that bind a 土 group explicitly marked on the left in KanjiVG, use

```sh
python scripts/audit_mnemonic_cues.py dist/manabi-kanji.sqlite --form 土 --position left --summary-only
```

Omit the filters to include all English character stories. Omit `--summary-only`
to see the story, ordered labels, group IDs and strokes outside the bound groups.
Both filters apply to the same occurrence. A 月 shape keeps its displayed form
even when its label refers to flesh. The comparison uses the ordered pairs of
visible form and label claim ID. It compares only the selected stories
and counts a stroke once even when nested cues overlap.

`boundGroups` counts the exact groups. `cueObjects` counts a split shape
once, at its first bound part. In 束 the brush leaves 木 to draw 口 and
then returns to 木. The comparison now finds 杏 as another tree and
mouth scene. Filters still see both parts of 木. Interleaved sets with
different KanjiVG numbers stay separate, as do the two whole trees in 林.
If parts of one shape cite different labels, the audit reports the conflict.

Check the nickname against the highlighted shape. In 傘 each 从 group
shows two hikers, one pair on either side of the shaft. In 朝, the box
between crossbars on the left suggests a lamppost. In 鱗 a firework
reflects off the fish’s scales. These are invented visual cues. Keep any
claim about formation or meaning in its own evidence record.

A shared sequence is a reason to read the scenes side by side. A distinctive
gesture, a short stroke, or a contrast in viewpoint may already separate them.
The bound stroke count tells you which part of the drawing the review covers.
It does not measure how well a person will remember a character.

### Looking beyond stroke order

```sh
python scripts/audit_mnemonic_cues.py dist/manabi-kanji.sqlite --neighbors 束
```

This shows the selected story and direct matches on either visible forms
or English labels in any order. Repetitions matter. In 呆 the mouth sits
above the tree. In 杏 it waits underneath. In 束 it wraps around the
middle. Looking only at the first two strokes or reading a list of props
can hide a useful difference. Check a scene against the actual positions.

A visible shape can also have a different label form. For example, in 久
and 角 the drawing shows 𠂊. KanjiVG gives 勹 as its original form. A draft
can use the sling label for 勹 when the mapping cites that attribute, the
right drawing and both codepoints. The comparison keeps 𠂊 as the visible
shape and checks the complete stroke selector.

The [shared cue review](../data/coverage/shared-cues-2026-12-29.json)
covered 123 stories in 54 ordered groups. The first pass changed 30
scenes. An independent agent then reviewed all [54 alternatives](../data/coverage/shared-cue-proposals-2026-12-29.json)
against the previous scenes, drawings and targets. The
[decisions](../data/coverage/shared-cue-decisions-2026-12-29.json)
select 46 revisions and keep eight previous scenes. For example, the
heavy pot of boiling broth in 釜 better fits the vocabulary example
than the proposed tea scene. Each decision records the chosen revision
and the fingerprint of the proposal. A later edit needs a fresh review.

For instance, [WaniKani](https://www.wanikani.com/kanji/%E9%87%8C) treats
里 as a whole village cue. [KanjiDamage](https://www.kanjidamage.com/kanji/236-village-%E9%87%8C)
breaks it into smaller shapes. The selected Japanese drawing in this
project binds 日, so the sun lights the terraces from the top down.
The random sample of 24 characters yielded 15 public WaniKani lessons
and 14 KanjiDamage lessons. The six Koohii study links required sign-in.
These editorial comparisons give no estimate of learner retention.

### When the same parts change places

The [follow-up review](../data/coverage/neighbor-review-2026-12-29.json)
covered the remaining 73 characters in 40 groups, including neighbors
from the first pass for comparison. Two agents drafted alternatives.
A separate agent checked the exact highlighted strokes and selected
meaning for each change. We revised 51 stories and kept 22. Across
both passes that covers 196 distinct characters.

* In 島, a bird circles **above** the mountain before it lands. In 嶋,
  the mountain stands on the **left** and the bird dives on the right.
* In 氷, a single drop of dye freezes **inside** the water. In 永, the
  drop hangs **above** the water and the wait for a splash feels endless.
* In 珀, moving jade aside reveals honey-colored amber on a white tray.
  This keeps the stones separate. The earlier polishing scene could
  suggest that jade produces amber.
* In 乎, a sled leaves a ramp and catches on a barb. Its track in the
  snow draws “?”. The second KANJIDIC2 gloss gives that exact symbol.
  The first spells out the punctuation. Neither adds another component.

A fresh random sample of 24 of these characters yielded 19 public
WaniKani lessons and 15 KanjiDamage lessons. All six Koohii lookups
required sign-in. For [火 on WaniKani](https://www.wanikani.com/kanji/%E7%81%AB)
the whole form serves as one cue. [KanjiDamage](https://www.kanjidamage.com/kanji/47-fire-%E7%81%AB)
breaks it down further. In our drawing, look for two sparks to the sides
of the flame. In 馬 and 鳥 the lower strokes run across the bottom.
The review records the draw and page results. No learner testing was involved.

Check the meaning of the example separately from its reading. 反省
demonstrates セイ, 吟味 demonstrates ギン and 架空 demonstrates カ. The
selected senses of those words differ from conserving power, a recital
and erecting a lookout. Their alternative examples remain in the
review record. In particular, 省エネ has a separately aligned 省 and a
literal エネ. 詩吟 and 架橋 are outside this selection’s frequency range.
Frequency affects selection and does not invalidate a reading.

### Separating water scenes in Reader

The [December 12 review](../data/coverage/mnemonic-water-review-2026-12-12.json)
covers 31 English stories. We read scenes with similar wording side by side
and checked which strokes each label would highlight in Reader. A second
agent reviewed the final wording, the meaning selectors and each occurrence
against the Japanese drawings.

**Desert or thirst?** Both old scenes began with the sun beating down and
ended at a nearly empty water bottle. In 漠 the grass gives way to dunes
and the big lake turns out to be a mirage. In 渇 a spoon hangs from a hook
under the sun. A single spoonful cannot quench the narrator’s thirst.
[WaniKani on 漠](https://www.wanikani.com/kanji/漠) includes both 砂漠
and 漠然. We kept the sense in 砂漠. [Its entry for 渇](https://www.wanikani.com/kanji/渇)
includes 渇く, which also appears in the official Jōyō table.

**How much water?** [Kanshudo on 溢](https://www.kanshudo.com/kanji/溢)
and [Kanshudo on 濫](https://www.kanshudo.com/kanji/濫) give “overflow” for both.
Our two scenes even used the same overflowing plate. 溢 keeps that scene.
For 濫 a retainer brings twelve buckets of water to wash a single plate.
The selected meaning is now “excessive”, as in 濫費. The other change of
meaning was 添, from “garnish” to “attach”. The official table and
[WaniKani](https://www.wanikani.com/kanji/添) both include 添付.
The story attaches a paper heart to a letter.

**Which occurrence?** In 洲 three separate dots of sand join into one
sandbar. In 淡 a fire and its reflection use two separate 火 groups.
In 源 the small trickle uses 小 below 白. Binding 日 inside 白 would
highlight part of the white cliff twice and leave the trickle unmarked.

On the same 31 cards, the bound groups covered 179 of 348 strokes at
`063f241` and 309 after revision. Twenty-one cards shared an ordered cue
sequence with another card in the sample before revision. All 31 now have
distinct sequences. The broader `--form 氵 --position left` filter also
picks up 浸 for the first time because its water is now explicitly bound.
These figures describe the drawings. We have no learner recall results.

### Telling apart stories with 土 on the left

At `b9ab9d9`, 36 stories bound 土 in the left position. Fourteen shared
an ordered cue sequence with at least one other story in that set.
For example, 坦, 場 and 壇 all used the cross on its base and dawn.
Now a marble stays put on the level line in 坦. A jacket on the hook
identifies a meeting place in 場. A mouth above the sun leads to a
speaker on a podium in 壇.

We also checked the meanings against public teaching examples.

- [WaniKani on 均](https://www.wanikani.com/kanji/均) starts with “equal”
  and [Kanshudo](https://www.kanshudo.com/kanji/均) with “level”. Both
  include 平均. We chose “average” for 均 and kept “level” for
  [坦 as in 平坦](https://www.kanshudo.com/kanji/坦). The old 均 story
  described two horizontal strokes where one rises sharply. Now two baskets
  hang from the wrapping hook. One holds two apples and the other six. Moving
  two to the lighter basket leaves four in each.
- WaniKani distinguishes [塚](https://www.wanikani.com/kanji/塚) from
  [墳](https://www.wanikani.com/kanji/墳) with “mound” and “tomb”.
  We selected the tomb sense of 墳 for the shell offering. 塚 keeps
  the mound sense. Both characters can refer to burial mounds.
- [Kanshudo on 填](https://www.kanshudo.com/kanji/填) links it to
  [塡](https://www.kanshudo.com/kanji/塡). Both stories use clay to fill
  holes. Look above the box to recover the spelling. There is a ten in 填
  and a spoon in 塡.

A separate agent checked [21 revised scenes](../data/coverage/mnemonic-soil-review-2026-12-11.json)
against the Japanese drawings and source meanings. Only 均 and 墳 changed
meaning selectors. Running the same audit on the revised learner database
found 36 distinct sequences. The bound groups cover 299 of 405 strokes,
up from 249. Some characters still have few cues. The story for 坪, for
example, illustrates the size of a tsubo with roughly two tatami mats.
Only the left side is bound. We have yet to test recall with learners.

## Recall review on December 11

We found 17 English stories that printed the answer character in the scene.
Most put it in a useful word or a quotation. We moved those written forms into
the [review record](../data/coverage/mnemonic-recall-review-2026-12-11.json)
and revised the scenes so they work with the character hidden. The record
keeps the earlier selectors, the new text hashes and each decision. A separate
agent checked every final scene against the Japanese drawing and source sense.
The project test searches approved English character stories for the answer
even when it occurs inside a longer word.

### Teach the counting word

[WaniKani on 匹](https://www.wanikani.com/kanji/匹) gives a small-animal
keyword and links to counted examples. [Its lesson on 枚](https://www.wanikani.com/kanji/枚)
names the flat-object counter. [Kanshudo on 枚](https://www.kanshudo.com/kanji/枚)
starts with a sheet and gives a broader use for counting flat things.
[Its entry for 匹](https://www.kanshudo.com/kanji/匹) distinguishes small
animals from uses such as counting rolls of cloth. We compared the public
headings and examples. Both revised scenes use original wording.

* **匹** now selects KANJIDIC2 meaning 3, “counter for small animals.”
  The earlier “head” was ambiguous. Strokes 2 and 3 belong to both the
  parent 儿 and a nested variant 八. The keeper's legs use the parent
  group. One click per rabbit works for any number of rabbits.
* **枚** now selects meaning 2, “counter for flat thin objects or sheets.”
  The bark sheets become postcards. Using one counting word for both
  makes the category easier to infer than counting sheets alone.

### Keep the whole word and the character distinct

For 薔 the rose belongs to the word 薔薇. The scene identifies the first
position without dividing the reading ばら between the characters. For 那
the instant belongs to 刹那. The shutters close on the short final *na*
of *setsuna*. The scene for 耶 instead makes the listener hear what a
sentence-final question particle does in a classical text.

For an editorial check, read the scene first, draw or choose a character,
then reveal the written form and compare the exact strokes. Record whether
the learner confused the shape, the word or the character’s function.
We have checked the content and its projection. Delayed recall remains unmeasured.

## Contrast review on December 11

We checked the English corpus for scenes that reveal the answer character,
then read 215 high-frequency stories with their cues. We also compared
selected pairs where one stroke, a direction or the viewpoint determines
the answer. These were targeted editorial checks. They cannot tell us how
often learners forget a character.

| Check | Why the earlier scene could mislead | What to look for now |
| --- | --- | --- |
| 売 and 買 | The last action in 売 was a customer buying. | The seller uncovers the peaches, sells out and leaves with the proceeds. |
| 本 and 木 | Making paper or covers from a tree works for either drawing. | A short mark near the roots opens the hidden bookshelf. |
| 王, 主 and 玉 | A gate with three bars alone cues 王. | The master leaves a mark above the gate. A jade ball comes to rest at the lower right. |
| 太 and 犬 | Both drawings have a large shape and a dot. | Compare a drop of thick paint between bristles with a dog’s drool. The drawing carries the position. |
| 目 and 自 | Two crossbars fit both the shutter and the mirror. | A slanted clip holds the mirror. The reflection winks in sync. |
| 不 | Rubbing out the upright taught the reader to remove a stroke. | Both the barrier and the post remain when the guard says no. |
| 乃 and 伊 | A printed answer let the reader skip the cue. | Ownership on a bookplate and a journey to Rome supply the meaning. |

A separate agent checked the 28 final scenes against the cited meanings,
approved labels and Japanese stroke groups. Four drafts needed another pass.
The [review record](../data/coverage/mnemonic-contrast-review-2026-12-11.json)
preserves the previous revisions and ties each decision to its replacement.
The comparisons below concern teaching methods. The stories are original.

### What the public lessons show

| Resource | Observation | Implication for Manabi |
| --- | --- | --- |
| [WaniKani 休](https://www.wanikani.com/kanji/休) and [売](https://www.wanikani.com/kanji/売) | Both lessons separate meaning and reading cues and link lookalikes and vocabulary. 休 points to 体. 売 points to 完. | Test visual neighbors and competing meanings separately. 売 and 買 are a useful second test even though their shapes differ. Keep a sound example distinct from a fictional scene. |
| [Kanshudo 休](https://www.kanshudo.com/kanji/休) | The public page relates 亻 to 人, gives the left–right arrangement and groups useful words by reading. Its story requires sign-in. | Preserve the displayed form when indexing a canonical family. Attach a pronunciation to the attested example and its exact character position. |
| [Kanji Study](https://www.kanjistudyapp.com/) | The app describes SVG drawings, component breakdowns, drawing practice and example sentences with furigana. | Check a story against the drawing a learner actually sees. For a repeated part such as 木 in 林, verify both occurrences separately. |
| [Kanji Garden](https://kanji.garden/) | Its course builds on previously learned characters and schedules reviews. | Reader can open a kanji out of order. Each scene should work without assuming the reader knows an earlier nickname or lesson. |

For a future learner test, show one member of a pair without its English
answer, ask for a meaning, then ask the learner to pick the same character
from both forms a day later. Record wrong meanings and wrong forms separately.
That separates a viewpoint error like 売 from a misplaced dot like 太.

### Checking a meaning

For a new seed, use a unique full English gloss or a unique sense separated
by a comma or semicolon. The importer can retain a prior selection for the
same character and unchanged target if that exact XML position still exists.
It stops on an unsupported or ambiguous new choice. An English paraphrase
such as “road” for “road-way” needs an explicit editorial selection.

In the December 11 review, validation resolved 2,926 targets against the pinned
2026-332 KANJIDIC2 XML. Positions count all languages in source order. The
140 earlier KANJIDIC2 citations keep their original 2026-331 references.
Only the literal and selector format are checked for that earlier edition.
Two Kanji Alive targets use the scoped rows for 記 and 曜. The remaining
68 use individually cited sources and depend on editorial review.

Replaying the original 160 stories also exposed one binding discrepancy.
The review for 汲 selects the canonical 水 label for the drawn 氵. Its
story now agrees with that receipt and keeps the visible form and all
three strokes. The importer checks the existing review fingerprint before
carrying an approval forward. It never rewrites the approval ledger.

## December 2026 editorial sample

An agent screened the 150 stories in the December 3 snapshot and reviewed 35 closely, including both non-jōyō stories, 閃 and 柏, repeated components in 林 and 森, and the similar-looking gates. The reviewer retained 26, requested five substantive revisions, and identified four smaller improvements. The sample was selected to find editorial problems. Its results give no estimate of learner recall or a corpus-wide defect rate. [Reviewed snapshot](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-f47de159a4456dc38cac7614124fd4aa228149b8)

The reviewer compared twelve characters across WaniKani and KanjiDamage. On 林, WaniKani makes both trees visible, while its English keyword also applies to 森. KanjiDamage’s smaller “grove” sense helps distinguish the pair. On 銅, the alternatives introduce gold or a bronze-medal association. Manabi’s selected target is copper, so its revised scene has the same metal in a pipe and kettle. Course-specific component names and goals matter when comparing examples. [WaniKani 林](https://www.wanikani.com/kanji/林#meaning) · [KanjiDamage 林](https://www.kanjidamage.com/kanji/336-grove-%E6%9E%97) · [WaniKani 銅](https://www.wanikani.com/kanji/銅#meaning) · [KanjiDamage 銅](https://www.kanjidamage.com/kanji/975-bronze-%E9%8A%85)

Eight matched Koohii study pages required sign-in. Koohii’s own public teaching example uses 侍 and 持 to demonstrate a recurring sound-linked family. That technique can help a learner who knows the earlier association. For a standalone meaning card, check that the scene works on its own. The comparison covers that public example only. [Koohii teaching example](https://kanji.koohii.com/news/id/71) · [Koohii story guidance](https://kanji.koohii.com/learnmore)

## Release 40 editorial updates

An independent reviewer approved nine exact story revisions and ten new stories. Each approval is bound to its exact text, selected meaning, source revision, visual labels, and occurrence selectors in `data/mnemonic-approval-receipt.json`; the generated claim fingerprints are recorded in `data/reviewed-claim-revisions.yaml`. In the Release 40 snapshot dated 2026-12-03, the updated corpus had 160 approved English stories. The receipt confirms the three separate 車 occurrences in 轟 and the source-backed variant cue 氵 in 汲. These are editorial checks, not learner-recall measurements. No competitor story text is included in the comparison notes.

The earlier 150-story screen and 35-story close sample remain a record of the prior snapshot. The 19 changes extend that review; they do not turn the earlier selected sample into a representative quality estimate.

## English mnemonic coverage

This edition covers the 2,136 Jōyō kanji and 1,500 additional kanji selected by the pinned Jiten frequency ranking. Each character has an original English story with a recorded independent agent review. The two cohorts are disjoint. Another 33 stories outside these cohorts bring the total to 3,669. The separate history, reading-example, and component-role collections have their own coverage.

The four `priority-mnemonic-review-2026-12-03*.json` receipts in `data/coverage/` record successive editorial decisions. A character withheld in an early pass may have a different, approved story in a later receipt. For example, the approved story for 湧 uses water welling up in a rice field. For 渕, the Japanese source explicitly lists this written variant of 淵 and supports the sense of a deep pool. Each story links its own drawing and meaning evidence.

To count an individual learner SQLite release, open the downloaded file and run this query. The results give approved stories by cohort. The release verifier also decodes the learner cards to check the displayed text.

```sql
SELECT p.cohort,
       count(*) AS characters,
       count(s.claim_id) AS english_stories
FROM learner_priority_character AS p
LEFT JOIN approved_claim AS c
  ON c.subject_literal = char(p.scalar)
 AND c.subject_type = 'character'
 AND c.kind = 'mnemonic'
 AND c.locale = 'en'
LEFT JOIN story AS s ON s.claim_id = c.id
GROUP BY p.cohort
ORDER BY p.cohort;
```

An additional agent comparison sampled 人、大、日、田、湧、渕、手、王 against the publicly accessible course pages. Seven scenes were retained. The reviewer flagged a pencil and several disconnected rails in 手, and the revised scene ties its slanted stroke, two bars, and bottom hook to one object a hand can lift. Seven WaniKani entries and six KanjiDamage entries were accessible. Koohii’s individual story pages required sign-in. This comparison assessed the cues on the page. Learner recall has yet to be measured. [WaniKani 手](https://www.wanikani.com/kanji/手) · [KanjiDamage 手](https://www.kanjidamage.com/kanji/293-hand-%E6%89%8B)

## Replaying the 64-character review

The review drew 32 of the 2,136 jōyō and 32 of the 1,000 frequency-ranked non-jōyō characters from the same published SQLite file. To reproduce the draw, use the database checksum, seed, cohort names and sort rule in the receipt. Each row identifies the reviewed text, Japanese drawing, source stroke groups and comparison-page availability.

Reviewers retained 38 sampled stories and revised 26. Following two misleading labels into related characters led to 17 further corrections. For example, the four-stroke 巴 in 爬 now uses a divided box with a curling tail. The three-stroke 巳 uses a closed box with an upturned tail. When reviewing another story, check the strokes in that character before reusing either label. [Sample and decisions](../data/coverage/mnemonic-random-sample-review-2026-12-04.json)

## Reviewing whole-character cues

The second random review drew 16 jōyō and 16 priority non-jōyō from the 3,136 published stories. Reviewers retained 18 and revised 14. A separate draw covered stories whose only bound occurrence was the root of the Japanese drawing. Reviewers checked 12 of the 82 eligible jōyō and all four eligible non-jōyō. They retained nine and revised seven. Two characters, 巴 and 曰, also appeared in the preceding 64-character review. [Frozen populations, seed and draw](../data/coverage/mnemonic-review-selection-2026-12-04-round2.json)

The reviewers compared 30 WaniKani entries and 28 KanjiDamage entries across the 48 drawn characters. Koohii’s signed-out study pages supplied no individual stories. For 肉, two skewers rise to peaks under a warming hood, one above the other. For 米, the card now teaches the rice sense. Two short grains lean in above the cross and longer trails fan out below. These changes address which strokes a learner can recover from the scene.

Reviewing 説 and 磁 led to a check of 195 drawings. Some groups named 八 in the source slope inward. Stories that pictured eight objects made those groups look like the standalone numeral. Fifteen additional stories received new cues after that inspection. Three more whole-character stories had printed their own answer in the scene. All 39 replacements have a separate agent’s approval on the final wording. The receipt gives the character, target, old revision, new text hash, groups and comparison notes. [Decisions and evidence](../data/coverage/mnemonic-review-round2-2026-12-04.json)

## December 14 contrast promotion and competitive benchmark

All 45 staged visual labels and 209 replacement stories in `content/candidates/contrast` underwent independent agent review. Ten drafts (`嚙`, `嫌`, `幾`, `撥`, `無`, `符`, `箇`, `邁`, `須`, `齬`) were revised and independently re-reviewed before promotion. Approving concrete component labels such as `土` (“soil”), `目` (“eye”), `竹` (“bamboo”), `王` (“king”), `酉` (“sake jar”), `頁` (“head”/“page”), and `鬼` (“demon”/“ghost”) also prevents clunky stroke-description cues (`cross on a base`, `tall box with two crossbars`) from projecting onto radical occurrences in the learner database. The 19 overlapping entries in `data/learner/mnemonic-examples.json` were re-verified and updated alongside `MATCH_SHA256`.

Using a deterministic SHA-256 draw across all 3,636 priority characters (20 Jōyō, 16 frequent non-Jōyō ranks 1–1,000, and 12 extended non-Jōyō ranks 1,001–1,500), independent auditors benchmarked component clarity, Japanese sense relevance, stroke coverage, and blind retrieval against public [WaniKani](https://www.wanikani.com/radicals/eye), [KanjiDamage](https://www.kanjidamage.com/kanji), and [Kanji Koohii](https://kanji.koohii.com/learnmore) design principles (recording public comparison references only and copying zero competitor text or hooks). Auditors retained 21 sampled stories and refined 27—including retargeting `爆` from “pop” to “burst open” (19/19 strokes), citing Kanjipedia `kanji/0002075000` for `滸` (“waterside; riverbank”), switching `肚` from moon/cross-on-a-base to flesh/soil, upgrading `眩` to eye/black, `覗` to director/see, `這` to word/辶, `頤` to head, `疚` to sickness/long time, and binding water in `蒸` (`蒸気`). Every revised story passed a separate second-pass independent review and fingerprint check. [Sample, seed, and verdicts](../data/coverage/mnemonic-competitive-review-2026-12-14.json)

## December 14 systemic component cue upgrades (163 stories)

Following the promotion of concrete component labels (`目` “eye”, `土` “soil”, `竹` “bamboo”, `王` “king”, `酉` “sake jar”, `頁` “head”, `肉` “flesh”), a corpus-wide sweep eliminated the remaining systemic cue defects across all 3,636 priority stories:

- **Pass 2 (74 stories)**: upgraded all remaining compound kanji using clunky stroke-description labels for `目` (38), `竹` (13), `王`/`玉` (7, distinguishing `visual-u7389-jade` where KanjiVG carries `orig="玉"` from `visual-u738b-king`), and `酉` (2); replaced nested `貝` (“shell”) bindings inside `頁` (“head”) on all 9 remaining `頁` compounds (`瀬`, `頗`, `頚`, `頬`, `頽`, `顆`, `顚`, `顛`, `顰`); corrected 2 flesh-radical (`月`, `orig="肉"`) stories previously mislabeled as “moon” (`胱`, `胤`); and expanded 3 remaining low-coverage stories (`籤`, `敲`, `囊`).
- **Pass 3 (89 stories)**: upgraded all remaining compound kanji using `cross on a base` (`visual-u571f-stroke-cue`) to `soil` (`visual-u571f-soil`), leaving `cross on a base` solely on the standalone radical character `土`.

Every single replacement story passed independent multi-pass editorial review with exact claim fingerprints recorded in `data/reviewed-claim-revisions.yaml`, and the 5 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`県`, `垣`, `堆`, `壌`, `郵`) were updated alongside `MATCH_SHA256`.

## December 14 Round-2 competitive audit and deep radical wave (17 labels, 198 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #67 learner SQLite (10 Jōyō, 8 frequent non-Jōyō ranks 1–1,000, 6 extended non-Jōyō ranks 1,001–1,500) was independently benchmarked against public WaniKani, KanjiDamage, and Kanji Koohii pages (zero competitor text or hooks copied). While all six true two-part kanji (`紛`, `突`, `披`, `訶`, `鳩`, `騨`) were retained, the audit pinpointed three high-leverage structural patterns across the 18 flagged items: omitted semantic radicals (`⺩`/`王`, `酉`, `竹`, `忄`, `衤`, `土`, `辶`), over-decomposed Jōyō sub-kanji (`歯` in `噛`, `京` in `椋`, `畜` in `蓄`, `冬` in `柊`/`疼`/`終`, `弱` in `嫋`/`鰯`, `束`+`欠` in `漱`, `豆` in `凱`, `有` in `髄`, `余` in `叙`, `冊` in `綸`), and residual stroke-description labels (`冫`, `又`, `辶`, `彡`, `亠`, `長`, `圭`). [Round-2 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round2-2026-12-14.json)

Following the Round-2 audit, 17 concrete KANJIDIC2-cited `selected-component-label` visual labels (`冫` “ice”, `又` “again”, `辶` “walk”, `彡` “short hair”, `亠` “lid”, `長` “long”, `冬` “winter”, `弱` “weak”, `歯` “tooth”, `京` “capital”, `束` “bundle”, `有` “have”, `余` “surplus”, `冊` “tome”, `北` “north”, `畜` “livestock”, `廿` “twenty”) and **198 replacement stories** across Passes 4–8 were authored and independently multi-pass reviewed:

- **Pass 4 (57 stories)**: resolved all 18 Round-2 competitive findings (including fixing the sole `冖`-inside-`宀` bug on `寅`, encoding 3×`力` on `協` and 2×`火` on `毯`, and adding `歯` to `噛`), upgraded all 16 remaining skipped jade-radical (`⺩`) kanji and all 3 skipped sake-jar (`酉`) kanji (`酩`, `醍`, `醐`), and upgraded 20 `冫`/`冬`/`弱` stories (`冬`, `冴`, `冶`, `冷`, `冽`, `凄`, `准`, `凋`, `凌`, `凍`, `凛`, `凜`, `凝`, `柊`, `疼`, `終`, `嫋`, `鰯`, `渋`, `次`).
- **Pass 5 (48 stories)**: restored all remaining skipped classical radicals for `竹` (12), `忄` (11), `衤` (9), and `土` (8), and eliminated all 8 `圭` stories (`佳`, `卦`, `封`, `掛`, `桂`, `蛙`, `街`, `鮭`) that previously printed literal kanji `土` inside English prose.
- **Pass 6 (47 stories)**: replaced `visual-u53c8-stroke-cue` (“crossed strokes with a bent top”) with `again` across all 32 remaining compound `又` stories and restored `辶` (“walk”) across all 15 skipped `辶` radical stories (also removing literal `釈` from `迦`).
- **Pass 7 (13 stories)**: replaced `visual-u8fb6-priority-drawing` (“two dots over a zigzag and sweep”) with `walk` across all 7 remaining `辶` stories (`迄`, `迸`, `這`, `遁`, `遙`, `遜`, `邁`) and replaced `visual-u9577-priority-drawing` (“a long-backed comb with a split foot”) with `long` across all 5 remaining compound `長` stories (`肆`, `鬘`, `髯`, `髷`, `鬣`) plus `鬚`.
- **Pass 8 (33 stories)**: replaced `visual-u4ea0-stroke-cue` (“short upright over a bar”) with `lid` across all 33 remaining `亠` stories.

All 7 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`交`, `京`, `凝`, `収`, `統`, `衰`, `髄`) were verified and updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now enforces permanently that zero approved English stories contain literal CJK kanji (`[\u4e00-\u9fff]`) or reuse any of the nine retired compound stroke-description labels.

## December 14 Round-3 competitive audit, radical & collision wave (24 labels, 273 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #68 learner SQLite (`mnemonic-competitive-review-round3-2026-12-14.json`, excluding all 72 Round-1 and Round-2 characters) was independently benchmarked against public WaniKani, KanjiDamage, and Kanji Koohii pages (zero competitor text or hooks copied). All five full-coverage entries (`眼`, `箋`, `訛`, `鮎`, `鈿`) were retained, while 19 entries flagged remaining single-cue stubs, omitted top-level radicals, and residual clunky stroke-description labels (`非`, `井`, `巨`, `母`, `西`, `良`, `卜`, `彡`, `冫`, `二`, `三`, `身`, `品`, `缶`, `乙`, `目`, `幺`, `巛`). [Round-3 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round3-2026-12-14.json)

Following Round 3, 24 independently reviewed visual labels—20 KANJIDIC2-cited `selected-component-label` entries (`非` “mistake”, `井` “well”, `巨` “gigantic”, `母` “mother”, `西` “west”, `良` “good”, `平` “flat”, `成` “become”, `二` “two”, `三` “three”, `品` “goods”, `早` “early”, `鼻` “nose”, `左` “left”, `知` “know”, `医` “doctor”, `了` “complete”, `侯` “marquis”, `乙` “fishhook”, `幺` “short thread”) and 4 Kanji Alive Kangxi radical entries (`卜` “oracle”, `身` “body”, `缶` “earthen jar”, `巛` “winding river”)—plus **273 replacement stories** across Passes 9–20 passed independent multi-pass review:

- **Pass 9 (32 stories)**: retired clunky stroke-description labels for `非`, `井`, `巨`, `母`, `西`, `良`, and `卜` across all compound kanji and broke 11 word/thread/sun collisions.
- **Pass 10 (54 stories)**: retired remaining compound stroke-description labels for `彡`, `冫`, `身`, `品`, `二`, and `三` and restored skipped radicals across 12 kanji (`修`, `影`, `彰`, `塁`, `軀`, `脊`, `冑`, `刳`, `浣`, `桓`, `蓬`, `賎`).
- **Pass 11 (32 stories)**: restored all remaining skipped top-level radicals for `亻`, `刂`, `口`, `大`, `心`, `戈`, `月`, `衣`, and `隹`.
- **Passes 12–13 (58 stories)**: resolved all 19 Round-3 competitive findings, retired `bent stroke with an upturned tip` across all remaining compound `乙` kanji, and upgraded single-cue kanji unlocked by `良`, `非`, `身`, `長`, `冓`, `艮`, and `囗`.
- **Passes 14–16 (48 stories)**: upgraded ultra-low-coverage (`<30%`) and single-cue Jōyō kanji (including `飲`, `盛`, `距`, `赴`, `島`, `皇`, `常`, `党`, `憩`, `貌`, `載`, `栽`, `開`, `研`, `斎`, `拒`, `坪`, `乾`, `吃`, `捜`, `挨`, `束`, `君`, `哉`, `克`, `亜`, `威`, `瓶`).
- **Pass 17 (16 stories)**: retired all remaining compound uses of `tall box with two crossbars` (`目` on `自`, `貝`, `鼎`), `幺`, and `巛`.
- **Passes 18–20 (33 stories)**: broke top remaining shared-cue collision buckets across 33 Jōyō and high-frequency kanji (`東`, `亘`, `哭`, `嘔`, `他`, `伊`, `併`, `啞`, `謄`, `諫`, `速`, `論`, `診`, `機`, `器`, `草`, `鉛`, `栓`, `咽`, `錮`, `鋸`, `謳`, `遠`, `避`, `詮`, `核`, `槍`, `諾`, `誤`, `莫`, `著`, `喚`, `換`).

All 28 overlapping pinned entries in `data/learner/mnemonic-examples.json` were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`. In addition, `scripts/audit_mnemonic_corpus.py` was fixed to validate cross-parent KanjiVG split component siblings by `(element, number)` rather than parent group (preventing false failures on valid split groups such as `咸`), and `tests/test_mnemonic_corpus.py` now permanently guards cross-parent split validation, prose hygiene, and all **27** retired compound stroke-description labels.

## December 14 Round-4 competitive audit, whole-parent & 巴 retirement wave (2 labels, 170 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #69 learner SQLite (`mnemonic-competitive-review-round4-2026-12-14.json`, excluding all 96 Round 1–3 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii design principles (zero competitor text or hooks copied). Retention climbed sharply to **9/24 overall (37.5%) and 6/10 on Jōyō (60%)**—retaining every recently upgraded story in the draw (`墳`, `現`, `昭`, `沢`, `甘`, `謡`, `嵩`, `靱`, `猜`)—while surfacing 15 concrete refinements (including spatial sense correction on `梢` *kozue*, oak-specific recall on `柏`, half-closed lookalike anchoring on `已`, and full-component binding on `四`, `漸`, `癖`, `伸`, `涸`, `萬`, `怯`, `蕗`, `舜`, `芙`, `摸`, `鶯`) plus four corpus-wide structural patterns (`辟` compounds, `莫` compounds, twin-`火` compounds, and partial child bindings inside concrete-labeled parent components such as `夫`, `正`, `束`, `共`, `余`, `官`, `七`, `玄`, `曲`, `甫`, and `廿`). [Round-4 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round4-2026-12-14.json)

Following Round 4, 2 new KANJIDIC2-cited `selected-component-label` visual labels (`巴` “comma-design” and `爪` “claw”) and **170 replacement stories** across Passes 21–30 passed independent multi-pass editorial review:

- **Pass 21 (25 stories)**: retired `visual-u5df4-priority-drawing` (“a divided box with a curling tail”) across all 8 compound `巴` kanji (`把`, `肥`, `色`, `邑`, `芭`, `琶`, `爬`, `扈`), rescued 2 of the 3 remaining `belowQuarter` (`<25%` strokes) Jōyō kanji (`氷` 1/5 → 5/5, `年` 1/6 → 4/6), and upgraded 15 high-priority Jōyō collision and ultra-low-coverage kanji (`撮`, `挫`, `捻`, `感`, `惑`, `悪`, `患`, `全`, `老`, `璧`, `戴`, `戚`, `寝`, `刑`, `匿`).
- **Pass 22 (12 stories)**: restored remaining skipped classical radicals across 12 Jōyō kanji (`茶`, `勇`, `徳`, `真`, `盾`, `睦`, `奪`, `奮`, `尉`, `尋`, `替`, `危`; 62.2% → 97.0% strokes).
- **Passes 23–24 (26 stories)**: fixed the final two pre-existing `audit_mnemonic_corpus.py` `check_scene` orphan-`part="1"` failures (`蟬`, `飜`—bringing `audit_mnemonic_corpus.py` to zero failures across all 3,636 stories) and broke 24 top Jōyō shared-cue collision buckets (`謝`, `議`, `護`, `側`, `測`, `偵`, `溺`, `疎`, `脇`, `脅`, `挟`, `提`, `嗣`, `命`, `滴`, `湾`, `苦`, `掲`, `潰`, `償`, `高`, `偶`, `僚`, `喝`).
- **Passes 25–26 (32 stories)**: resolved all 15 Round-4 competitive audit findings (63.7% → 98.8% strokes) and completed the Round-4 systemic sweep at 100.0% stroke coverage across 17 twin-`火`, Jōyō `莫`, `壁`, and nested-`大`-in-`夫` kanji (`談`, `痰`, `啖`, `螢`, `募`, `墓`, `幕`, `慕`, `暮`, `模`, `膜`, `壁`, `扶`, `規`, `潜`, `賛`, `渓`).
- **Passes 27–30 (75 stories)**: replaced partial child bindings with whole concrete-labeled parent components across Jōyō and non-Jōyō families (`正`, `束`, `共`, `余`, `官`, `七`, `司`, `有`, `北`, `我`, `玄`, `曲`, `了`, `早`, `甫`, `廿`, `殳`), finished every remaining non-Jōyō `莫` and `辟` compound at 100% strokes, and upgraded 13 remaining low-coverage Jōyō kanji (`後`, `傘`, `摘`, `適`, `髪`, `停`, `寧`, `薬`, `藻`, `葉`, `曖`, `菌`, `萎`).

All 7 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`患`, `提`, `苦`, `潜`, `渓`, `斜`, `典`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`, `scripts/audit_component_coverage.py` now reports the live frequent non-Jōyō cohort size dynamically, and `tests/test_mnemonic_corpus.py` now permanently guards all **28** retired compound stroke-description labels.

## December 14 Round-5 competitive audit & whole-parent expansion wave (41 labels, 230 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #70 learner SQLite (`mnemonic-competitive-review-round5-2026-12-14.json`, excluding all 120 Round 1–4 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii pedagogical standards (zero competitor text or hooks copied). Retention climbed again to **11/24 (45.8%)**—highlighting Pass-28 `襞` (19/19 strokes) as a corpus benchmark—while flagging 13 refinements (retargeting Grade-3 `界` from `meaning[2]` *boundary* to `meaning[1]` *world* for `世界` with a single `田`, plus full-component rescues on `倒`, `放`, `枕`, `摯`, `蒔`, `褄`, `撹`, `漕`, `瀞`, `蝗`, `堝`, `鞋`) and confirming that remaining stroke-coverage gaps concentrate in unlabeled Jōyō parent components. [Round-5 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round5-2026-12-14.json)

Following Round 5, **41 new KANJIDIC2-cited `selected-component-label` visual labels** and **230 replacement stories** across Passes 31–37 passed independent multi-pass editorial review:

- **Pass 31 (24 stories)**: resolved all 13 Round-5 competitive audit findings (`界` retargeted to `meaning[1]` *world*, plus `倒`, `放`, `枕`, `摯`, `蒔`, `褄`, `撹`, `漕`, `瀞`, `蝗`, `堝`, `鞋`) and completed the 11 remaining `圭`/`曹`/`皇` family siblings (`崖`, `涯`, `街`, `畦`, `窪`, `幇`, `槽`, `遭`, `凰`, `徨`, `煌`; 60.3% → 95.4% strokes).
- **Pass 32 (6 labels, 34 stories)**: added labels for `責` “blame”, `妻` “wife”, `争` “contend”, `牙` “tusk”, `亡` “perish”, and `疑` “doubt”, and upgraded all 34 stories across `覀`/`農`/`責`/`妻`/`争`/`牙`/`亡`/`疑` to **100.0% stroke coverage** (`価`, `栗`, `票`, `粟`, `要`, `濃`, `債`, `漬`, `積`, `績`, `蹟`, `凄`, `棲`, `浄`, `静`, `冴`, `穿`, `芽`, `訝`, `谺`, `邪`, `雅`, `鴉`, `妄`, `忘`, `忙`, `望`, `盲`, `芒`, `茫`, `荒`, `虻`, `凝`, `擬`).
- **Pass 33 (5 labels, 37 stories)**: added labels for `者` “someone”, `今` “now”, `番` “turn”, `中` “middle”, and `卑` “lowly”, upgrading all 37 family stories to **100.0% stroke coverage** (`堵`, `奢`, `屠`, `暑`, `渚`, `煮`, `猪`, `箸`, `緒`, `署`, `著`, `諸`, `賭`, `都`, `吟`, `含`, `念`, `琴`, `矜`, `衾`, `衿`, `貪`, `審`, `幡`, `播`, `翻`, `蕃`, `蟠`, `仲`, `忠`, `沖`, `婢`, `牌`, `痺`, `睥`, `碑`, `脾`).
- **Pass 34 (6 labels, 33 stories)**: added labels for `古` “old”, `勺` “ladle”, `曽` “once”, `需` “demand”, `兄` “elder brother”, and `扁` “level”, upgrading all 33 family stories to **100.0% stroke coverage** (`姑`, `居`, `枯`, `沽`, `胡`, `杓`, `灼`, `的`, `約`, `酌`, `釣`, `僧`, `噌`, `増`, `層`, `憎`, `贈`, `儒`, `懦`, `濡`, `臑`, `蠕`, `襦`, `呪`, `況`, `祝`, `競`, `偏`, `篇`, `編`, `蝙`, `遍`, `騙`).
- **Pass 35 (7 labels, 36 stories)**: added labels for `軍` “army”, `区` “district”, `監` “oversee”, `奇` “strange”, `倉` “warehouse”, `周` “circuit”, and `票` “ballot”, upgrading all 36 family stories to **100.0% stroke coverage** (`揮`, `暈`, `渾`, `運`, `枢`, `欧`, `殴`, `躯`, `駆`, `鴎`, `檻`, `濫`, `艦`, `藍`, `襤`, `鑑`, `寄`, `崎`, `椅`, `綺`, `騎`, `創`, `愴`, `槍`, `瘡`, `蒼`, `凋`, `彫`, `調`, `週`, `鯛`, `剽`, `標`, `漂`, `瓢`, `飄`).
- **Pass 36 (8 labels, 32 stories)**: added labels for `真` “true”, `定` “decide”, `朱` “scarlet”, `辛` “spicy”, `取` “take”, `義` “justice”, `岡` “knoll”, and `元` “origin”, upgrading all 32 family stories to **100.0% stroke coverage** (`慎`, `槙`, `鎮`, `掟`, `淀`, `碇`, `綻`, `錠`, `株`, `珠`, `蛛`, `誅`, `宰`, `梓`, `辜`, `辞`, `辣`, `娶`, `最`, `諏`, `趣`, `儀`, `犠`, `蟻`, `剛`, `崗`, `綱`, `鋼`, `冠`, `完`, `玩`, `頑`).
- **Pass 37 (9 labels, 34 stories)**: added labels for `具` “tool”, `免` “excuse”, `告` “tell”, `固` “harden”, `前` “before”, `去` “past”, `出` “exit”, `呂` “spine”, and `凡` “ordinary”, upgrading all 34 family stories to **100.0% stroke coverage** (`俱`, `倶`, `惧`, `颶`, `勉`, `娩`, `挽`, `晩`, `逸`, `浩`, `皓`, `造`, `鵠`, `個`, `箇`, `剪`, `揃`, `煎`, `箭`, `劫`, `却`, `法`, `咄`, `屈`, `拙`, `祟`, `侶`, `営`, `宮`, `帆`, `恐`, `梵`, `汎`, `筑`).

All 18 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`侶`, `債`, `凝`, `却`, `呪`, `層`, `崖`, `念`, `法`, `的`, `翻`, `藍`, `諸`, `週`, `都`, `錠`, `鎮`, `静`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently guards all **29** retired compound stroke-description labels (adding `visual-u66f0-priority-drawing` for `曰`, completing guard coverage across 100% of remaining `priority-drawing` labels).

## December 14 Round-6 competitive audit & 攵 / whole-parent expansion wave (35 labels, 134 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #71 learner SQLite (`mnemonic-competitive-review-round6-2026-12-14.json`, excluding all 144 Round 1–5 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii pedagogical standards (zero competitor text or hooks copied). Overall retention held at **10/24 (41.7%; Jōyō 5/10 = 50.0%)**, with **9/9 (100%)** of the recently upgraded editorial-pass stories in the draw (`速`, `念`, `測`, `旺`, `幡`, `些`, `碇`, `莱`, `獏`) independently retained, while exposing 14 remaining legacy refinements and highlighting `攵` (*strike*, omitted in 55/62 priority kanji) plus remaining unlabeled Jōyō parent components. [Round-6 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round6-2026-12-14.json)

Following Round 6, **35 new KANJIDIC2-cited `selected-component-label` visual labels** and **134 replacement stories** across Passes 38–42 passed independent multi-pass editorial review:

- **Pass 38 (8 labels, 24 stories)**: added labels for `攵` “strike”, `南` “south”, `宗` “religion”, `下` “below”, `上` “above”, `易` “easy”, `厄` “unlucky”, and `危` “dangerous”; resolved all 14 Round-6 competitive findings (`南`, `区`, `急` with `𠂊`→`勹` crosswalk, `倉`, `賜`, `擲` 18/18, `楠`, `綜`, `雫`, `閃`, `齎`, `蚓`, `斂` 17/17, `軛`) plus 10 family siblings (`献`, `崇`, `踪`, `峠`, `錫`, `蜴`, `扼`, `脆`, `跪`, `詭`; 61.4% → 94.2% strokes).
- **Pass 39 (15 stories)**: upgraded 15 core Grade 2–8 Jōyō `攵` (*strike*) kanji (`改`, `攻`, `政`, `故`, `敏`, `敗`, `教`, `枚`, `牧`, `致`, `赦`, `務`, `啓`, `敬`, `数`) to **100.0% stroke coverage**.
- **Pass 40 (8 labels, 24 stories)**: added labels for `求` “request”, `育` “raise”, `幸` “happiness”, `甚` “great”, `内` “inside”, `乞` “beg”, `更` “night watch”, and `男` “male”, upgrading all 24 family stories to **100.0% stroke coverage** (`救`, `球`, `毬`, `徹`, `撤`, `轍`, `報`, `倖`, `勘`, `堪`, `斟`, `湛`, `納`, `丙`, `吶`, `吃`, `屹`, `迄`, `便`, `硬`, `梗`, `甦`, `甥`, `舅`).
- **Pass 41 (10 labels, 38 stories)**: added labels for `垂` “droop”, `帝` “sovereign”, `尊` “revered”, `叔` “uncle”, `童` “juvenile”, `留` “detain”, `登` “ascend”, `屯` “barracks”, `建` “build”, and `宅` “home”, upgrading all 38 family stories to **100.0% stroke coverage** (`唾`, `睡`, `郵`, `錘`, `啼`, `締`, `諦`, `蹄`, `噂`, `樽`, `蹲`, `遵`, `寂`, `椒`, `淑`, `督`, `憧`, `撞`, `瞳`, `鐘`, `榴`, `溜`, `瑠`, `瘤`, `橙`, `澄`, `燈`, `鐙`, `沌`, `純`, `鈍`, `頓`, `健`, `腱`, `鍵`, `侘`, `咤`, `詫`).
- **Pass 42 (9 labels, 33 stories)**: added labels for `差` “difference”, `虚` “void”, `宛` “address”, `利` “profit”, `相` “mutual”, `般` “carrier”, `享` “enjoy”, `府` “borough”, and `卒` “graduate”, upgrading all 33 family stories to **100.0% stroke coverage** (`嗟`, `嵯`, `磋`, `縒`, `嘘`, `噓`, `墟`, `戯`, `婉`, `椀`, `碗`, `腕`, `悧`, `梨`, `痢`, `莉`, `想`, `湘`, `霜`, `搬`, `槃`, `盤`, `磐`, `敦`, `淳`, `郭`, `醇`, `俯`, `腐`, `腑`, `倅`, `悴`, `翠`).

All 11 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`区`, `崇`, `敗`, `枚`, `牧`, `赦`, `数`, `球`, `郵`, `遵`, `痢`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`.

## December 15 Round-7 competitive audit & 82%-stroke milestone wave (39 labels, 255 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #72 learner SQLite (`mnemonic-competitive-review-round7-2026-12-15.json`, excluding all 168 Round 1–6 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii pedagogical standards (zero competitor text or hooks copied). Overall retention was **9/24 (37.5%; Jōyō 4/10 = 40.0%)**, with **7/7 (100%)** of the full-coverage recent editorial-pass stories appearing in the draw (`績`, `飯`, `壁`, `碗`, `毬`, `鵬`, `笙`) independently retained (16/16 = 100% combined across Rounds 6–7), while flagging 15 refinements (including omitted approved-label components on `歯`, `溶`, `穂`, `拗`, `餐`, `瀟`, `髏`, `褸`, `弑`, `喇`, `燗` and unlabeled high-frequency components `乍` and `丂` on `作` and `考`). [Round-7 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round7-2026-12-15.json)

Following Round 7, **39 new independently reviewed visual labels** (37 KANJIDIC2-cited `selected-component-label` entries plus 2 KanjiVG visual-shape labels: `乍` “notched post” and `丂` “bent hook”) and **255 replacement stories** across Passes 43–50 passed independent multi-pass editorial review:

- **Pass 43 (3 labels, 32 stories)**: added labels for `夂` “late”, `百` “hundred”, and `夆` “resist”, upgrading all 28 remaining Jōyō `夂` kanji (`冬`, `夏`, `後`, `麦`, `各`, `変`, `愛`, `復`, `条`, `複`, `優`, `処`, `腹`, `降`, `俊`, `唆`, `履`, `峰`, `慶`, `憂`, `拠`, `曖`, `縫`, `蜂`, `陵`, `隆`, `露`, `麺`) plus 4 `夆` siblings (`逢`, `鋒`, `峯`, `蓬`; 59.1% → 98.1% strokes).
- **Pass 44 (4 labels, 36 stories)**: added labels for `辰` “sign of the dragon”, `其` “that”, `咼` “crooked mouth”, and `曷` “why”, upgrading all 36 family stories to **100.0% stroke coverage** (`唇`, `娠`, `振`, `辱`, `農`, `震`, `膿`, `蜃`, `褥`, `賑`, `基`, `旗`, `期`, `棋`, `欺`, `碁`, `嘶`, `斯`, `箕`, `麒`, `渦`, `禍`, `過`, `鍋`, `堝`, `窩`, `蝸`, `喝`, `掲`, `葛`, `褐`, `謁`, `藹`, `蝎`, `蠍`, `靄`).
- **Pass 45 (4 labels, 28 stories)**: added labels for `咸` “all”, `啇` “the stem”, `禺` “long-tailed monkey”, and `咅` “to spit out”, upgrading all 28 family stories to **100.0% stroke coverage** (`喊`, `感`, `憾`, `撼`, `減`, `緘`, `鍼`, `嫡`, `摘`, `敵`, `滴`, `適`, `鏑`, `偶`, `愚`, `遇`, `隅`, `寓`, `萬`, `蠣`, `倍`, `剖`, `培`, `賠`, `部`, `陪`, `焙`, `菩`).
- **Pass 46 (8 labels, 41 stories)**: added labels for `敝` “be worn-out”, `喿` “chirping of birds”, `尞` “fuel used for sacrifices”, `粦` “phosphorus”, `曼` “wide”, `埶` “art”, `闌` “rise high”, and `㐮` “to help”, upgrading all 41 family stories to **100.0% stroke coverage** (`幣`, `弊`, `斃`, `瞥`, `蔽`, `噪`, `操`, `燥`, `繰`, `躁`, `僚`, `寮`, `燎`, `療`, `瞭`, `繚`, `遼`, `憐`, `燐`, `隣`, `鱗`, `麟`, `慢`, `漫`, `蔓`, `饅`, `鬘`, `鰻`, `勢`, `熱`, `藝`, `褻`, `欄`, `瀾`, `爛`, `蘭`, `壌`, `嬢`, `穣`, `譲`, `醸`).
- **Pass 47 (7 labels, 33 stories)**: added 5 KANJIDIC2 labels (`式` “ceremony”, `婁` “tie”, `肅` “quietly”, `容` “contain”, `恵` “blessing”) and 2 KanjiVG visual-shape labels (`乍` “notched post”, `丂` “bent hook”); resolved all 15 Round-7 competitive audit findings (`歯`, `作`, `里`, `考`, `溶`, `穂`, `拗`, `餐`, `妓`, `瀟`, `髏`, `褸`, `弑`, `喇`, `燗`) plus 18 family siblings (`拭`, `試`, `窶`, `縷`, `藪`, `嘯`, `繡`, `熔`, `蓉`, `搾`, `昨`, `炸`, `窄`, `詐`, `酢`, `巧`, `拷`, `朽`; 54.1% → 99.3% strokes).
- **Pass 48 (18 stories)**: upgraded all 18 remaining Jōyō `攵` (*strike*) kanji (`整`, `散`, `修`, `厳`, `激`, `警`, `倣`, `傲`, `微`, `徴`, `悠`, `懲`, `敢`, `敷`, `緻`, `繁`, `霧`, `驚`; 56.5% → 97.0% strokes), reaching **100% Jōyō `攵` binding coverage**.
- **Pass 49 (7 labels, 35 stories)**: added labels for `昜` “open”, `离` “rare beast”, `壽` “longevity”, `𠂤` “to pile up”, `樂` “music”, `韱` “wild onions or leeks”, and `爾` “you”, upgrading all 35 family stories to **100.0% stroke coverage** (`傷`, `場`, `揚`, `暢`, `楊`, `湯`, `瘍`, `盪`, `腸`, `蕩`, `陽`, `檎`, `璃`, `禽`, `離`, `魑`, `濤`, `疇`, `禱`, `躊`, `埠`, `槌`, `縋`, `追`, `鎚`, `阜`, `擽`, `礫`, `轢`, `懺`, `殲`, `籤`, `彌`, `璽`, `禰`).
- **Pass 50 (6 labels, 32 stories)**: added labels for `兌` “exchange”, `叚` “false”, `世` “world”, `夾` “insert between”, `兩` “both”, and `翏` “to soar”, upgrading all 32 family stories to **100.0% stroke coverage** (`悦`, `税`, `脱`, `説`, `鋭`, `閲`, `暇`, `瑕`, `蝦`, `霞`, `喋`, `泄`, `牒`, `笹`, `葉`, `蝶`, `諜`, `貰`, `侠`, `俠`, `莢`, `鋏`, `頬`, `頰`, `倆`, `輛`, `魎`, `寥`, `戮`, `膠`, `蓼`, `謬`).

All 12 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`壌`, `悦`, `期`, `碁`, `緻`, `腸`, `複`, `謁`, `賠`, `農`, `部`, `麺`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`.

## December 15 Round-8 competitive audit & 84.8%-stroke milestone wave (22 labels, 134 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #73 learner SQLite (`mnemonic-competitive-review-round8-2026-12-15.json`, excluding all 192 Round 1–7 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii pedagogical standards (zero competitor text or hooks copied). Overall retention reached an all-time high of **14/24 (58.3%)**—including **8/10 (80.0%) on Jōyō with zero Jōyō rewrites required** (only two light polishes on `主` and `官`)—and **8/8 (100%)** of the full-coverage recent editorial-pass stories appearing in the draw (`論`, `揺`, `贈`, `敏`, `滴`, `諜`, `擽`, `蟷`) were independently retained (**24/24 = 100%** combined across Rounds 6–8). Actionable findings centered on 10 remaining legacy or partial-binding stories (`主`, `官`, `葦`, `鍬`, `糊`, `囮`, `呻`, `曙`, `鑼`, `鬚`) plus high-leverage Kangxi radical and whole-parent families (`韋`, `行`, `癶`, `疋`, `甬`, `而`, `卯`, `且`, `旁`, `齊`, `專`, `堯`, `寧`, `黽`, `䜌`, and existing `既`/`艮`). [Round-8 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round8-2026-12-15.json)

Following Round 8, **22 new independently reviewed visual labels**—4 Kanji Alive Kangxi radical entries (`韋` “tanned leather”, `行` “to go”, `癶` “outspread legs”, `疋` “bolt of cloth”) and 18 KANJIDIC2-cited `selected-component-label` entries (`申` “sign of the monkey”, `秋` “autumn”, `胡` “foreign”, `署` “signature”, `羅` “gauze”, `回` “round”, `天` “heavens”, `甬` “road with walls on both sides”, `而` “and yet”, `卯` “sign of the hare or rabbit”, `且` “moreover”, `旁` “at same time”, `齊` “alike”, `專` “specialty”, `堯` “far”, `寧` “peaceful”, `黽` “green frog”, `䜌` “chaos”)—plus **134 replacement stories** across Passes 51–54 passed independent multi-pass editorial review:

- **Pass 51 (7 labels, 36 stories)**: added `韋` “tanned leather”, `行` “to go”, `申` “sign of the monkey”, `秋` “autumn”, `胡` “foreign”, `署` “signature”, and `羅` “gauze”; resolved all 10 Round-8 competitive findings (`主`, `官`, `葦`, `鍬`, `糊`, `囮`, `呻`, `曙`, `鑼`, `鬚`) plus 26 systemic family siblings (`偉`, `緯`, `衛`, `違`, `韓`, `韜`, `愁`, `萩`, `湖`, `瑚`, `醐`, `榊`, `痩`, `坤`, `神`, `紳`, `薯`, `躇`, `儲`, `羅`, `邏`, `瀕`, `嶺`, `囂`, `舘`, `菅`; 54.3% → 99.6% strokes).
- **Pass 52 (4 labels, 32 stories)**: added `癶` “outspread legs”, `疋` “bolt of cloth”, `回` “round”, and `天` “heavens”; upgraded all 8 `癶` kanji (`発`, `登`, `廃`, `揆`, `撥`, `溌`, `潑`, `葵`), all 8 `疋` kanji (`匙`, `婿`, `旋`, `楚`, `疑`, `礎`, `縦`, `蛋`), 11 split-`囗` and `回` kanji (`姻`, `恩`, `掴`, `壇`, `檀`, `凛`, `凜`, `徊`, `氈`, `鄙`, `鹼`), and 5 split-`行` Jōyō/high-frequency kanji (`衡`, `街`, `術`, `衝`, `銜`; 54.4% → 99.1% strokes).
- **Pass 53 (4 labels, 37 stories)**: added `甬` “road with walls on both sides”, `而` “and yet”, `卯` “sign of the hare or rabbit”, and `且` “moreover”, upgrading all 37 family stories to **100.0% stroke coverage** (`通`, `痛`, `踊`, `桶`, `樋`, `涌`, `蛹`, `誦`, `喘`, `瑞`, `端`, `耐`, `需`, `劉`, `昴`, `柳`, `留`, `聊`, `貿`, `俎`, `助`, `咀`, `姐`, `宜`, `査`, `狙`, `畳`, `祖`, `租`, `粗`, `組`, `蛆`, `詛`, `誼`, `鋤`, `阻`, `齟`).
- **Pass 54 (7 labels, 29 stories)**: added `旁` “at same time”, `齊` “alike”, `專` “specialty”, `堯` “far”, `寧` “peaceful”, `黽` “green frog”, and `䜌` “chaos”, upgrading all 21 family stories (including split-`齊` bindings on `齋` and `齎` and split-`囗` on `團`: `傍`, `榜`, `滂`, `膀`, `謗`, `臍`, `齋`, `齎`, `傳`, `囀`, `團`, `僥`, `撓`, `饒`, `檸`, `濘`, `獰`, `竈`, `蠅`, `攣`, `欒`) plus 8 high-value `既`/`艮` Jōyō/classic upgrades (`慨`, `概`, `節`, `櫛`, `褪`, `郷`, `響`, `饗`) to **100.0% stroke coverage**.

All 5 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`姻`, `縦`, `衝`, `郷`, `韓`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`.

## December 15 Round-9 competitive audit & 87.4%-stroke milestone wave (57 labels, 185 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #74 learner SQLite (`mnemonic-competitive-review-round9-2026-12-15.json`, excluding all 216 Round 1–8 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii pedagogical standards (zero competitor text or hooks copied). Overall retention was **10/24 (41.7%; Jōyō 5/10 = 50.0%)**, and **8/8 (100.0%)** of the full-coverage recent editorial-pass stories appearing in the draw (`審`, `皇`, `須`, `沽`, `溌`, `痰`, `竺`, `魎`) were independently retained (**32/32 = 100.0%** combined across Rounds 6–9), while surfacing 14 actionable findings (`俺`, `刑`, `桑`, `犯`, `策`, `堺`, `慟`, `晦`, `灸`, `煉`, `穹`, `蘆`, `蜘`, `麵`) and systemic omission families (`电`, multi-`又`, `動`, `开`, `久`, `虍`, `麥`). [Round-9 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round9-2026-12-15.json)

Following Round 9, **57 new independently reviewed KANJIDIC2-cited `selected-component-label` visual labels** and **185 independently reviewed replacement stories** across Passes 55–60 passed multi-pass editorial review:

- **Pass 55 (7 labels, 31 stories)**: added `必` “certain”, `亥` “sign of the hog”, `亦` “also”, `爰` “therefore”, `屰` “disobedient”, `兪` “at ease”, and `祭` “ritual”, upgrading all 31 Jōyō/classic family stories to **100.0% stroke coverage** (`密`, `泌`, `秘`, `蜜`, `謐`, `刻`, `劾`, `咳`, `核`, `該`, `骸`, `奕`, `恋`, `湾`, `蛮`, `跡`, `媛`, `援`, `暖`, `緩`, `塑`, `朔`, `逆`, `遡`, `喩`, `揄`, `楡`, `鍮`, `察`, `擦`, `際`).
- **Pass 56 (8 labels, 23 stories)**: added `朝` “morning”, `無` “nothingness”, `芻` “hay”, `雁` “wild goose”, `蜀` “green caterpillar”, `奉` “dedicate”, `益` “benefit”, and `巽` “southeast”, upgrading all 23 family stories (`嘲`, `廟`, `潮`, `憮`, `撫`, `蕪`, `皺`, `趨`, `雛`, `應`, `贋`, `鷹`, `濁`, `燭`, `髑`, `俸`, `捧`, `棒`, `溢`, `縊`, `隘`, `撰`, `選`; 51.0% → 99.4% strokes).
- **Pass 57 (4 labels, 32 stories)**: added `動` “move”, `麥` “wheat”, `开` “begin”, and `盧` “hut”; resolved all 14 Round-9 competitive audit findings (`俺`, `刑`, `桑`, `犯`, `策`, `堺`, `慟`, `晦`, `灸`, `煉`, `穹`, `蘆`, `蜘`, `麵`) plus all 18 systemic sweep siblings (`奄`, `庵`, `掩`, `縄`, `蝿`, `啜`, `綴`, `働`, `勲`, `型`, `荊`, `柩`, `畝`, `劇`, `濾`, `盧`, `遽`, `麩`) to **100.0% stroke coverage**.
- **Pass 58 (11 labels, 29 stories)**: added `咢` “outspokenly”, `夌` “to dawdle”, `就` “settle”, `散` “disperse”, `新` “new”, `滕` “rising water”, `盡` “exhaust”, `會` “meet”, `殿` “palace”, `蒙` “ignorance”, and `詹` “verbose”, upgrading all 29 family stories to **100.0% stroke coverage** (`愕`, `諤`, `鍔`, `顎`, `鰐`, `凌`, `稜`, `綾`, `菱`, `蹴`, `鷲`, `撒`, `霰`, `噺`, `薪`, `籐`, `藤`, `儘`, `燼`, `檜`, `獪`, `澱`, `臀`, `朦`, `檬`, `濛`, `憺`, `澹`, `譫`).
- **Pass 59 (14 labels, 36 stories)**: added `與` “participate in”, `尃` “to announce”, `解` “unravel”, `執` “tenacious”, `夜` “night”, `孰` “which”, `異` “uncommon”, `酋` “chieftain”, `君` “mister”, `星` “star”, `袁` “long kimono”, `連` “take along”, `蒦` “to measure”, and `某` “so-and-so”, upgrading all 36 stories (17 Jōyō) to **100.0% stroke coverage** (`欅`, `襷`, `搏`, `薄`, `蟹`, `邂`, `摯`, `蟄`, `贄`, `液`, `腋`, `鵺`, `塾`, `熟`, `戴`, `糞`, `翼`, `楢`, `鄭`, `窘`, `群`, `郡`, `猩`, `腥`, `醒`, `園`, `猿`, `遠`, `漣`, `縺`, `蓮`, `獲`, `穫`, `媒`, `煤`, `謀`).
- **Pass 60 (13 labels, 34 stories)**: added `賣` “betray”, `㐬` “a pennant”, `睘` “stare”, `菫` “the violet”, `害` “harm”, `師` “expert”, `春` “springtime”, `暴` “outburst”, `此` “this”, `皆` “everything”, `耆` “senility”, `華` “splendor”, and `丗` “thirty”, upgrading all 34 family stories to **100.0% stroke coverage** (`覿`, `贖`, `梳`, `流`, `琉`, `硫`, `環`, `還`, `勤`, `懃`, `割`, `轄`, `獅`, `篩`, `椿`, `蠢`, `曝`, `瀑`, `嘴`, `柴`, `疵`, `砦`, `紫`, `雌`, `楷`, `諧`, `階`, `嗜`, `鰭`, `嘩`, `樺`, `帯`, `棄`, `滞`).

All 6 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`勤`, `勲`, `媒`, `帯`, `滞`, `藤`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently guards against introducing any new duplicate English `visual-name` label text outside the frozen set of 21 legacy radical/variant pairs.

## December 15 Round-10 competitive audit & 90.3%-stroke milestone wave (16 labels, 200 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #75 learner SQLite (`mnemonic-competitive-review-round10-2026-12-15.json`, excluding all 240 Round 1–9 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii pedagogical standards (zero competitor text or hooks copied). Overall retention tied the all-time high at **14/24 (58.3%)**—including **7/10 (70.0%) on Jōyō** and **11/15 (73.3%) on recent editorial-pass stories with zero recent-pass rewrites (0/15)** (3/3 brand-new PR #75 entries `恋`, `暖`, `轄` retained)—while surfacing 10 refinements (`岡`, `民`, `邸`, `勿`, `埃`, `捺`, `狼`, `笏`, `褌`, `賽`) and 8 systemic sweep targets (`勿`, `民`, `氐`, `寒`/`塞`/`賽`, `矣`/`厶`, `示`, `軍`, and `堡`). [Round-10 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round10-2026-12-15.json)

Following Round 10, **16 new independently reviewed visual labels**—4 Kanji Alive Kangxi radical entries (`廴` “to stretch”, `匸` “to conceal”, `舛` “contrary”, `隶` “to capture”) and 12 KANJIDIC2-cited `selected-component-label` entries (`勿` “must not”, `民` “people”, `凶` “villain”, `戌` “sign of the dog”, `県` “prefecture”, `系` “lineage”, `並` “row”, `六` “six”, `亘` “span”, `乃` “whereupon”, `攸` “relaxed”, `五` “five”)—plus **200 independently reviewed replacement stories** across Passes 61–67 passed multi-pass editorial review:

- **Pass 61 (33 Jōyō stories)**: deep-coverage Jōyō sweep using existing approved labels (`襲`, `撲`, `藩`, `騒`, `瞬`, `癒`, `縮`, `薫`, `樹`, `導`, `爵`, `繭`, `験`, `燃`, `曇`, `憬`, `暦`, `態`, `幹`, `催`, `獣`, `嫌`, `鎌`, `韻`, `闘`, `糧`, `聴`, `嚇`, `輸`, `賢`, `穏`, `舗`, `窮`; 49.5% → 99.6% strokes, +271 Jōyō strokes).
- **Pass 62 (2 labels, 31 stories)**: added `勿` “must not” and `民` “people”; resolved all 10 Round-10 competitive findings plus all 8 systemic sweep families (`勿`, `刎`, `吻`, `忽`, `惚`, `惣`, `易`, `物`, `笏`, `葱`, `民`, `眠`, `罠`, `岡`, `邸`, `低`, `底`, `抵`, `砥`, `埃`, `俟`, `捺`, `噤`, `襟`, `狼`, `褌`, `輝`, `賽`, `寒`, `塞`, `堡`; 72.2% → 95.9% strokes).
- **Pass 63 (14 labels, 44 stories)**: added 4 Kanji Alive Kangxi radicals (`廴`, `匸`, `舛`, `隶`) and 10 KANJIDIC2 parent labels (`凶`, `戌`, `県`, `系`, `並`, `六`, `亘`, `乃`, `攸`, `五`), upgrading all 44 family and `覀` (*cover*) stories (`延`, `廷`, `建`, `廻`, `梃`, `涎`, `筵`, `誕`, `匹`, `区`, `医`, `匿`, `慌`, `網`, `魍`, `傑`, `磔`, `隷`, `悩`, `胸`, `脳`, `歳`, `滅`, `穢`, `蔑`, `懸`, `譜`, `冥`, `瞑`, `喧`, `萱`, `携`, `誘`, `躱`, `透`, `條`, `篠`, `伍`, `吾`, `遷`, `煙`, `腰`, `覇`, `譚`; 60.4% → 99.6% strokes).
- **Pass 64 (27 Jōyō stories)**: second deep-coverage Jōyō sweep using existing labels (`臓`, `嘱`, `属`, `隠`, `遮`, `漢`, `嫁`, `夢`, `塗`, `循`, `備`, `糖`, `寡`, `騰`, `艶`, `諮`, `懐`, `壊`, `輪`, `畿`, `慰`, `障`, `穀`, `隙`, `裾`, `遊`, `墜`; 52.9% → 98.7% strokes, +180 Jōyō strokes).
- **Pass 65 (30 Jōyō stories)**: Grade 2–8 Jōyō sweep using existing labels (`新`, `歌`, `宿`, `陸`, `満`, `能`, `単`, `渡`, `廊`, `堕`, `圏`, `惨`, `倫`, `葬`, `潟`, `齢`, `鯨`, `顕`, `錦`, `膚`, `虜`, `蓋`, `嫉`, `憤`, `噴`, `稲`, `窟`, `漆`, `膝`, `擁`; 58.2% → 98.8% strokes, +163 Jōyō strokes).
- **Pass 66 (20 high-stroke stories)**: 100%-coverage complex-kanji milestone wave (`鑿`, `靂`, `嚼`, `攪`, `轡`, `鑽`, `蠱`, `囁`, `嚥`, `麿`, `擡`, `嬲`, `讃`, `灘`, `擾`, `魏`, `鬩`, `嶽`, `儡`, `憊`; 41.2% → 100.0% strokes, +240 strokes).
- **Pass 67 (15 collision-breaking stories)**: broke 14 multi-kanji shared-cue clusters (`栖`, `梁`, `渠`, `画`, `据`, `晰`, `皙`, `湊`, `漲`, `滓`, `確`, `礁`, `脚`, `襖`, `髷`; 59.1% → 99.0% strokes, +77 strokes).

All 18 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`匹`, `区`, `医`, `圏`, `宿`, `廷`, `樹`, `漆`, `画`, `礁`, `穀`, `臓`, `艶`, `葬`, `覇`, `遷`, `邸`, `陸`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now also guards that every approved story's `labelClaim` resolves to an approved English `visual-name` claim and that no compound kanji self-binds its root occurrence.

## December 15 Round-11 competitive audit & 93.4%-stroke / 95.3%-Jōyō milestone wave (18 labels, 280 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #76 learner SQLite (`mnemonic-competitive-review-round11-2026-12-15.json`, excluding all 264 Round 1–10 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii pedagogical standards (zero competitor text or hooks copied). Overall retention climbed to a new all-time high of **16/24 (66.7%)**—including **7/10 (70.0%) on Jōyō (6/6 = 100.0% on `recentPass=true` Jōyō)**, **9/14 (64.3%) on frequent non-Jōyō**, and **12/15 (80.0%) on recent editorial-pass stories with zero recent-pass rewrites (0/15)** (12/13 = 92.3% on full-coverage recent passes; 2/2 brand-new PR #76 draws `延`, `晰` retained)—while surfacing 8 actionable refinements (`号`, `返`, `課`, `卦`, `唸`, `暢`, `伜`, `框`) and 8 systemic sweep families (`卜`, split `匚`, `卆`, `念`, `不`, `申`, `㕣`, `析`). [Round-11 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round11-2026-12-15.json)

Following Round 11, **18 new independently reviewed KANJIDIC2-cited `selected-component-label` visual labels** (`念` “wish”, `不` “negative”, `予` “beforehand”, `苗` “seedling”, `意` “idea”, `貴` “precious”, `敢` “daring”, `弟` “younger brother”, `将` “leader”, `豪` “overpowering”, `賓` “guest”, `鬲` “tripod”, `毋` “do not”, `鼠` “rat”, `它` “other”, `族` “tribe”, `契` “pledge”, `規` “standard”) and **280 independently reviewed replacement stories** across Passes 68–76 passed multi-pass editorial review across 15 independent review batches:

- **Pass 68 (30 Jōyō stories)**: Grade 2–8 Jōyō 100%-coverage sweep using existing labels (`殿`, `謹`, `酎`, `荷`, `城`, `景`, `接`, `座`, `亭`, `勃`, `婆`, `帽`, `掘`, `猛`, `逓`, `弱`, `親`, `黄`, `受`, `様`, `院`, `卒`, `唱`, `害`, `席`, `然`, `歴`, `程`, `統`, `総`; 58.5% → 100.0% strokes, +140 Jōyō strokes).
- **Pass 69 (2 labels, 33 stories)**: added `念` “wish” and `不` “negative”; resolved all 8 Round-11 competitive findings plus all Round-11 systemic sweep families (`号`, `返`, `課`, `卦`, `唸`, `暢`, `伜`, `框`, `枠`, `砕`, `粋`, `掛`, `叔`, `外`, `筐`, `匠`, `甚`, `堰`, `謳`, `嘔`, `軀`, `稔`, `捻`, `否`, `杯`, `胚`, `歪`, `盃`, `船`, `沿`, `蜥`, `伸`, `捜`; 78.3% → 99.7% strokes, +71 strokes).
- **Pass 70 (32 Jōyō stories)**: Grade 6–8 Jōyō 100%-coverage sweep (`奏`, `盟`, `窓`, `聖`, `誌`, `陛`, `充`, `刺`, `嗅`, `契`, `婚`, `宴`, `庶`, `慮`, `撃`, `暫`, `更`, `款`, `毀`, `浮`, `渉`, `湧`, `潤`, `狂`, `羨`, `謎`, `豪`, `踏`, `逝`, `閥`, `陰`, `鶏`; 66.6% → 100.0% strokes, +128 Jōyō strokes).
- **Pass 71 (16 labels, 47 stories)**: added 16 KANJIDIC2/Kangxi parent labels (`予`, `苗`, `意`, `貴`, `敢`, `弟`, `将`, `豪`, `賓`, `鬲`, `毋`, `鼠`, `它`, `族`, `契`, `規`), upgrading all 47 family stories (18 Jōyō) to **100.0% stroke coverage** (`序`, `揉`, `橘`, `矛`, `蹂`, `野`, `預`, `描`, `猫`, `錨`, `億`, `憶`, `臆`, `櫃`, `潰`, `遺`, `厳`, `巌`, `瞰`, `剃`, `梯`, `鵜`, `奨`, `醤`, `壕`, `濠`, `嬪`, `濱`, `融`, `隔`, `慣`, `毎`, `毒`, `竄`, `鼬`, `沱`, `舵`, `蛇`, `鉈`, `陀`, `駝`, `嗾`, `鏃`, `楔`, `禊`, `槻`, `窺`; 63.8% → 100.0% strokes, +237 strokes).
- **Pass 72 (26 high-stroke stories)**: complex-kanji 100%-coverage wave (`寵`, `瀧`, `纏`, `聾`, `薮`, `澤`, `燦`, `廠`, `癌`, `聳`, `膵`, `傀`, `傭`, `儚`, `厭`, `廓`, `慾`, `撚`, `棘`, `檄`, `蔭`, `薙`, `蟷`, `贅`, `躓`, `躙`; 46.0% → 100.0% strokes, +234 strokes).
- **Pass 73 (19 collision-breaking stories)**: broke multi-way shared-cue clusters (`上`, `下`, `七`, `九`, `可`, `吧`, `玄`, `哄`, `壬`, `弟`, `串`, `呂`, `囃`, `做`, `楯`, `匐`, `摺`, `梟`, `膣`; 53.5% → 100.0% strokes, +73 strokes).
- **Pass 74 (48 Jōyō stories)**: Grade 1–8 Jōyō 95%-milestone sweep (`浜`, `賃`, `邦`, `鋳`, `学`, `京`, `原`, `実`, `岸`, `病`, `緑`, `落`, `鼻`, `労`, `参`, `康`, `栄`, `案`, `覚`, `達`, `録`, `再`, `得`, `損`, `桜`, `築`, `綿`, `貸`, `並`, `幼`, `磁`, `絹`, `哲`, `堀`, `奔`, `寛`, `尋`, `庸`, `拶`, `捗`, `控`, `握`, `搭`, `普`, `柄`, `桁`, `楼`, `殊`; 71.2% → 100.0% strokes, +149 Jōyō strokes).
- **Pass 75 (25 high-stroke non-Jōyō stories)**: 91%-non-Jōyō milestone sweep (`厨`, `巽`, `搦`, `撻`, `攀`, `燵`, `瘴`, `蒲`, `螂`, `讐`, `豹`, `貂`, `辟`, `鎧`, `鞭`, `喀`, `峨`, `幌`, `淆`, `淘`, `游`, `猊`, `粥`, `糠`, `綯`; 53.0% → 100.0% strokes, +165 strokes).
- **Pass 76 (20 Jōyō stories)**: >80%-100%-bound Jōyō sweep (`滋`, `蒸`, `慈`, `泥`, `浸`, `涙`, `漏`, `狩`, `猟`, `獄`, `稼`, `粧`, `膨`, `蛍`, `袋`, `誓`, `逮`, `遅`, `銘`, `鎖`; 75.8% → 100.0% strokes, +60 Jōyō strokes).

All 29 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`上`, `下`, `京`, `億`, `原`, `参`, `可`, `哲`, `奨`, `庸`, `慮`, `捗`, `損`, `更`, `栄`, `毒`, `滋`, `猟`, `砕`, `磁`, `統`, `蒸`, `融`, `親`, `賃`, `酎`, `鋳`, `鎖`, `黄`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now also enforces that every approved label and English story has an independent reviewer (`reviewer != author`) and pairwise-disjoint non-empty bound stroke sets.

## December 15 Round-12 competitive audit & 97.7%-stroke / 97.6%-Jōyō milestone wave (76 labels, 565 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #77 learner SQLite (`mnemonic-competitive-review-round12-2026-12-15.json`, excluding all 288 Round 1–11 characters) was independently benchmarked against public WaniKani, KanjiDamage, Kanshudo, and Kanji Koohii pedagogical standards (zero competitor text or hooks copied). Overall retention held strong at **15/24 (62.5%)**—including **7/10 (70.0%) on Jōyō** and **9/12 (75.0%) on recent editorial-pass stories with zero recent-pass rewrites (0/12)** and 12/12 full stroke coverage—while showing that every partial-coverage `<100%` draw (`0/5` retained: `唐`, `袴`, `桿`, `蛭`, `腔`) required remediation alongside 4 additional refinements (`責`, `浜`, `鋸`, `隘`) and 7 systemic sweep families (`夸`, `夬`, `唐`, `彐`, `兵`, `巫`, `古`). [Round-12 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round12-2026-12-15.json)

Following Round 12, **76 new independently reviewed KANJIDIC2-cited `selected-component-label` visual labels** and **565 independently reviewed replacement stories** across **Passes 77–94** (+1,817 newly bound strokes across 35 independent review batches) lifted overall bound stroke coverage from `93.36%` to **`97.71%` (`40,831 / 41,787`, `99.32%` of the non-split KanjiVG ceiling)**, Jōyō bound stroke coverage from `95.31%` to **`97.62%` (`21,833 / 22,366`, `99.54%` of the non-split KanjiVG ceiling)**, and cut `storiesWithSharedCues` more than in half from `273` to **`132`**:

- **Pass 77 (26 stories)**: high-stroke 100%-bound sweep using existing approved labels (`羹`, `茜`, `萄`, `藉`, `蛾`, `螺`, `邊`, `闊`, `隧`, `鵞`, `鷺`, `亮`, `偲`, `函`, `噎`, `套`, `峻`, `捌`, `掠`, `榛`, `浚`, `甕`, `睾`, `碍`, `秤`, `站`; +141 strokes).
- **Pass 78 (17 labels, 57 stories)**: added `旡`, `气`, `关`, `圣`, `右`, `善`, `呉`, `段`, `亜`, `丑`, `雷`, `堅`, `兎`, `叟`, `將`, `丰`, `亞`, upgrading 57 family stories (25 Jōyō) to 100% bound (+273 strokes).
- **Pass 79 (6 labels, 42 stories)**: added `夸`, `夬`, `兵`, `唐`, `空`, `巫`; resolved all 9 Round-12 findings (`責`, `唐`, `浜`, `腔`, `袴`, `鋸`, `桿`, `蛭`, `隘`) plus all 7 Round-12 systemic sweep families (+85 strokes).
- **Pass 80 (9 labels, 37 stories)**: added `戠`, `斉`, `奐`, `戔`, `夏`, `沙`, `冐`, `單`, `乎`, upgrading 37 family stories (21 Jōyō) to 100% bound (+138 strokes).
- **Pass 81–82 (2 labels, 45 stories)**: added `后` and `畏`; broke multi-way collision clusters and upgraded Jōyō/non-Jōyō targets to 100% bound (+125 strokes).
- **Pass 83–90 (244 stories)**: systematic Jōyō (`Passes 83, 85, 87`: 94 Jōyō stories) and non-Jōyō (`Passes 84, 86, 88, 89, 90`: 150 stories) 100%-coverage completeness sweeps (+607 strokes).
- **Pass 91 (23 labels, 38 Jōyō stories)**: added `未`, `末`, `曹`, `布`, `友`, `壮`, `州`, `尤`, `卸`, `制`, `屏`, `象`, `乗`, `亟`, `為`, `卬`, `𠂢`, `鬯`, `隊`, `従`, `楽`, `与`, `彦`, bringing 35 Jōyō kanji—including 29-stroke `鬱`, `薬`, `像`, `顔`, `滝`, `墜`, `縦`, `就`, `御`, `製`, `塀`, `剰`, `極`, `偽`—to **100.0% bound** and 3 (`憲`, `挙`, `誉`) to their exact KanjiVG ceiling (+118 Jōyō strokes).
- **Pass 92 (19 labels, 29 stories)**: added `希`, `虐`, `来`, `奥`, `眉`, `粛`, `殷`, `曳`, `囟`, `叉`, `柬`, `匆`, `圭`, `竒`, `卵`, `微`, `産`, `裁`, `両`, upgrading 26 stories to 100% bound and 3 (`黴`, `懣`, `瞞`) to their exact non-split ceiling (+141 strokes).
- **Pass 93 (25 Jōyō stories)**: final Jōyō `>=2`-stroke sweep (`勝`, `峡`, `狭`, `薦`, `賓`, `僅`, `寝`, `乾`, `兼`, `前`, `勧`, `夜`, `帝`, `旅`, `楽`, `権`, `歓`, `渋`, `潔`, `率`, `監`, `繊`, `蔵`, `覧`, `観`; +62 Jōyō strokes, all at exact non-split KanjiVG ceiling).
- **Pass 94 (28 non-Jōyō stories)**: high-stroke non-Jōyō & collision-breaking sweep (`馨`, `斡`, `歎`, `徽`, `槇`, `爾`, `膂`, `嫣`, `懊`, `瞼`, `蹙`, `鬣`, `倦`, `叡`, `嗤`, `捲`, `搔`, `犀`, `繋`, `繫`, `驟`, `咎`, `奧`, `嬉`, `耀`, `號`, `蝋`, `顰`; +127 strokes, breaking `['脈', '膂']`, `['似', '倦']`, and `['繋', '繫']`).

All 26 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`倹`, `光`, `兵`, `写`, `剣`, `威`, `孔`, `寿`, `差`, `帝`, `式`, `患`, `提`, `楽`, `権`, `歓`, `沃`, `漆`, `率`, `縦`, `肺`, `腎`, `苦`, `費`, `賓`, `陥`) were verified for scene-to-sense alignment and updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now also guards that no non-self approved English story binds any of the 14 retired stroke-cue / priority-drawing labels.

## December 15 Round-13 competitive audit & 100%-corpus Tier-2 editorial completion wave (12 labels, 469 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #78 learner SQLite (`mnemonic-competitive-review-round13-2026-12-15.json`, excluding all 312 Round 1–12 characters) achieved **24/24 (100.0%) stroke coverage** and **17/24 (70.8%) independent retention**—including **8/10 (80.0%) on Jōyō** and **11/11 (100.0%) on non-PR78 recent editorial passes**—while surfacing 7 refinements (`科`, `吹`, `籾`, `滲`, `筍`, `鉾`, `錚`) and 4 unlabeled systemic component families (`刃`, `爭`, `旬`, `參`/`参`). [Round-13 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round13-2026-12-15.json)

In parallel, all remaining **1,004** legacy full-coverage stories not yet touched by Passes 1–94 were audited across 10 independent read-only review batches (**562/1,004 retained as solid**; **171 flagged for rewrite**; **271 flagged for polish**). Every single actionable Tier-2 finding (**441** stories, retaining `休`'s test-pinned phrasing in `tests/test_project.py`)—plus all Round-13 findings, systemic label families, and final non-split stroke-closure / stroke-speak cleanup targets—passed independent multi-batch editorial review across **Passes 95–104** (**12 new KANJIDIC2-backed `selected-component-label` visual labels** and **469 independently approved replacement stories**), bringing **100.0% of all 3,636 stories in the database** to independently audited & verified quality, lifting overall bound stroke coverage to **`97.82%` (`40,877 / 41,787`; `99.43%` of the non-split KanjiVG ceiling)** and Jōyō bound stroke coverage to **`97.65%` (`21,840 / 22,366`; `99.57%` of the non-split ceiling)**, and reducing `storiesWithSharedCues` to **`131`**:

- **Passes 95–98 (171 stories)**: all 171/171 Tier-2 serious legacy rewrites across Grade 1–3 (`Pass 95`: 50), Grade 3–6 (`Pass 96`: 50), Grade 8 Jōyō (`Pass 97`: 43), and frequent non-Jōyō (`Pass 98`: 28), preserving exact approved component occurrences while eliminating unbound false-radical distractors, ambiguous clozes, and weak imagery.
- **Passes 99–101 (270 stories)**: Tier-2 legacy polishes across Grade 1–6 (`Pass 99`: 74, retaining `休`'s pinned test fixture wording), Grade 8 Jōyō (`Pass 100`: 86, including Round-13 `吹` and completing 100% of all 2,136 Jōyō kanji), and frequent non-Jōyō (`Pass 101`: 110, completing 100% of all 3,636 stories).
- **Pass 102 (6 labels, 13 stories)**: added `刃` “blade”, `爭` “fight”, `旬` “ten-day period”, `參` “visiting”, `参` “participate”, and `歹` “bare bone”; resolved all remaining Round-13 findings (`科`, `鉾`, `籾`, `滲`, `筍`, `錚`) plus all sibling derivatives (`忍`, `靭`, `諍`, `瀞`, `殉`, `絢`, `惨`) into concise 2–3-cue scenes free of stroke-speak.
- **Pass 103 (3 labels, 9 stories)**: added `飛` “fly”, `襄` “rise”, and `夐` “distant”, recovering +46 additional bindable strokes (`飜` 21/21, `攘` 20/20, `瓊` 18/18, `承` 8/8, `摂`, `謄`, `嚢`, `蒙`, `眷`) and breaking the `('eight', 'mouth')` shared-cue collision on `嚢`.
- **Pass 104 (3 labels, 6 stories)**: added `太` “plump”, `斥` “reject”, and `于` “going”, eliminating the remaining `dot stroke` (`駄`, `訴`) and `hooked vertical stroke` (`芋`, `紆`, `宇`, `迂`) component splits.

All 34 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`久`, `凸`, `凹`, `劣`, `千`, `午`, `半`, `吉`, `容`, `尺`, `岐`, `干`, `志`, `斥`, `旬`, `氏`, `漁`, `漠`, `独`, `由`, `略`, `疫`, `祉`, `紋`, `累`, `練`, `翌`, `胃`, `臣`, `興`, `華`, `行`, `訟`, `賂`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now also enforces corpus-wide prose hygiene and positive cue framing (terminal punctuation, minimum 10-word substance, and zero negated `"without <cue>"` patterns across all 3,636 approved English stories).

## December 15 Round-14 competitive audit & corpus-wide false-radical distractor elimination wave (2 labels, 64 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #79 learner SQLite (`mnemonic-competitive-review-round14-2026-12-15.json`, excluding all previously audited Round 1–13 characters) reached a new all-time high of **20/24 (83.3%) independent retention** with **0/24 rewrites**—including **10/10 (100.0%) on Jōyō**, **4/4 (100.0%) on PR #79 draws**, and **24/24 at KanjiVG's bindable stroke ceiling**—while flagging 4 non-Jōyō polishes (`邑`, `圭`, `辻`, `喬`). [Round-14 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round14-2026-12-15.json)

Guided by Round 14's finding on `邑`, a corpus-wide scan across all 3,636 stories surfaced the last **58** stories containing `>= 2` unbound high-risk false-radical words (6 with `>= 3`, 22 Jōyō with `2`, and 30 non-Jōyō with `2`). Together with 2 new KANJIDIC2-backed visual labels (`因` “cause” collapsing `恩`/`姻`/`咽` from 4 split cues to 2 crisp cues, and `巳` “sign of the snake or serpent” retiring `visual-u5df3-closed-box-with-upturned-tail` on `祀`) and the 3 remaining Round-14 polishes (`圭`, `辻`, `喬`), all **64** stories passed independent review across **Passes 105–106**:

- **Pass 105 (2 labels, 31 stories)**: added `因` “cause” and `巳` “sign of the snake or serpent”; cleaned all 6 `>= 3`-distractor stories (`於`, `神`, `恩`, `冶`, `削`, `皺`), all 22 2-distractor Jōyō stories (`市`, `才`, `父`, `湯`, `県`, `無`, `境`, `耕`, `肥`, `険`, `暮`, `郷`, `亀`, `柳`, `泌`, `畝`, `繰`, `耐`, `脱`, `蜜`, `離`, `需`), plus `姻`, `咽`, and `祀`.
- **Pass 106 (33 stories)**: cleaned all 30 2-distractor non-Jōyō stories (`些`, `伊`, `凛`, `卯`, `哉`, `嶺`, `朔`, `樺`, `珀`, `琳`, `禱`, `笠`, `遙`, `邑`, `雛`, `饗`, `鷲`, `儂`, `冽`, `噛`, `囮`, `檸`, `氈`, `滂`, `疹`, `盪`, `眇`, `穽`, `覗`, `鵺`) plus the remaining 3 Round-14 polishes (`圭`, `辻`, `喬`).

All 5 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`亀`, `姻`, `県`, `郷`, `険`) were updated alongside `MATCH_SHA256`, `visual-u5df3-closed-box-with-upturned-tail` was added to the retired non-self visual-label guard, and `tests/test_mnemonic_corpus.py` now permanently guards against introducing `>= 2` unbound high-risk false-radical distractor words in any approved English story across all 3,636 characters.

## December 16 Round-15 competitive audit & 100%-Kyōiku zero-distractor wave (116 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #80 learner SQLite (`mnemonic-competitive-review-round15-2026-12-16.json`, excluding all 264 previously audited Round 1–14 characters) retained **15/24 (62.5%)** (`10/14 = 71.4%` non-Jōyō) while confirming that `丹`, `虐`, `慶`, and `徽` are already at KanjiVG's structural binding ceiling and surfacing 9 actionable prose/distractor cleanups (`晴`, `六`, `丹`, `虐`, `慶`, `徽`, `辿`, `蛆`, `跋`). [Round-15 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round15-2026-12-16.json)

Guided by Round 15's catch on Grade-1 `六` (`"wooden lid"`), a targeted scan across all **1,026** elementary-school Kyōiku kanji (Grades 1–6) identified every story containing even a **single** unbound high-risk false-radical word (only 108 across all 1,026 characters). Every single one—together with all 9 Round-15 remediations—passed independent review across **Passes 107–109** (`116` stories across 6 independent review batches), bringing **100.0% of all 1,026 Grade 1–6 Kyōiku kanji** to **zero unbound high-risk false-radical distractors**:

- **Pass 107 (35 stories)**: all 27 remaining Grade 1–2 single-distractor cleanups (`六`, `十`, `四`, `天`, `字`, `立`, `赤`, `作`, `友`, `回`, `国`, `園`, `場`, `室`, `昼`, `社`, `組`, `線`, `色`, `親`, `通`, `遠`, `里`, `雲`, `頭`, `鳥`, `麦`) plus all 8 remaining Round-15 remediations (`晴`, `丹`, `虐`, `慶`, `徽`, `辿`, `蛆`, `跋`).
- **Pass 108 (31 stories)**: all 31 remaining Grade-3 single-distractor cleanups (`他`, `倍`, `全`, `取`, `向`, `君`, `商`, `守`, `州`, `待`, `意`, `投`, `持`, `放`, `整`, `昔`, `根`, `歯`, `湖`, `界`, `発`, `登`, `着`, `研`, `者`, `葉`, `農`, `追`, `銀`, `陽`, `階`).
- **Pass 109 (50 stories)**: all 50 remaining Grade 4–6 single-distractor cleanups (`佐`, `共`, `加`, `協`, `季`, `必`, `愛`, `折`, `景`, `束`, `熱`, `管`, `群`, `芸`, `菜`, `郡`, `阪`, `飯`, `仏`, `厚`, `因`, `囲`, `在`, `基`, `布`, `師`, `復`, `減`, `祖`, `禁`, `税`, `罪`, `規`, `豊`, `領`, `飼`, `仁`, `俵`, `優`, `党`, `刻`, `劇`, `奮`, `律`, `看`, `紅`, `補`, `警`, `貴`, `除`).

All 6 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`仁`, `党`, `束`, `親`, `農`, `領`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` further tightened the frozen gloss-inherent allowlist from `13` to `10` entries (removing `雲`, `飯`, and `鳥`).

## December 16 Round-16 competitive audit & 100%-corpus zero-distractor, positive-cue, and hygiene completion wave (319 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #81 learner SQLite (`mnemonic-competitive-review-round16-2026-12-16.json`, excluding all 288 previously audited Round 1–15 characters) retained **15/24 (62.5%)** (`7/10` Jōyō, `8/14` non-Jōyō) while confirming `石`, `興`, and `帥` are already at KanjiVG's non-split structural binding ceiling and surfacing 8 actionable prose/distractor/negated-cue refinements (`石`, `帥`, `遥`, `悉`, `捧`, `瀑`, `寥`, `鑽`—bridging Kanjipedia sense 2 “boring into something” with KANJIDIC2's fire-drill gloss). [Round-16 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round16-2026-12-16.json)

Guided by Round 16's catches on `寥` (negated `"no longer rise to soar"`) and single false-radical distractors (`遥`, `悉`, `捧`, `瀑`), corpus-wide scans across all **3,636** approved English stories identified and resolved **every remaining**:
- negated bound cue (`14` stories corpus-wide),
- unbound high-risk false-radical distractor across **100% of Grade-8 Jōyō** (`123` stories, completing **2,136 / 2,136 Jōyō kanji**) AND **100% of all non-Jōyō** (`170` stories, completing **3,636 / 3,636 stories corpus-wide**),
- raw meta-language / stroke-speak (`民`, `桔`, `頂`) and `> 45`-word length outlier (`垣`, `芻`, `鹼`).

All **319** replacement stories passed 16 independent read-only review batches across **Passes 110–118**:

- **Pass 110 (21 stories)**: all 8 actionable Round-16 remediations (`石`, `帥`, `遥`, `悉`, `捧`, `瀑`, `寥`, `鑽`) plus all 13 other corpus-wide negated-cue stories (`望`, `暴`, `割`, `寡`, `捗`, `轄`, `露`, `淀`, `挽`, `稜`, `麒`, `倶`, `儘`).
- **Passes 111–113 (122 stories)**: all remaining Grade-8 Jōyō single-distractor cleanups (`Pass 111`: 41, `Pass 112`: 41, `Pass 113`: 40), bringing **2,136 / 2,136 Jōyō kanji** to zero unbound high-risk false-radical distractors.
- **Passes 114–117 (170 stories)**: all remaining non-Jōyō single-distractor cleanups (`Pass 114`: 43, `Pass 115`: 43, `Pass 116`: 43, `Pass 117`: 41), bringing **3,636 / 3,636 stories corpus-wide** to zero unbound high-risk false-radical distractors.
- **Pass 118 (6 stories)**: final meta-language / stroke-speak and `> 45`-word length outlier sweep (`民`, `桔`, `頂`, `垣`, `芻`, `鹼`), leaving zero stories containing `kanji`/`radical`/`corner stroke` and all 3,636 stories at `10–45` words.

All 14 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`併`, `占`, `呈`, `囚`, `垣`, `堆`, `戒`, `捗`, `斑`, `斜`, `爽`, `碁`, `随`, `髄`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces across all 3,636 approved English stories: (1) zero unbound high-risk false-radical words outside each character's own gloss-inherent meaning (shrinking the multi-word allowlist to `{"麓"}`), (2) zero direct negated-cue constructions (`without`/`no longer`/`never`/`cannot`/`can't`/`not to`), (3) zero raw meta-language (`kanji`, `radical`, `corner stroke`), and (4) crisp `10–45`-word bounds.

## December 16 Round-17 competitive audit, parent-component stroke-closure & derivative-distractor elimination wave (2 labels, 70 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #82 learner SQLite (`mnemonic-competitive-review-round17-2026-12-16.json`, excluding all 359 previously audited Round 1–16 characters) retained **17/24 (70.8%)**—including **8/10 (80.0%) on Jōyō** and **9/14 on non-Jōyō**—while surfacing three systemic upgrades: (1) relabeling `习` (`visual-u4e60-hook-with-two-ticks`, used solely on `羽`) from stroke-speak to `"curved plume"`, (2) upgrading stories where a larger KanjiVG parent component already had an approved visual-name label (like `焉` `止`→`正`) or collapsed duplicate split `囗` outer-enclosure bindings (like `蘊` via new KANJIDIC2 label `囚` `"criminal"`, plus `錮`/`涸`/`薔`), and (3) eliminating derivative/compound false-radical words (like `哄`'s `"roofed"`) across all 3,636 stories. [Round-17 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round17-2026-12-16.json)

Both visual labels and all **70** stories passed 4 independent read-only review batches across **Passes 119–120**, lifting overall bound stroke coverage by **+33 strokes** to **`97.90%` (`40,910 / 41,787`)** and adding **10 new 100%-bound kanji** (`老`, `衡`, `柾`, `殆`, `醍`, `顚`, `顛`, `填`, `哮`, `孕`):

- **Pass 119 (2 labels, 31 stories, +33 bound strokes)**: added KANJIDIC2 label `visual-u56da-criminal` (`囚` `"criminal"`, `meaning[2]`), refined `visual-u4e60-hook-with-two-ticks` (`习` `"curved plume"`), resolved all 7 Round-17 findings (`羽`, `恒`, `麒`, `哄`, `懃`, `焉` 8/11→9/11, `蘊` 19/19 via `囚`), upgraded 21 parent-component stroke-gain stories (`虫`, `矢`, `老` 6/6, `従`, `貴`, `衡` 16/16, `戚`, `遣`, `叢` 7/18→14/18, `亦`, `柾` 9/9, `殆` 9/9, `醍` 16/16, `顚` 19/19, `顛` 19/19, `填` 13/13, `哮` 10/10, `孕` 5/5, `聚`, `拵`, `娜`), and collapsed the last 3 duplicate split `囗` outer-enclosure stories (`錮`→`固`, `涸`→`固`, `薔`→`回`).
- **Pass 120 (39 stories)**: eliminated every remaining derivative/compound high-risk false-radical distractor (`roofed`, `wooded`, `watery`, `fiery`, `stony`, `snowy`, `windy`, `rainy`, `cloudy`, `icy`, `doorway`, `gateway`, `sunlit`, `moonlit`, `foothill`, `handful`, `eyebrow`, `footprint`, `rooftop`) across all 3,636 stories (`出`, `母`, `返`, `制`, `額`, `呼`, `存`, `奥`, `娘`, `峰`, `扶`, `撮`, `溺`, `翻`, `舗`, `辛`, `辣`, `魔`, `曝`, `梢`, `蝶`, `迦`, `閃`, `鱗`, `埜`, `倶`, `嘯`, `嚙`, `奕`, `框`, `毟`, `涅`, `淆`, `滓`, `濾`, `玻`, `褪`, `霰`, `黍`).

The single overlapping pinned entry in `data/learner/mnemonic-examples.json` (`翻`) was updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces zero unbound high-risk false-radical words across all 74 core + derivative forms.

## December 16 Round-18 competitive audit & systemic KANJIDIC2 stroke-cue-collapse wave (13 labels, 42 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #83 learner SQLite (`mnemonic-competitive-review-round18-2026-12-16.json`, excluding all 383 previously audited Round 1–17 characters) retained **18/24 (75.0%)**—including **11/14 (78.6%) on non-Jōyō** and **24/24 (100.0%) at KanjiVG's maximal bindable stroke ceiling**—while surfacing 6 actionable refinements (`個`, `恩`, `衰`, `櫓`, `閾`, and `瀉`'s medical bowel-evacuation polysemy fix) and a high-leverage systemic class of unlabeled KANJIDIC2 parent components (`或`, `寫`, `死`, `武`, `憂`, `區`, `侖`, `弗`, `臽`, `旧`, `寿`, `冘`, `冏`) whose absence forced 37 stories (including 17 core Jōyō kanji) into multi-piece `stroke-cue` splits (`horizontal stroke`, `vertical stroke`, `leftward sweep`, `shallow cover`, `frame open at the bottom`, `box open on the right`, `wrapping hook`). [Round-18 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round18-2026-12-16.json)

All **13** new KANJIDIC2-backed visual labels and all **42** replacement stories passed 3 independent read-only review batches across **Passes 121–122**, eliminating 45+ `stroke-cue` split bindings while maintaining **`97.90%` (`40,910 / 41,787`)** overall / **`97.69%` (`21,849 / 22,366`)** Jōyō bound stroke coverage and **0 / 3,636** core or derivative high-risk false-radical distractors:

- **Pass 121 (9 labels, 28 stories)**: added KANJIDIC2 visual labels `或` `"possibly"`, `寫` `"copy"`, `死` `"death"`, `武` `"warrior"`, `憂` `"melancholy"`, `區` `"ward"`, `侖` `"think"`, `弗` `"dollar"`, and `臽` `"pit"`; resolved all 6 Round-18 findings (`個`, `恩`, `衰`, `櫓`, `閾`, and `瀉`'s medical bowel-evacuation fix) and collapsed stroke-cue splits across 10 core Jōyō kanji (`域`, `惑`, `葬`, `賦`, `優`, `倫`, `論`, `輪`, `沸`, `費`) plus 13 non-Jōyō kanji (`國`, `閾`, `瀉`, `屍`, `斃`, `鵡`, `擾`, `嘔`, `謳`, `軀`, `綸`, `彿`, `焰`, `餡`).
- **Pass 122 (4 labels, 14 stories)**: added KANJIDIC2 visual labels `旧` `"old times"`, `寿` `"congratulations"`, `冘` `"doubtful"`, and `冏` `"clear"`, collapsing `vertical stroke`, `leftward sweep`, `shallow cover`, and `frame open at the bottom` splits across 7 core Jōyō kanji (`商`, `児`, `稲`, `陥`, `鋳`, `枕`, `沈`) and 7 non-Jōyō kanji (`焔`, `涛`, `祷`, `眈`, `耽`, `橘`, `裔`).

All 5 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`葬`, `衰`, `費`, `鋳`, `陥`) were updated alongside `MATCH_SHA256`.

## December 16 Round-19 competitive audit, systemic parent-component collapse & 92-word Tier-2 radical-distractor guard wave (31 labels, 142 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #84 learner SQLite (`mnemonic-competitive-review-round19-2026-12-16.json`, excluding all 407 previously audited Round 1–18 characters) retained **16/24 (66.7%)** (`6/10` Jōyō, `10/14` non-Jōyō) while surfacing 5 prose/coherence refinements (`受`, `押`, `孔`, `巴`, `佇`) and 3 high-impact systemic findings (`賃` decomposing Jōyō `任`, `饗` decomposing Jōyō `郷`, and `輌` missing already-approved `両` while pasting raw dictionary `"numerary adjunct"`). [Round-19 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round19-2026-12-16.json)

Corpus-wide structural and lexical scans guided by Round 19 produced **31 new KANJIDIC2-backed visual-name labels** and **142 replacement stories** across 7 independent read-only review batches (**Passes 123–126**), lifting overall bound stroke coverage by **+43 strokes** to **`98.00%` (`40,953 / 41,787`; `3,331 / 3,636` 100%-bound kanji)** and Jōyō coverage to **`97.74%` (`21,861 / 22,366`)**, adding **17 new 100%-bound kanji**, and cutting corpus-wide `-stroke-cue` occurrences from `471` down to **`416` (`-55`)**:

- **Pass 123 (19 labels, 53 stories, +38 bound strokes, 14 new 100%-bound kanji)**: added KANJIDIC2 visual labels `任` `"responsibility"`, `郷` `"home town"`, `升` `"measuring box"`, `夭` `"calamity"`, `帯` `"sash"`, `愛` `"love"`, `蔵` `"storehouse"`, `亭` `"pavilion"`, `属` `"belong"`, `丈` `"measure"`, `声` `"voice"`, `喜` `"rejoice"`, `乏` `"scarce"`, `号` `"number"`, `睿` `"intelligence"`, `聚` `"assemble"`, `戚` `"relatives"`, `卷` `"volume"`, and `絜` `"marking line"`; resolved all 8 Round-19 findings (`受`, `賃`, `押`, `孔`, `巴`, `饗`, `佇`, `輌`) plus `顕` (`"glyph"` meta-term), collapsed 17 existing-label stroke-cue/stroke-gain stories (`列`, `放`, `死`, `残`, `探`, `頂`, `渇`, `悠`, `垣`, `迭`, `串`, `殊`, `殖`, `汰`, `邦`, `殲`, `艱`), and upgraded 27 new-label parent-component stories (`凭`, `響`, `飛` 1/9→4/9, `昇`, `笑`, `妖`, `沃`, `添`, `吞`, `呑`, `喬`, `滞`, `曖`, `臓`, `停`, `嘱`, `杖`, `仗`, `馨`, `嬉`, `貶`, `號`, `叡`, `驟`, `蹙`, `倦`, `潔`).
- **Pass 124 (12 labels, 20 stories, +5 bound strokes, 3 new 100%-bound kanji)**: added KANJIDIC2 visual labels `雍` `"softening"`, `匈` `"turmoil"`, `孛` `"comet"`, `烝` `"offer"`, `丙` `"third class"`, `丸` `"pills"`, `冉` `"tan"`, `匡` `"assist"`, `壹` `"number one"`, `巠` `"flowing water"`, `以` `"by means of"`, and `戉` `"arms"`, collapsing stroke-cue splits and closing strokes across 10 core Jōyō (`擁`, `胸`, `勃`, `蒸`, `病`, `柄`, `執`, `再`, `似`, `越`) and 10 non-Jōyō kanji (`甕`, `髯`, `框`, `筐`, `噎`, `饐`, `勁`, `痙`, `脛`, `頸`).
- **Pass 125 (28 stories)**: eliminated 100% of non-gloss-inherent unbound Tier-2 Kangxi radical distractors (`flesh`, `spear`/`spears`, `grain`/`grains`, `altar`/`altars`, `cliff`/`cliffs`, `net`/`nets`, `arrow`/`arrows`, `tiger`/`tigers`, plus `rice` on `顆`) across all 3,636 stories (`咀`, `哮`, `尊`, `珪`, `明`, `蟹`, `冑`, `敢`, `標`, `逆`, `朦`, `瀑`, `石`, `端`, `躊`, `際`, `俎`, `征`, `溶`, `疇`, `米`, `粉`, `精`, `臼`, `舌`, `蕎`, `類`, `顆`).
- **Pass 126 (41 stories)**: eliminated 100% of non-gloss-inherent unbound `white` (`白`) and `village`/`villages` (`⻏`) distractors across all 3,636 stories (`側`, `匙`, `奸`, `島`, `撥`, `曝`, `染`, `濤`, `燐`, `琲`, `礎`, `糊`, `緋`, `翳`, `肪`, `胱`, `芝`, `蕪`, `躾`, `雪`, `餅`, `髑`, `鹵`, `会`, `古`, `堂`, `智`, `曽`, `棒`, `楡`, `欲`, `禍`, `秘`, `租`, `穫`, `簿`, `絵`, `議`, `資`, `賎`, `閻`), also removing unbound `"bone"` from `撥`.

All 7 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`垣`, `孔`, `沃`, `滞`, `臓`, `蒸`, `賃`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces zero unbound high-risk false-radical words across **92** core, derivative, and Tier-2 Kangxi radical terms plus bans raw `"numerary adjunct"` and `"glyph"` meta-language across all 3,636 stories.

## December 16 Round-20 competitive audit, geometric visual-label overhaul & Jōyō parent-component de-fragmentation wave (45 label updates/additions, 106 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #85 learner SQLite (`mnemonic-competitive-review-round20-2026-12-16.json`, excluding all 431 previously audited Round 1–19 characters) retained **15/24 (62.5%)** (`6/10` Jōyō, `9/14` non-Jōyō; including newly upgraded Pass-124 `病`) while surfacing two high-leverage systemic opportunities: (1) replacing remaining multi-host geometric stroke-speak visual labels (`three bars with splayed legs`, `triangle over crossed legs`, `dotted bars with splayed legs`, `roof over box and blade`, `framed stem with splayed legs`, `box over stacked bars`, `crossed step`, `bent hook`, `stacked crosses`, `crossed strokes`, `triangle over moon`) with vivid concrete pictorial or KANJIDIC2 labels, and (2) collapsing 3–5 fragmented sub-piece bindings into 34 famous Jōyō KANJIDIC2 parent components (`能`, `庶`, `堂`, `慮`, `充`, `原`, `敬`, `幾`, `発`, `務`, `宿`, `尉`, `度`, `徴`, `戒`, `替`, `最`, `荒`, `夢`, `巻`, `算`, `達`, `頻`, `保`, `備`, `冥`, `別`, `卓`, `厳`, `向`, `困`, `奏`, `完`, `封`). [Round-20 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round20-2026-12-16.json)

All **45** label changes (`10` in-place geometric relabels + `35` new KANJIDIC2 visual-name labels, bringing total approved English visual labels to `794`) and all **106** replacement stories passed 6 independent read-only review batches across **Passes 127–129**, lifting overall bound stroke coverage to **`98.02%` (`40,959 / 41,787`; `3,333 / 3,636` 100%-bound kanji)**, cutting remaining stroke-speak `-stroke-cue` occurrences from `416` to **`382` (`-34`)**, and permanently retiring `visual-u4e42-stroke-cue` (`"crossed strokes"`) and `visual-u43cd-triangle-over-moon` (`"triangle over moon"`) to **0 hosts** corpus-wide:

- **Pass 127 (7 geometric relabels, 1 new KANJIDIC2 label `乂` `"mow"`, 47 stories, +4 bound strokes)**: upgraded `𡗗` → `"trestle"` (`奉`, `奏`, `実`, `春`, `榛`, `泰`, `秦`), `夋` → `"strider"` (`峻`, `浚`, `竣`, `逡`, `酸`, `駿`), `𠔉` → `"scroll rack"` (`券`, `圏`, `巻`), `龹` → `"sparks frame"` (`騰`), `俞` → `"dugout canoe"` (`癒`, `諭`, `輸`, plus collapsing `愉`), `朿` → `"thorn"` (`刺`, `棘`, plus collapsing `策` and closing `棗` `+4` strokes → `12/12`), and `堇` → `"clay brick"` (`謹`, `饉`); added `visual-u4e42-mow` (`乂` `"mow"`, `meaning[1]`) across all 17 hosts (`丈`, `凶`, `刈`, `刹`, `区`, `史`, `吏`, `図`, `希`, `弑`, `文`, `更`, `殺`, `気`, `淆`, `肴`, `鬣`) retiring `visual-u4e42-stroke-cue` to 0 hosts; and resolved Round-20 `乃` (targeting `meaning[1]` `"from"`), `會`, and `屁`.
- **Pass 128 (20 Jōyō KANJIDIC2 parent labels, 28 stories, +2 bound strokes)**: added `能` `"ability"`, `庶` `"commoner"`, `堂` `"hall"`, `慮` `"prudence"`, `充` `"fill"`, `原` `"meadow"`, `敬` `"respect"`, `幾` `"how many"`, `発` `"departure"`, `務` `"task"`, `宿` `"inn"`, `尉` `"military officer"`, `度` `"degrees"`, `徴` `"symptom"`, `戒` `"commandment"`, `替` `"substitute"`, `最` `"utmost"`, `荒` `"wild"`, `夢` `"dream"`, and `巻` `"scroll"`, collapsing 3–5 fragmented cues across Round-20 `熊`, `遮`, `瞠`, `濾`, plus `態`, `罷`, `能` (retiring `visual-u43cd-triangle-over-moon` to 0 hosts), `統`, `銃`, `願`, `源`, `警`, `驚`, `機`, `磯`, `廃`, `溌`, `霧`, `縮`, `慰`, `渡`, `懲`, `械`, `潜`, `撮`, `慌`, `儚`, and `捲` (`+2` strokes → `11/11`).
- **Pass 129 (3 geometric relabels, 14 Jōyō KANJIDIC2 parent labels, 31 stories)**: upgraded `㐄` → `"dancing clogs"` (`瞬`, `舜`, `舞`, `降`), `丂` → `"curved clasp"` (`巧`, `拷`, `朽`, `考`), and `爻` → `"trellis"` (`學`, `攀`, `攪`, `爽`, `爾`, `駁`); and added `算` `"calculate"`, `達` `"accomplished"`, `頻` `"repeatedly"`, `保` `"protect"`, `備` `"equip"`, `冥` `"dark"`, `別` `"diverge"`, `卓` `"desk"`, `厳` `"stern"`, `向` `"facing"`, `困` `"quandary"`, `奏` `"play music"`, `完` `"completion"`, and `封` `"closing"` across `纂`, `簒`, `撻`, `燵`, `瀕`, `顰`, `堡`, `憊`, `瞑`, `捌`, `棹`, `巌`, `餉`, `梱`, `湊`, `浣`, and `幇`.

All 8 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`区`, `圏`, `更`, `源`, `潜`, `爽`, `統`, `酸`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently locks `visual-u4e42-stroke-cue` and `visual-u43cd-triangle-over-moon` into `retired_labels`.

## December 16 Round-21 competitive audit, zero-katakana/kana sweep, geometric-label retirements & 119-word Tier-3 distractor guard wave (8 label updates/additions, 69 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #86 learner SQLite (`mnemonic-competitive-review-round21-2026-12-16.json`, excluding all 455 previously audited Round 1–20 characters) retained **9/24** (`6/10` Jōyō, `3/14` non-Jōyō) while surfacing three high-impact systemic cleanups: (1) eliminating 100% of remaining katakana/kana references (`⺍` `"katakana ツ shape"` across all 17 hosts and `マ` `"katakana ma"` across all 5 hosts), (2) retiring all 3 remaining single-host geometric stroke-speak labels (`visual-u22189-two-dots-over-crossbars`, `visual-u21c2a-box-under-bent-roof`, `visual-u5917-crescent-and-bent-hook`) to **0 hosts** corpus-wide, and (3) extending the zero-distractor guard to cover `villager`/`villagers` plus 6 additional Kangxi radicals (`deer`, `bean`/`beans`, `hill`/`hills`, `valley`/`valleys`, `dragon`/`dragons`, `tongue`/`tongues`). [Round-21 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round21-2026-12-16.json)

All **8** label changes (`2` in-place katakana relabels + `6` new parent visual-name labels) and all **69** replacement stories passed 4 independent read-only review batches across **Passes 130–132**, maintaining **`98.02%` (`40,959 / 41,787`; `3,333 / 3,636` 100%-bound kanji)** bound stroke coverage, **`0` `check_scene` errors**, and **`5,109` valid claims** (`82/82` core unit tests):

- **Pass 130 (2 katakana relabels, 1 new KANJIDIC2 label `䒑` `"herbs"`, 25 stories)**: upgraded `visual-u2e8d-ka-radical` (`⺍` → `"three sparks"` across all 17 hosts: `営`, `覚`, `学`, `栄`, `挙`, `蛍`, `労`, `単`, `巣`, `厳`, `悩`, `脳`, `桜`, `獣`, `猟`, `誉`, `攪`) and `visual-u30de-katakana-ma` (`マ` → `"visor"` across all 5 hosts: `勇`, `予`, `湧`, `疑`, `矛` — plus `扱`/`予` cleanups), eliminating 100% of `"katakana"` and Unicode kana (`[\u3040-\u30FF]`) corpus-wide; added `visual-u4491-herbs` (`䒑` `"herbs"`, `meaning[3]`) to decompose `幸` (`土+䒑+十`, targeting `meaning[1]` `"happiness"`), decomposed `辟` (`尸+口+辛`) and `苑` (`艹+夕+卩`), retiring all 3 remaining single-host geometric stroke-speak labels to **0 hosts**.
- **Pass 131 (5 new parent labels `宣`/`嗇`/`兒`/`豦`/`燕`, 28 stories)**: added KANJIDIC2 labels `宣` `"proclaim"`, `嗇` `"miserly"`, `兒` `"young of animals"`, `豦` `"wild boar"` plus KanjiVG-backed `燕` `"barn swallow"`; resolved all remaining Round-21 findings and sibling parent collapses (`喧`, `萱`, `薔`, `睨`, `劇`, `嚥`, `臙`, paired split `兩` on `瞞`/`懣`, plus `乾`, `冴`, `卸`, `展`, `弥`, `恢`, `晃`, `服`, `桃`, `条`, `棲`, `沃`, `災`, `珈`, `祇`, `足`, `輩`, `邇`, `魅`) alongside all 10 corpus-wide unbound `villager`/`villagers` cleanups.
- **Pass 132 (16 stories)**: eliminated 100% of non-gloss-inherent unbound distractors for `deer`, `bean`/`beans`, `hill`/`hills`, `valley`/`valleys`, `dragon`/`dragons`, and `tongue`/`tongues` across all 3,636 stories (`令`, `扱`, `栴`, `欅`, `狢`, `現`, `理`, `疇`, `翔`, `聖`, `還`, `際`, `響`, `饒`, `鬪`, `魅`).

All 3 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`栄`, `沃`, `猟`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces: (1) **20** retired stroke-speak labels (adding `visual-u22189-two-dots-over-crossbars`, `visual-u21c2a-box-under-bent-roof`, `visual-u5917-crescent-and-bent-hook`), (2) zero `"katakana"` or Unicode Hiragana/Katakana characters (`[\u3040-\u30FF]`) across all 3,636 stories, and (3) a **119-word** zero-distractor guard.

## December 16 Round-22 competitive audit, final geometric-label overhaul, Kyōiku/Jōyō parent de-fragmentation & 132-word Tier-3 distractor guard wave (19 label updates/additions, 100 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #87 learner SQLite (`mnemonic-competitive-review-round22-2026-12-16.json`, excluding all 479 previously audited Round 1–21 characters) retained **16/24 (66.7%)**—including **8/10 (80.0%) on Jōyō** and **8/14 on non-Jōyō**—while surfacing 8 actionable fixes (`粗`, `倣`, `也`, `櫃`, `蝿`, `燎`, `涎`, `學`) that pointed to three clean corpus-wide upgrades: (1) upgrading the final 7 non-self geometric/clunky visual labels (`电`, `亅`, `尞`, `菐`, `桼`, `㐭`, `乡`) across 100% of their 28 active hosts, (2) adding 12 new Kyōiku/Jōyō and KanjiVG parent labels (`放`, `延`, `匱`, `𦥑`, `是`, `炎`, `委`, `皇`, `名`, `安`, `員`, `路`) to collapse fragmented multi-cue families and fix duplicate split `匚` (`櫃`) and mismatched `𦥑` (`學`/`攪`/`盥`), and (3) sweeping 7 additional Tier-3 Kangxi radical distractors (`salt`, `flute`/`flutes`, `frog`/`frogs`, `turtle`/`turtles`, `melon`/`melons`, `tile`/`tiles`, `cart`/`carts`) to zero across all 3,636 stories. [Round-22 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round22-2026-12-16.json)

All **19** label changes (`7` in-place upgrades + `12` new labels, bringing total valid claims to `5,121` and distinct story labels to `785`) and all **100** replacement stories passed 3 independent read-only reviews across **Passes 133–135**, lifting bound strokes to **`40,960 / 41,787` (`98.02%`; `+1` stroke on `也`)**, collapsing total story cues from `8,516` down to **`8,481` (`-35`)**, cutting `-stroke-cue` occurrences to **`386`**, and verifying **`0` `check_scene` errors** across all 3,636 stories:

- **Pass 133 (11 labels, 38 stories, +1 bound stroke)**: upgraded `电` → `"coiled tail"` (all 8 hosts: `亀`, `俺`, `奄`, `庵`, `掩`, `淹`, `縄`, `蝿`), `亅` → `"barb"` (all 8 hosts: `丁`, `乎`, `了`, `争`, `于`, `亦`, `我`, `牙`), `尞` → `"ritual pyre"` (all 7 hosts: `僚`, `寮`, `燎`, `療`, `瞭`, `繚`, `遼`), `菐` → `"reed bundle"` (`僕`, `撲`), `桼` → `"lacquer sap"` (`漆`), `㐭` → `"granary"` (`稟`), and `乡` → `"folded ribbon"` (`郷`); added `放` `"set free"` (`倣`), `延` `"prolong"` (`涎`, `筵`, `誕`), `匱` `"coffer"` (`櫃`, eliminating duplicate split `匚`), and KanjiVG-backed `𦥑` `"paired clasps"` (all 3 hosts: `學`, `攪`, `盥`); and resolved Round-22 `粗` plus `也` (`1/3` → `2/3` strokes via `乙` `"fishhook"`).
- **Pass 134 (8 Kyōiku/Jōyō KANJIDIC2 parent labels, 30 stories)**: added `是` `"just so"` (`匙`, `堤`, `提`, `醍`, `題`), `炎` `"flame"` (`啖`, `毯`, `淡`, `痰`, `談`), `委` `"committee"` (`倭`, `矮`, `萎`, `魏`), `皇` `"emperor"` (`凰`, `徨`, `煌`, `蝗`), `名` `"name"` (`茗`, `酩`, `銘`), `安` `"relax"` (`按`, `案`, `鞍`), `員` `"member"` (`損`, `隕`, `韻`), and `路` `"path"` (`蕗`, `露`, `鷺`).
- **Pass 135 (32 stories)**: eliminated 100% of non-gloss-inherent unbound distractors for `salt`, `flute`/`flutes`, `frog`/`frogs`, `turtle`/`turtles`, `melon`/`melons`, `tile`/`tiles`, and `cart`/`carts` across all 3,636 stories (`債`, `判`, `剖`, `割`, `升`, `厘`, `坂`, `宝`, `富`, `担`, `排`, `暢`, `未`, `氾`, `沼`, `泳`, `浜`, `溶`, `澤`, `濘`, `理`, `甲`, `筈`, `答`, `線`, `舷`, `衝`, `詩`, `諧`, `轢`, `閲`, `隘`).

All 10 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`亀`, `了`, `債`, `宝`, `提`, `損`, `氾`, `漆`, `衝`, `郷`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces a **132-word** zero-distractor guard across all 3,636 stories.

## December 16 Round-23 competitive audit, +50 non-split stroke-closure wave & 138-word Tier-3 distractor guard (16 label updates/additions, 70 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #88 learner SQLite (`mnemonic-competitive-review-round23-2026-12-16.json`, excluding all 503 previously audited Round 1–22 characters) retained **14/24** (`6/10` Jōyō, `8/14` non-Jōyō) while spotlighting four high-impact structural opportunities: (1) closing partial non-split stroke gaps (`縁` `9/15→15/15`, `娜` `8/10→10/10`, `尤` `3/4→4/4`, `曾` `10/12→12/12`, plus 13 additional corpus-wide non-split closures via `并`, `万`, `旅`, `焉`, `蚩`, `熏`, `厷`, `劵`), (2) replacing `㐮`'s invisible infinitive `"to help"` with concrete `"steward"` across all 5 Jōyō hosts (`壌`, `嬢`, `穣`, `譲`, `醸`), (3) collapsing fragmented Jōyō parents (`戻`, `追`, `歳`, `尹`), and (4) extending the zero-distractor guard to cover `black`, `yellow`, `drum`/`drums`, and `feather`/`feathers` across all 3,636 stories. [Round-23 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round23-2026-12-16.json)

All **16** label changes (`1` in-place upgrade + `15` new labels, bringing valid claims to `5,136` and distinct story labels to **`800`**) and all **70** replacement stories passed 3 independent read-only reviews across **Passes 136–138**, lifting overall bound stroke coverage by **`+50` verified non-split strokes** past the 41,000 milestone to **`41,010 / 41,787` (`98.14%`)**, adding **`17` brand-new 100%-bound kanji (`3,350 / 3,636`)**, cutting total cues to **`8,465`** and `-stroke-cue` occurrences to **`382`**, and verifying **`0` `check_scene` errors**:

- **Pass 136 (8 labels, 19 stories, +11 bound strokes, +4 new 100%-bound kanji)**: upgraded `㐮` → `"steward"` (all 5 hosts: `壌`, `嬢`, `穣`, `譲`, `醸`); added unique KanjiVG-backed `彖` `"prophecy"` (`縁` `9/15→15/15`), `尢` `"crooked leg"` (`尤` `3/4→4/4`), and KANJIDIC2 labels `戻` `"return"` (`涙`, `捩`), `追` `"chase"` (`槌`, `縋`, `鎚`), `歳` `"age"` (`穢` collapsing 6 fragments + duplicate `戌` → `禾+歳` and landing on `"dirty"`), `那` `"what?"` (`娜` `8/10→10/10`), and `尹` `"an official rank"` (`伊`, `君`); closed `曾` (`10/12→12/12` via `八`); and resolved Round-23 `吏` and `之` (Kanjipedia sense ③ possessive `"of"`).
- **Pass 137 (8 non-split stroke-closure labels, 13 stories, +39 bound strokes, +13 new 100%-bound kanji)**: added KanjiVG-backed `并` `"parallel"` (`併` `5/8→8/8`, `屏` `6/9→9/9`, `瓶` `8/11→11/11`, `迸` `4/10→10/10`, `餅` `9/15→15/15`) and KANJIDIC2 labels `万` `"10,000"` (`励` `4/7→7/7`, `栃` `6/9→9/9`), `旅` `"trip"` (`膂` `12/14→14/14`), `焉` `"how"` (`嫣` `12/14→14/14`), `蚩` `"fool"` (`嗤` `11/13→13/13`, also removing `"box open at the top"`), `熏` `"smoke"` (`燻` `16/18→18/18`), `厷` `"the fore-arm"` (`雄` `10/12→12/12`), and `劵` `"become fatigued"` (`勝` `10/12→12/12`).
- **Pass 138 (38 stories)**: eliminated 100% of non-gloss-inherent unbound `black`, `yellow`, `drum`/`drums`, and `feather`/`feathers` distractors across all 3,636 stories (`喪`, `姦`, `弔`, `抽`, `推`, `摂`, `擢`, `擽`, `敏`, `敢`, `檬`, `欒`, `混`, `漫`, `濯`, `琥`, `眸`, `睛`, `破`, `硫`, `硯`, `碁`, `童`, `紺`, `膿`, `芭`, `褌`, `贋`, `跳`, `躍`, `酉`, `鍮`, `雀`, `雷`, `震`, `駱`, `鴉`, `黍`).

All 6 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`併`, `喪`, `壌`, `碁`, `童`, `紺`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces a **138-word** zero-distractor guard across all 3,636 stories.

## December 16 Round-24 competitive audit, 甬/咢 concrete-label overhaul & Kyōiku/Jōyō parent de-fragmentation wave (14 label updates/additions, 49 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #89 learner SQLite (`mnemonic-competitive-review-round24-2026-12-16.json`, excluding all 527 previously audited Round 1–23 characters) retained **18/24 (75.0%)** (`7/10` Jōyō, `11/14` non-Jōyō; including 100% retention of recently upgraded `療`, `猟`, `按`, `苑`) while highlighting two remaining multi-host opaque labels (`甬` `"road with walls on both sides"` across 8 hosts and `咢` `"outspokenly"` across 5 hosts) plus 12 high-value Kyōiku/Jōyō parent-component collapses (`歩`, `便`, `市`, `章`, `折`, `居`, `則`, `若`, `屈`, `焦`, `尼`, `家`). [Round-24 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round24-2026-12-16.json)

All **14** label changes (`2` in-place upgrades + `12` new labels, bringing valid claims to **`5,148`** and distinct story labels to **`812`**) and all **49** replacement stories passed 2 independent read-only reviews across **Passes 139–140**, collapsing total story cues from `8,465` down to **`8,432` (`-33`)** while maintaining **`41,010 / 41,787` (`98.14%`; `3,350 / 3,636` 100%-bound kanji)** bound stroke coverage and **`0` `check_scene` errors**:

- **Pass 139 (4 labels, 20 stories)**: upgraded `甬` → `"walled lane"` across all 8 hosts (`桶`, `樋`, `涌`, `痛`, `蛹`, `誦`, `踊`, `通`) and `咢` → `"twin megaphones"` across all 5 hosts (`愕`, `諤`, `鍔`, `顎`, `鰐`); added Grade-2 Jōyō `歩` `"stride"` (`捗`, `渉`, `頻` explicitly landing on `"repeatedly"`) and Grade-4 Jōyō `便` `"convenience"` (`鞭`); and polished `具` (workbench shelf distinguishing `具` from `貝`), `蜀`, and `糞`.
- **Pass 140 (10 Grade 2–8 Kyōiku/Jōyō KANJIDIC2 `meaning[1]` parent labels, 29 stories)**: added `市` `"market"` (`姉`, `柿`, `肺`), `章` `"badge"` (`彰`, `瘴`, `障`), `折` `"fold"` (`哲`, `誓`, `逝`), `居` `"reside"` (`据`, `裾`, `鋸`), `則` `"rule"` (`側`, `厠`, `測`), `若` `"young"` (`匿`, `惹`, `諾`), `屈` `"yield"` (`堀`, `掘`, `窟`), `焦` `"char"` (`憔`, `礁`, `蕉`), `尼` `"nun"` (`怩`, `昵`, `泥`), and `家` `"house"` (`嫁`, `稼`).

All 4 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`哲`, `捗`, `礁`, `肺`) were updated alongside `MATCH_SHA256`.

## December 16 Round-25 competitive verification audit & final Jōyō parent-component de-fragmentation wave (5 labels, 17 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #89 learner SQLite (`mnemonic-competitive-review-round25-2026-12-16.json`, excluding all 551 previously audited Round 1–24 characters) achieved **22/24 retained (91.7%)**—including **10/10 (100%) on Jōyō** (4/4 Kyōiku, 6/6 Grade-8 Jōyō) and **24/24 (100%) 100%-bound stroke coverage**—flagging only `駈` (fragmented Grade-8 Jōyō `丘`) and `亨` (`go smoothly`). [Round-25 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round25-2026-12-16.json)

All **5** new Jōyō parent visual labels (`丘` `"hilltop"`, `代` `"replace"`, `孝` `"filial piety"`, `奴` `"guy"`, `析` `"chop"`, bringing valid claims to **`5,153`** and distinct story labels to **`817`**) and all **17** replacement stories passed independent review (**Pass 141**), resolving both Round-25 findings (`駈`, `亨`), eliminating 4 more `"horizontal stroke"` bindings across the entire `丘` family (`兵`, `岳`, `蚯`, `駈`), collapsing 4 more Jōyō parent families (`袋`/`貸`/`黛`, `哮`/`教`/`酵`, `努`/`弩`/`怒`, `晰`/`皙`/`蜥`), cutting total story cues to **`8,416`** and `-stroke-cue` occurrences to **`378`**, and maintaining **`41,010 / 41,787` (`98.14%`; `3,350 / 3,636` 100%-bound kanji)** with **`0` `check_scene` errors**. The single overlapping pinned entry in `data/learner/mnemonic-examples.json` (`兵`) was updated alongside `MATCH_SHA256`.

## December 16 Round-26 competitive audit, enclosure/mast/side concrete-label overhaul & 149-word Tier-3 distractor guard wave (10 label updates/additions, 99 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #90 learner SQLite (`mnemonic-competitive-review-round26-2026-12-16.json`, excluding all 575 previously audited Round 1–25 characters) retained **16/24 (66.7%)** (`7/10` Jōyō, `9/14` non-Jōyō) while surfacing 8 actionable improvements (`媛`, `竜`, `畿`, `瓜`, `躇`, `鈎`, `蓬`, `鄙`) and reinforcing three systemic corpus upgrades: (1) replacing geometric enclosure/directional stroke-speak and ungrammatical labels (`凵` `"box open at the top"`, `冂` `"frame open at the bottom"`, `匚` `"box open on the right"`, `𠦝` `"sun between crosses"`, `旁` `"at same time"`) with concrete everyday labels across 100% of their 46 host stories, (2) replacing `爰`'s abstract conjunction `"therefore"` with `"friendly grip"` across all 4 Jōyō hosts plus adding `著` `"renowned"`, `勾` `"be bent"`, `逢` `"rendezvous"`, and non-enclosing `囗` `"square box"` (on `鄙`), and (3) extending the zero-distractor guard from 138 to **149 words** (`+blue`, `+page`/`pages`, `+tooth`/`teeth`, `+leather`, `+hemp`, `+beard`/`beards`, `+sword`/`swords`). [Round-26 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round26-2026-12-16.json)

All **10** label changes (`6` in-place upgrades + `4` new labels, bringing valid claims to **`5,157`** and distinct story labels to **`821`**) and all **99** replacement stories passed 3 independent read-only reviews across **Passes 142–144**, cutting total story cues to **`8,411` (`-5`)** and `-stroke-cue` occurrences to **`376` (`-2`)** while maintaining **`41,010 / 41,787` (`98.14%`; `3,350 / 3,636` 100%-bound kanji)** bound stroke coverage and **`0` `check_scene` errors**:

- **Pass 142 (5 upgraded labels, 46 stories)**: upgraded `凵` → `"basin"` (all 9 hosts: `凶`, `凸`, `凹`, `出`, `函`, `屯`, `歯`, `画`, `芻`), `冂` → `"archway"` (all 17 hosts: `両`, `丹`, `内`, `円`, `冊`, `南`, `同`, `向`, `周`, `奥`, `奧`, `属`, `岡` removing prose stroke-speak, `懊`, `爾`, `繭`, `而`), `匚` → `"open crate"` (all 9 hosts: `偃`, `匠`, `匡`, `匣`, `堰`, `柩`, `甚`, `箍`, `頤`), `𠦝` → `"dawn mast"` (all 6 hosts: `乾`, `幹`, `戟`, `斡`, `朝`, `韓`), and `旁` → `"side by side"` (all 5 hosts: `傍`, `榜`, `滂`, `膀`, `謗`), eliminating 45 directional/stroke-speak label instances corpus-wide.
- **Pass 143 (5 labels, 12 stories)**: upgraded `爰` → `"friendly grip"` across all 4 Jōyō hosts (`媛`, `援`, `暖`, `緩`); added Grade-6 Jōyō `著` `"renowned"` (`躇`), Grade-8 Jōyō `勾` `"be bent"` (`鈎`, eliminating circular `"wrapping hook"`), Jinmeiyō `逢` `"rendezvous"` (`縫`, `蓬`, replacing obscure `夆` `"resist"`), and KanjiVG-backed `囗` `"square box"` (`鄙`, collapsing `亠+回` into `㐭` `"granary"` and eliminating the spatially false `"outer enclosure"` cue); and enriched `竜` (vivid coiled body and hooked tail below `立`), `畿` (tangible braided boundary cords with singular sentinel agreement), and `瓜` (hanging-melon trellis vine pictograph).
- **Pass 144 (41 stories)**: eliminated 100% of non-gloss-inherent unbound `blue`, `page`/`pages`, `tooth`/`teeth`, `leather`, `hemp`, `beard`/`beards`, and `sword`/`swords` distractors across all 3,636 stories (`修`, `写`, `几`, `夭`, `寿`, `弦`, `書`, `梳`, `櫛`, `欠`, `決`, `沖`, `津`, `淵`, `潮`, `灯`, `版`, `琉`, `璃`, `穹`, `空`, `章`, `筆`, `節`, `紀`, `絲`, `網`, `舌`, `虱`, `袂`, `袖`, `褸`, `蹴`, `鉢`, `銜`, `長`, `雄`, `鞘`, `順`, `鹼`, `麟`).

All 7 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`写`, `凸`, `凹`, `寿`, `画`, `韓`, `順`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces a **149-word** zero-distractor guard across all 3,636 stories.

## December 16 Round-27 competitive audit, 囗/甫 concrete-label overhaul, Kyōiku/Jōyō parent collapses & 170-word Tier-3 distractor guard wave (9 label updates/additions, 94 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #91 learner SQLite (`mnemonic-competitive-review-round27-2026-12-16.json`, excluding all 639 previously audited Round 1–26 characters) retained **17/24 (70.8%)** (`7/10` Jōyō, `10/14` non-Jōyō) with **24/24 (100%)** full stroke coverage while surfacing 7 concrete fixes (`鬼`, `麺`, `瞬`, `侭`, `馨`, `號`, `恕`) and reinforcing three systemic corpus improvements: (1) replacing remaining multi-host structural meta-speak (`囗` `"outer enclosure"` across 19 hosts) and 4-word abstract temporal cueing (`甫` `"for the first time"` across 15 hosts) with concrete everyday objects (`"courtyard"` and `"garden plot"`), (2) collapsing fragmented Kyōiku/Jōyō/Jinmeiyō parent components across Round-27 families (`麦` via `麥` crosswalk on `麺`, `香`, `如`, `尽`, `虎`, `舜`, plus non-circular `号` `"call"` and pictorial `甶` `"tufted mask"`), and (3) extending the permanent corpus-wide zero-distractor guard from 149 to **170 words** (`+horn`/`horns`, `+nose`/`noses`, `+neck`/`necks`, `+hair`/`hairs`, `+jar`/`jars`, `+body`/`bodies`, `+forest`/`forests`, `+field`/`fields`, `+millet`, `+mouse`/`mice`, `+snake`/`snakes`). [Round-27 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round27-2026-12-16.json)

All **9** label changes (`2` in-place upgrades + `7` new labels, bringing valid claims to **`5,164`** and distinct story labels to **`827`**) and all **94** replacement stories passed 3 independent read-only reviews across **Passes 145–147**, cutting total story cues below 8,400 to **`8,399` (`-12`)** and `-stroke-cue` occurrences to **`374` (`-2`)** while maintaining **`41,010 / 41,787` (`98.14%`; `3,350 / 3,636` 100%-bound kanji)** bound stroke coverage and **`0` `check_scene` errors**:

- **Pass 145 (2 upgraded labels, 33 stories)**: upgraded `囗` → `"courtyard"` (all 19 enclosing hosts: `囚`, `四`, `回`, `因`, `団`, `囮`, `困`, `囲`, `図`, `固`, `国`, `圃`, `國`, `圏`, `園`, `團`, `掴`, `菌`, `鹵`) and `甫` → `"garden plot"` (all 15 hosts: `傅`, `匍`, `博`, `哺`, `圃`, `捕`, `敷`, `浦`, `簿`, `縛`, `舗`, `葡`, `蒲`, `補`, `輔`), eliminating `"outer enclosure"` and `"for the first time"` corpus-wide.
- **Pass 146 (7 new labels, 10 stories)**: bound Grade-2 Kyōiku `麦` → `"wheat"` via KanjiVG `original="麥"` crosswalk on `麺` (2 chunks, 16/16 strokes); added Grade-4 Kyōiku `香` `"incense"` (`馨`), Grade-8 Jōyō `如` `"likeness"` (`恕`, `茹`), Grade-8 Jōyō `尽` `"use up"` (`侭`), Grade-8 Jōyō `虎` `"prowling tiger"` (all 3 hosts: `琥`, `號`, `鯱`), non-circular `号` `"call"` (`號`, eliminating circular `"number"` → `"number"`), `舜` `"morning glory"` (`瞬`, collapsing 5 fragmented cues into 2 chunks and removing `"shallow cover"`), and pictorial `甶` `"tufted mask"` (`鬼`, eliminating `"leftward sweep"` and unbound `horn`/`red`/`-faced`).
- **Pass 147 (51 stories)**: eliminated 100% of non-gloss-inherent unbound `horn`/`horns`, `nose`/`noses`, `neck`/`necks`, `hair`/`hairs`, `jar`/`jars`, `body`/`bodies`, `forest`/`forests`, `field`/`fields`, `millet`, `mouse`/`mice`, and `snake`/`snakes` distractors across all 3,636 stories (`偶`, `傾`, `募`, `匂`, `即`, `厩`, `器`, `塚`, `墾`, `夏`, `姜`, `尉`, `小`, `屓`, `庄`, `扮`, `拓`, `歯`, `沐`, `涜`, `牛`, `獏`, `獪`, `琵`, `甘`, `瘡`, `秒`, `称`, `穣`, `穴`, `競`, `箔`, `細`, `罵`, `羊`, `膿`, `自`, `芒`, `蛉`, `蛟`, `袱`, `賠`, `購`, `足`, `醜`, `鍼`, `頃`, `風`, `餌`, `鰻`, `鵠`).

All 6 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`囚`, `圏`, `墾`, `秒`, `賠`, `麺`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces a **170-word** zero-distractor guard across all 3,636 stories.

## December 16 Round-28 competitive audit, 丶→drop & 辟/活/郎/舎/舍 parent-collapse wave + 172-word zero-distractor guard (6 label updates/additions, 85 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #92 learner SQLite (`mnemonic-competitive-review-round28-2026-12-16.json`, excluding all 663 previously audited Round 1–27 characters) retained **13/24** (`5/10` Jōyō, `8/14` non-Jōyō; `23/24` 100%-bound) while spotlighting three high-leverage corpus upgrades: (1) replacing `"dot stroke"` calligraphy meta-speak on `丶` (`visual-u4e36-stroke-cue`) with concrete everyday `"drop"` across all 30 active hosts, (2) collapsing recurring 4–5-chunk parent families (`辟` `"punish"` across all 11 hosts for `-33` cues alone, plus Grade-2 `活` `"lively"`, Grade-8 `郎` `"son"`, Grade-5 `舎` `"cottage"`, and traditional `舍` `"lodge"`), and (3) locking `red` (`赤`) and non-thread-bound `silk` (`糸`) into the permanent corpus-wide zero-distractor guard (**172 words**). [Round-28 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round28-2026-12-16.json)

All **6** label changes (`1` in-place upgrade + `5` new labels, bringing valid claims to **`5,169`** and distinct story labels to **`832`**) and all **85** replacement stories passed 3 independent read-only reviews across **Passes 148–150**, slashing total story cues by **`-38`** from `8,399` down to **`8,361`** while maintaining **`41,010 / 41,787` (`98.14%`; `3,350 / 3,636` 100%-bound kanji)** bound stroke coverage and **`0` `check_scene` errors**:

- **Pass 148 (1 upgraded label, 30 stories)**: upgraded `丶` → `"drop"` across 100% of active hosts (`丸`, `丹`, `主`, `丼`, `乏`, `以`, `兎`, `凡` centered under table with positive framing, `刃`, `半`, `卵`, `叉`, `叢`, `太`, `尤`, `州`, `戌`, `斗`, `斥`, `梁`, `氷`, `永`, `求`, `為`, `犬`, `繊`, `芝`, `蔵`, `術`, `述`), eliminating `"dot stroke"` corpus-wide and removing unbound `red` in `刃`/`戌`.
- **Pass 149 (5 new parent labels, 22 stories)**: added `辟` `"punish"` collapsing all 11 hosts from 5 fragmented cues to 2 (`僻`, `劈`, `壁`, `璧` aligned to Kanjipedia `"a flat ring of jade"`, `癖`, `臂` preserving `月`→`肉` crosswalk, `襞`, `譬`, `避`, `闢`, `霹`), Grade-2 Kyōiku `活` `"lively"` (`闊`), Grade-8 Jōyō `郎` `"son"` (`廊`, `螂`), Grade-5 Kyōiku `舎` `"cottage"` (`捨`), and KanjiVG-backed `舍` `"lodge"` (`舘`); and refined Round-28 `末`, `画`, `駒`, `嶋`, `芭`, and `鷹`.
- **Pass 150 (33 stories)**: eliminated 100% of remaining non-gloss-inherent unbound `red` (19 stories: `傷`, `危`, `崖`, `愧`, `檎`, `沁`, `爛`, `瑚`, `瘍`, `眺`, `紙`, `結`, `縞`, `苺`, `莫`, `裡`, `詞`, `鑼`, `鮭`) and non-thread-bound `silk` (14 stories: `亜`, `佩`, `勅`, `妓`, `婿`, `媛`, `彩`, `斐`, `桑`, `璽`, `皇`, `肆`, `褥`, `郎`) across all 3,636 stories.

All 5 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`乏`, `半`, `崖`, `斥`, `画`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces a **172-word** zero-distractor guard across all 3,636 stories.

## December 16 Round-29 competitive audit, 丨→pole & 冖→canopy concrete-label overhaul + 曳 stroke closure (4 label updates/additions, 82 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #92 learner SQLite (`mnemonic-competitive-review-round29-2026-12-16.json`, excluding all 687 previously audited Round 1–28 characters) retained **16/24 (66.7%)**—including **8/10 (80.0%) on Jōyō** and `8/14` on non-Jōyō—while surfacing 8 actionable fixes (`合`, `握`, `曳`, `銜`, `褻`, `瑞`, `倭`, `檎`) and confirming two major corpus-wide concrete-label upgrades: (1) replacing calligraphy stroke-speak `"vertical stroke"` on `丨` (`visual-u4e28-stroke-cue`) with concrete `"pole"` across all 26 hosts while closing `曳` from `5/6` to **`6/6` (100%-bound)**, and (2) replacing clinical `"shallow cover"` on `冖` (`visual-u5196-stroke-cue`) with everyday `"canopy"` across 100% of its 49 active hosts. [Round-29 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round29-2026-12-16.json)

All **4** label changes (`2` high-impact in-place upgrades + `2` new parent labels, bringing valid claims to **`5,171`** and distinct story labels to **`834`**) and all **82** replacement stories passed 3 independent read-only review batches across **Passes 151–152**, lifting overall bound stroke coverage to **`41,011 / 41,787` (`98.14%`; `3,351 / 3,636` 100%-bound kanji, `+1` stroke and `+1` 100%-bound kanji on `曳`)**, lowering total story cues to **`8,360`**, eliminating **75** stroke-speak label occurrences (`"vertical stroke"` + `"shallow cover"`), and verifying **`0` `check_scene` errors**:

- **Pass 151 (3 labels, 33 stories, +1 bound stroke, +1 new 100%-bound kanji)**: upgraded `丨` → `"pole"` across all 25 existing hosts (`不`, `中`, `也`, `介`, `修`, `候`, `兼`, `単`, `収`, `叫`, `央`, `奉`, `師`, `弔`, `引`, `弟`, `旧`, `申`, `畢`, `第`, `糾`, `華`, `蚓`, `表`, `衷`) plus newly bound `曳` (`kvg:066f3-g2`, `5/6 → 6/6`); added Grade-3 Kyōiku `屋` `"shop"` (`握`, collapsing `尸+至`) and Jinmeiyō `禽` `"fowl"` (`檎`, collapsing `人+离` and removing unbound `ruby`); and refined Round-29 `合`, `銜`, `褻`, `瑞` (preserving Kanjipedia `"auspicious sign"` without weather distractors), and `倭`.
- **Pass 152 (1 upgraded label, 49 stories)**: upgraded `冖` → `"canopy"` across 100% of active hosts (`亭`, `亮`, `侵`, `冗`, `写`, `冠`, `冤`, `冥`, `冨`, `労`, `受`, `営`, `嚢`, `囊`, `塚`, `壱`, `売`, `夢`, `学`, `學`, `寝`, `帝`, `帯`, `彙`, `愛`, `憂`, `撹`, `擡`, `攪`, `栄`, `榮`, `殻`, `毫`, `浸`, `牽`, `畳`, `確`, `穀`, `索`, `舜`, `蒙`, `蛍`, `螢`, `覚`, `豪`, `軍`, `鬱`, `鶯` preserving Kanjipedia `"Japanese bush warbler"`, `鶴`).

All 7 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`写`, `収`, `帝`, `帯`, `栄`, `穀`, `華`) were updated alongside `MATCH_SHA256`.

## December 16 Round-30 competitive audit, 勹→sling concrete-label overhaul & 思/英/嬰/身/寸 parent-collapse wave (6 label updates/additions, 48 stories)

A disjoint 24-character stratified random sample drawn from the post-Pass-152 learner SQLite (`mnemonic-competitive-review-round30-2026-12-16.json`, excluding all 711 previously audited Round 1–29 characters) retained **17/24 (70.8%)**—including **8/10 (80.0%) on Jōyō** and **`24/24` (100%) full stroke coverage**—while surfacing 7 concrete fixes (`寸`, `慮`, `軀`, `胤`, `鸚`, `朦`, `瑛`) and pairing cleanly with a full corpus overhaul of `勹`/`𠂊` (`"wrapping hook"` → `"sling"` across all 39 active hosts). [Round-30 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round30-2026-12-16.json)

All **6** label changes (`1` in-place upgrade + `5` new labels, bringing valid claims to **`5,176`** and distinct story labels to **`839`**) and all **48** replacement stories passed 2 independent read-only reviews across **Passes 153–154**, lowering total story cues to **`8,353` (`-7`)**, eliminating **41** more geometric stroke-speak occurrences (`"wrapping hook"`), maintaining **`41,011 / 41,787` (`98.14%`; `3,351 / 3,636` 100%-bound kanji)** bound stroke coverage, and verifying **`0` `check_scene` errors**:

- **Pass 153 (5 new labels, 9 stories)**: added Grade-2 Kyōiku `思` `"thought"` (`偲` targeting `"remember"`, `慮` targeting `"consider"`), Grade-4 Kyōiku `英` `"hero"` (`瑛` preserving `王`→`玉` crosswalk), Jinmeiyō `嬰` `"baby"` (`櫻`, `鸚` dropping 4→2 chunks), non-circular `身` `"somebody"` (`軀`, breaking `"body"` → `"body"` circularity), and pictographic `寸` `"notched ruler"` (`寸`, remapped cleanly to KANJIDIC2 `meaning[1]` `"measurement"`); and refined `胤` (cradling kamae layout) and `朦` (stripped unbound terrain/season/weather distractors).
- **Pass 154 (1 upgraded label, 39 stories)**: upgraded `勹`/`𠂊` → `"sling"` across 100% of active hosts (`久`, `亀`, `争`, `免`, `別`, `勾`, `勿`, `匂`, `包`, `匍`, `匐`, `危`, `句`, `均`, `急`, `成`, `掬`, `旬`, `淘`, `潟`, `焔`, `綯`, `色`, `芻`, `菊`, `萄`, `葡`, `蜀`, `衡`, `角`, `讒`, `象`, `負`, `閻`, `陥` aligned to pinned `"cave in"`, `陶`, `鞠`, `魚`, `麹`), eliminating `"wrapping hook"` corpus-wide.

All 6 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`久`, `亀`, `慮`, `旬`, `陥`, `陶`) were updated alongside `MATCH_SHA256`.

## December 16 Round-31 competitive audit, final 一→bar & 丿→ramp concrete-label overhaul & permanent 11-phrase stroke-speak ban (3 label updates/additions, 124 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #93 learner SQLite (`mnemonic-competitive-review-round31-2026-12-16.json`, excluding all 735 previously audited Round 1–30 characters) achieved **20/24 retained (83.3%)**—including **9/10 (90.0%) on Jōyō** and `11/14` (`78.6%`) on non-Jōyō—while surfacing 4 concrete fixes (`裁`, `叡`, `疋`, `棘`) and pairing cleanly with the final overhaul of the last two multi-host calligraphy stroke-speak labels across the entire 3,636-kanji corpus (`一` `"horizontal stroke"` → `"bar"` across all 65 hosts; `丿` `"leftward sweep"` → `"ramp"` across all 57 hosts, with 2 overlapping hosts `無` and `舞`). [Round-31 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round31-2026-12-16.json)

All **3** label changes (`2` final in-place concrete upgrades + `1` new non-circular parent label, bringing valid claims to **`5,177`** and maintaining **`839`** distinct story labels and **`8,353`** cues) and all **124** replacement stories passed 5 independent read-only review batches across **Passes 155–157**, eliminating **100% of remaining multi-host calligraphy/geometry stroke-speak** corpus-wide while maintaining **`41,011 / 41,787` (`98.14%`; `3,351 / 3,636` 100%-bound kanji)** bound stroke coverage and **`0` `check_scene` errors**:

- **Pass 155 (1 upgraded label, 65 stories)**: upgraded `一` → `"bar"` across 100% of active hosts (`一`, `丁`, `七`, `万`, `丈`, `三`, `上`, `下`, `不`, `与`, `丑`, `且`, `丘`, `丙`, `丞`, `両`, `並`, `互`, `五`, `今`, `令`, `低`, `倹`, `光`, `再`, `凸`, `函`, `剣`, `単`, `号`, `司`, `合`, `同`, `吏`, `命`, `夏`, `天`, `平`, `底`, `弐`, `微`, `戌`, `或`, `抵`, `拝`, `斂`, `旦`, `更`, `検`, `正`, `武`, `無`, `画`, `畏`, `百`, `砥`, `胚`, `舞`, `邸`, `閂`, `険`, `韮` preserving Kanjipedia `"garlic chives"`, `験`, `鹼`, `麗`), eliminating `"horizontal stroke"` corpus-wide.
- **Pass 156 (1 upgraded label, 55 non-overlapping stories)**: upgraded `丿` → `"ramp"` across 100% of active hosts (`乃`, `乎` preserving Kanjipedia question particle, `乏`, `九`, `亦`, `介`, `任`, `千`, `升`, `午`, `卑`, `卯`, `印`, `及`, `向`, `呂` preserving Kanjipedia Yin/Yang music scale, `壬`, `夭`, `失`, `奥`, `妊`, `宅`, `寿`, `少`, `尹`, `属`, `屯`, `差`, `帥`, `年`, `廷`, `弟`, `必`, `我`, `托`, `曳`, `朱`, `淫`, `淵`, `爪`, `牙`, `瓜`, `眉`, `着`, `矛` preserving Kanjipedia `"halberd"`, `祓`, `第`, `系`, `繊`, `羞`, `芻`, `茂`, `蔵`, `託`, `跋`, plus overlap hosts `無` and `舞` in Pass 155), eliminating `"leftward sweep"` corpus-wide.
- **Pass 157 (1 new label, 4 Round-31 stories)**: added non-circular `睿` `"imperial"` (`叡`, breaking `"intelligence"` → `"intelligence"` circularity while preserving 16/16 strokes); remapped `棘` to KANJIDIC2 `meaning[5]` `"briers"` (breaking double `"thorn"` → `"thorn"` circularity); replaced `裁`'s duplicated `戴` template with a concrete tailoring/judicial scene; and stripped all false-radical distractors from `疋` while keeping frozen `allowed_root_self_bindings` intact.

All 16 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`上`, `下`, `乏`, `倹`, `光`, `凸`, `剣`, `千`, `午`, `寿`, `差`, `廷`, `更`, `画`, `邸`, `険`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently bans all **11** retired calligraphy/geometry stroke-speak phrases (`horizontal stroke`, `vertical stroke`, `dot stroke`, `leftward sweep`, `shallow cover`, `wrapping hook`, `outer enclosure`, `box open at the top`, `frame open at the bottom`, `box open on the right`, `sun between crosses`) across all 3,636 stories alongside the **172-word** zero-distractor guard.

## December 16 Round-32 competitive audit, 僉/㑒 & Grade 4–8 parent collapses, 彑→snout stroke closures & 196-word Tier-3 distractor guard (11 new labels, 69 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #94 learner SQLite (`mnemonic-competitive-review-round32-2026-12-16.json`, excluding all 719 previously audited Round 1–31 characters) retained **18/24 (75.0%)**—including **8/10 (80.0%) on Jōyō** and **4/4 (100%) on Kyōiku** (all 5/5)—while surfacing 6 concrete fixes (`互`, `汚`, `弩`, `碌`, `繫`, `截`) and identifying three high-impact corpus upgrades: (1) adding concrete visual label `彑` → `"snout"` (Kangxi radical #58) to close all 4 unbound `彑` hosts (`互`, `剝`, `彙`, `碌`) to **100%-bound**, (2) collapsing all remaining 7-chunk stories and 19 fragmented 4–7-chunk stories (`僉`/`㑒` across all 9 hosts via KanjiVG `original="僉"` crosswalk, `挟` via existing `夾`, plus Grade 4–8 Kyōiku/Jōyō/Kyūjitai parents `歴`, `難`, `爵`, `覚`, `覺`, `從`, `滿`, `雜`, `厭`), and (3) extending the permanent zero-distractor guard from 172 to **196 words** (`+book/books`, `+egg/eggs`, `+fruit/fruits`, `+star/stars`, `+rib/ribs`, `+sand`, `+shield/shields`, `+smoke`, `+claw/claws`, `+halberd/halberds`, `+meat`, `+crow/crows`, `+thunder`, `+spirit/spirits`). [Round-32 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round32-2026-12-16.json)

All **11** new visual labels (bringing valid claims to **`5,188`** and distinct story labels to **`850`**) and all **69** replacement stories passed 3 independent read-only reviews across **Passes 158–160**, lifting overall bound stroke coverage to **`41,026 / 41,787` (`98.18%`, `+15` bound strokes)**, expanding 100%-bound kanji to **`3,358 / 3,636` (`+7` new 100%-bound kanji)**, slashing total story cues below 8,300 to **`8,295` (`-58` net cues, zero remaining 7-chunk stories)**, and verifying **`0` `check_scene` errors**:

- **Pass 158 (10 new parent labels, 19 stories, `-61` cues, `+2` bound strokes on `鹸`/`瞼`)**: added `僉` `"assembly"` across all 9 hosts (`倹`, `剣`, `検`, `険`, `験`, `鹸` via `original="僉"` crosswalk + `斂`, `瞼`, `鹼`, collapsing 4–7 cues to 2); bound already-approved `夾` `"insert between"` via `original="夾"` on Grade-8 Jōyō `挟` (5→2); and added Grade-5 `歴` `"curriculum"` (`靂`), Grade-6 `難` `"difficult"` (`灘`), Grade-8 `爵` `"baron"` (`嚼`), Grade-4 `覚` `"memorize"` (`撹`), `覺` `"awaken"` (`攪`), `從` `"follow"` (`聳`), `滿` `"brimming"` (`懣`), `雜` `"mixed"` (`囃`), and `厭` `"dislike"` (`魘`).
- **Pass 159 (42 stories)**: eliminated 100% of non-gloss-inherent unbound `book/books`, `egg/eggs`, `fruit/fruits`, `star/stars`, `rib/ribs`, `sand`, `shield/shields`, `smoke`, `claw/claws`, `halberd/halberds`, `meat`, `crow/crows`, `thunder`, and `spirit/spirits` distractors across all 3,636 stories (`傘`, `冑`, `剖`, `唇`, `岸`, `帽`, `幽`, `扇`, `擽`, `昴`, `柑`, `柘`, `檬`, `汐`, `汰`, `消`, `渚`, `燐`, `眉`, `祟`, `笥`, `籍`, `米`, `綾`, `胴`, `脊`, `脾`, `複`, `許`, `諳`, `貝`, `踵`, `醬`, `鉢`, `鋒`, `鑽`, `防`, `雌`, `震`, `頃`, `願`, `鵬`).
- **Pass 160 (1 new label, 8 Round-32 & `彑`-family stories, `+12` bound strokes, `+4` new 100%-bound kanji)**: added `彑` `"snout"` closing `互` (`1/4→4/4`), `剝` (`7/10→10/10`), `彙` (`10/13→13/13`), and `碌` (`10/13→13/13`); collapsed `繫` (`几+又 → 殳` `"spear"`, 4→3 matching `繋`); and tightened `汚`, `弩` (mechanical bow + steel-tipped bolt with zero `arrow` distractor), and `截`.

All 5 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`倹`, `剣`, `汚`, `複`, `険`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces a **196-word** zero-distractor guard alongside the 11-phrase stroke-speak ban across all 3,636 stories.

## December 16 Round-33 competitive audit, 也→spout & ⺦→bed frame Jōyō stroke-closure wave, 巳/于 label polish & 232-word zero-distractor guard (6 label updates/additions, 45 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #95 learner SQLite (`mnemonic-competitive-review-round33-2026-12-16.json`, excluding all 782 previously audited Round 1–32 characters) retained **17/24 (70.8%)**—including **8/10 (80.0%) on Jōyō** and `21/24` 100%-bound—while surfacing 7 concrete fixes (`央`, `眉`, `兎`, `恫`, `祀`, `迂`, `宋`) and pairing with two major corpus-wide upgrades: (1) closing 13 under-bound kanji—including **9 core Grade 2–8 Jōyō kanji** (`他`, `地`, `池`, `施`, `壮`, `寝`, `将`, `状`, `霊`)—to **100%-bound** via 4 original concrete visual labels (`也` `"spout"`, `⺦` `"bed frame"`, `尔` `"tassel"`, `丱` `"twin buns"`), and (2) extending the permanent zero-distractor guard from 196 to **232 words** (`+36` concrete radical/visual-label nouns). [Round-33 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round33-2026-12-16.json)

All **6** label changes (`4` new concrete visual labels + `2` in-place upgrades, bringing valid claims to **`5,192`** and distinct story labels to **`854`**) and all **45** replacement stories passed 3 independent read-only reviews across **Passes 161–163**, surging overall bound stroke coverage to **`41,065 / 41,787` (`98.27%`, `+39` bound strokes)**, expanding 100%-bound kanji to **`3,371 / 3,636` (`+13` brand-new 100%-bound kanji)** with `8,306` total cues, and verifying **`0` `check_scene` errors**:

- **Pass 161 (4 new labels, 13 stories, `+38` bound strokes, `+13` new 100%-bound kanji)**: added paleographically grounded `也` `"spout"` closing all 6 hosts (`他` `3/5→5/5`, `地` `4/6→6/6`, `池` `4/6→6/6`, `弛` `3/6→6/6`, `施` `6/9→9/9`, `馳` `10/13→13/13`), `⺦` `"bed frame"` closing all 4 unbound Jōyō hosts (`壮` `3/6→6/6`, `寝` `10/13→13/13`, `将` `7/10→10/10`, `状` `4/7→7/7`), `尔` `"tassel"` (`你` `2/7→7/7`), `丱` `"twin buns"` (`聯` `12/17→17/17`), and bound `一` `"bar"` on Grade-8 Jōyō `霊` (`14/15→15/15`).
- **Pass 162 (22 stories)**: eliminated 100% of non-gloss-inherent unbound `ax/axes`, `broom/brooms`, `demon/demons`, `ghost/ghosts`, `spoon/spoons`, `wheat`, `nun/nuns`, `pheasant/pheasants`, `samurai`, `army/armies`, `badger/badgers`, `comet/comets`, `mortar/mortars`, `soldier/soldiers`, `armor`, `ladle/ladles`, `incense`, `emperor/emperors`, `warrior/warriors`, and `rabbit/rabbits` distractors across all 3,636 stories (`冑`, `削`, `叛`, `嚙`, `威`, `察`, `布`, `幽`, `廟`, `戮`, `抑`, `捕`, `擂`, `檀`, `碓`, `薄`, `詔`, `誂`, `辱`, `醐`, `鎬`, `鬨`).
- **Pass 163 (2 upgraded labels, 10 stories, `+1` bound stroke on `兎`)**: upgraded `巳` `"sign of the snake or serpent"` → `"sign of the snake"` (`祀`) and `于` `"going"` → `"signpost"` across all 4 hosts (`宇`, `紆`, `芋`, `迂`); bound `丿` `"ramp"` on `兎` (`3/7→4/7`); and refined `央` (removing `"central"` leakage), `眉` (3-stroke brow ledge + left-flank ramp distinct from `自`), `恫` (cause before effect), and `宋` (`tree` directly under `roof` with Sung woodblock printing).

All 3 overlapping pinned entries in `data/learner/mnemonic-examples.json` (`壮`, `威`, `池`) were updated alongside `MATCH_SHA256`, and `tests/test_mnemonic_corpus.py` now permanently enforces a **232-word** zero-distractor guard alongside the 11-phrase stroke-speak ban across all 3,636 stories.

## December 16 Round-34 competitive audit, permanent zero-" or " active-label invariant, 屮→sprout & 母→locket upgrades, and split-part singular weapon fixes (8 label updates/additions, 27 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #96 learner SQLite (`mnemonic-competitive-review-round34-2026-12-16.json`, excluding all 839 previously audited Round 1–33 characters) retained **17/24 (70.8%)** (`7/10` Jōyō, `10/14` non-Jōyō) while surfacing 7 concrete fixes (`母`, `業`, `兼`, `芻`, `菫`, `或`, `昂`) and pairing cleanly with the corpus-wide elimination of all remaining raw dictionary `" or "` disjunctions across active English story labels. [Round-34 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round34-2026-12-16.json)

All **8** label changes (`7` in-place upgrades + `1` new Kangxi #45 label, bringing valid claims to **`5,193`** and distinct story labels to **`855`**) and all **27** replacement stories passed 2 independent read-only reviews across **Passes 164–165**, lowering total cues to **`8,304` (`-2`)**, maintaining **`41,065 / 41,787` (`98.27%`; `3,371 / 3,636` 100%-bound kanji)** bound stroke coverage, and verifying **`0` `check_scene` errors**:

- **Pass 164 (6 upgraded labels, 18 stories)**: trimmed the last 3 raw dictionary `" or "` disjunctions in active story labels (`卯` `"sign of the hare or rabbit"` → `"sign of the hare"` across `劉`/`昴`/`柳`/`留`/`聊`/`貿`, `丑` `"sign of the ox or cow"` → `"sign of the ox"` across `忸`/`紐`/`羞`, `韱` `"wild onions or leeks"` → `"wild leeks"` across `懺`/`殲`/`籤`) and upgraded 3 clunky multi-word labels (`尹` `"an official rank"` → `"magistrate"` on `伊`/`君`, `以` `"by means of"` → `"because"` on `似`, `兒` `"young of animals"` → `"cub"` on `猊`/`睨`/`鬩`).
- **Pass 165 (2 label changes, 9 stories, `-2` cues)**: added Kangxi #45 `屮` `"sprout"` collapsing `芻` from 6 fragmented cues to 4 (`勹`+`屮` ×2, 10/10 strokes); upgraded Grade-2 Kyōiku `母` from geometric stroke-speak `"a tilted frame with two marks inside"` → concrete `"locket"`; fixed split-part weapon double-voicing (`戈`/`弋` `part='1'/'2'`) to singular `spear`/`javelin` on `或`, `武`, and `弐`; and refined `業`, `兼` (spatial `eight` above `pig’s head`), `菫`, and `昂`.

`tests/test_mnemonic_corpus.py` now permanently enforces **zero `" or "` disjunctions** in active English story labels alongside the **12-phrase** stroke-speak ban and **232-word** zero-distractor guard across all 3,636 stories.

## December 16 Round-35 competitive audit (79.2% retained), final 24 standalone concrete-pictograph upgrades & 退→retreat parent collapse (25 label updates/additions, 30 stories)

A disjoint 24-character stratified random sample drawn from the post-PR #97 learner SQLite (`mnemonic-competitive-review-round35-2026-12-16.json`, excluding all 896 previously audited Round 1–34 characters) achieved **19/24 retained (79.2%)**—including **8/10 (80.0%) on Jōyō** and **11/14 (78.6%) on non-Jōyō**—while surfacing 5 concrete fixes (`資`, `魔`, `燻`, `憚`, `腿`) and pairing with the complete retirement of all remaining **24** clinical single-host geometric stroke-speak labels on core Grade 1–8 standalone primitives. [Round-35 sample, seed, and audit](../data/coverage/mnemonic-competitive-review-round35-2026-12-16.json)

All **25** label changes (`24` standalone geometric stroke-speak upgrades + `1` new Grade-6 Kyōiku parent label, bringing valid claims to **`5,194`** and maintaining **`855`** distinct story labels and **`8,304`** cues) and all **30** replacement stories passed 2 independent read-only reviews across **Passes 166–167**, eliminating **100% of remaining geometric stroke-speak labels** across the entire 3,636-kanji corpus while maintaining **`41,065 / 41,787` (`98.27%`; `3,371 / 3,636` 100%-bound kanji)** bound stroke coverage and **`0` `check_scene` errors**:

- **Pass 166 (24 upgraded standalone labels, 24 stories)**: upgraded every remaining clinical geometric primitive drawing label to a crisp, non-circular 1–2 word concrete pictograph (`乙` `"s-hook"`, `二` `"parallel bars"`, `井` `"lattice frame"`, `卜` `"forked twig"`, `又` `"crossroads"`, `友` `"trail blaze"`, `右` `"guidepost"`, `土` `"planted cross"`, `巨` `"carpenter square"`, `巳` `"looped lasso"`, `巴` `"swirling whorl"`, `串`/`患` `"skewer"`, `曰` `"speech bubble"`, `王` `"gilded scepter"`, `目` `"slatted shutter"`, `竹` `"twin stalks"`, `缶` `"butter churn"`, `良` `"stemmed goblet"`, `西` `"curtained stage"`, `身` `"belted tunic"`, `酉` `"corked flask"`, `長` `"styling comb"`, `非` `"opposed wings"`, `食` `"tiered bento"`).
- **Pass 167 (1 new Grade-6 label, 6 Round-35 & `退`-family stories)**: added Grade-6 Kyōiku `退` `"retreat"` collapsing fragmented `艮+辶` across both `腿` (`14/14`) and `褪` (`15/15`) from 3 cues to 2; broke `魔`'s circular `"demon"` → `"demon"` collision by rebinding `鬼` to existing `"ghost"` (whitelisting `魔` in `single_gloss_inherent` for its own gloss); unpacked single-host 14-stroke black box `熏` in `燻` into transparent Grade 1–2 cues (`火+丿+十+黒` `"black"` via `original="黒"` crosswalk, `18/18` strokes); upgraded `資` to `kanjidic2-priority-mnemonic-meanings-2026-332` (`meaning[2]` `"resources"`); and fixed `憚`'s concessive causality.

The single overlapping pinned entry in `data/learner/mnemonic-examples.json` (`患`) was updated alongside `MATCH_SHA256`.

## December 25 multi-thousand competitor benchmark (3,214 items), classical radical projection (+1,448), 33 JLPT N1 stories, +80 Jōyō vocab examples & 1,551 story refinements

A stratified 3,214-item random sample (seed `2026122504`: 2,500 priority cards [1,500 Jōyō + 1,000 non-Jōyō], 250 non-priority drawings, 250 dictionary-only entries, and all 214 classical radical families) was benchmarked against WaniKani, Kodansha Kanji Learner’s Course (KKLC), Kanshudo, Kanji Koohii / Heisig RTK, KanjiDamage, Outlier Linguistics, and jpdb.io across 5 axes (`targetRetrieval`, `causalCues`, `conciseStyle`, `lookalikeAndChunking`, `dataAlignment`). Baseline priority-card mean scores were `composite=3.782` (`conciseStyle=3.340`, `dataAlignment=3.668`, `causalCues=3.854`, `targetRetrieval=3.880`, `lookalikeAndChunking=4.167`). [Structured benchmark & before/after report](../data/coverage/competitor-benchmark-2026-12-25.json)

All **57** net new approved claims (`6` zero-claim classical radical labels, `18` single-word parent-component labels, and `33` missing Modern JLPT N1 kanji stories), **64** upgraded single-claim classical radical labels with Kanji Alive CC BY 4.0 citations (`adapted-kanji-alive-radical-label`; 2 imprecise candidates `里`/`气` reverted during review), and **1,551** refined existing stories passed deterministic `test_mnemonic_corpus.py` / `audit_mnemonic_corpus.py` validation (`0` failures) and genuine independent multi-agent review (`2,744` claims reviewed; `2,737` review approvals applied after reverting `里`/`气`, `100%` approved across distinct author/reviewer identities and recorded in `data/reviewed-claim-revisions.yaml`):

- **Classical radical visual-name projection**: `736` → **`2,184`** strict unlabeled occurrences (**`+1,448`**, **2.97×**), driven by 6 new zero-claim heads (`爿/split plank`, `韭/leek`, `黹/embroidery`, `攴/tap`, `禸/footprint`, `鼓/drum`) and 64 single-claim classical radical heads citing `kanji-alive-radicals-csv`.
- **100% Modern JLPT N5–N1 mnemonic coverage**: Added all **33** missing Modern JLPT N1 stories (`伶侃允勺匁奎尭崚彪悌惇晏晟晨暉梧洵渥滉熙燿瑳瑶甫碩禎脩詢諄赳迪銑頌`), lifting `memoryAids` from `3,636` → **`3,669`** (`unmappedMemoryAids=0`).
- **Parent-component chunking**: Added **18** unique single-word parent labels (`莫/dusk`, `从/twinfolk`, `卆/trooper`, `枼/foliage`, `壬/spool`, `奄/coverlet`, `卉/bouquet`, `亢/neck`, `斬/cleaver`, `复/detour`, `匊/scoop`, `䍃/amphora`, `孚/brood`, `矣/arrowtip`, `耑/bristle`, `賁/ornament`, `亶/bunker`, `兹/sprouts`), lifting `distinctLabels` from `908` → **`926`** and `boundStrokes` from `41,116/41,787` → **`41,467/42,140`**.
- **Card vocabulary coverage**: Added **80** attested vacant Jōyō examples (`62` two-kanji compounds in `CONTEXT_ADDITIONS`, `18` single-kanji words in `READING_ADDITIONS`), lifting `cardVocabularyExamples` from `1,800` → **`1,880`** (`pinnedSenses=1,880`, `wholeWordOnly=0`).
- **Corpus-wide prose hygiene & permanent ratchet**:
  - `ingOpeners`: `260` → **`0`** (`-100%`; `tests/test_mnemonic_corpus.py` ratchet tightened from `<= 265` to `== 0`)
  - `slopWordStories`: `213` → **`15`** (`-93%`; remaining entries are target-gloss-inherent words such as `cedar`, `fragrant`, `shrine`, `sturdy`, `smoothly`)
  - `over24Words`: `["拮", "未", "由", "那"]` → **`[]`** (`-100%`); `over22Words`: `196` → **`13`** (`-93.4%`); `over20Words`: `502` → **`89`** (`-82.3%`)
  - `aboveSuggestedMaximum`: `2,442` → **`1,258`** (`-48.5%`); `meaningConflicts`, `belowQuarter`, and `splitCountWarnings` remain **`[]`**.
- **Post-refinement 500-card re-score** (seed `2026122599`; `350` refined + `150` untouched control cards; baseline per-axis means computed over cards with complete baseline axis scores: `n=183` refined, `n=87` untouched, `n=270` combined):
  - **Refined subset**: `composite` `3.405` → **`4.059`** (**`+0.654`**), `conciseStyle` `2.938` → **`4.423`** (**`+1.485`**), `targetRetrieval` `3.348` → **`4.089`** (**`+0.741`**), `causalCues` `3.462` → **`3.884`** (**`+0.422`**), `lookalikeAndChunking` `3.903` → **`4.229`** (**`+0.326`**), `dataAlignment` `3.375` → **`3.673`** (**`+0.298`**).
  - **Untouched control subset**: `composite` `4.177` → **`4.254`** (`+0.077`), with `conciseStyle` essentially flat (`3.734` → `3.724`, `-0.010`) while `dataAlignment` rose **`+0.238`** (`4.053` → `4.291`) from radical-name projections and vocabulary additions.
  - **Combined 500-card re-sample**: `composite` `3.654` → **`4.118`** (**`+0.464`**).

Qualified learner snapshot: `dist/manabi-kanji-refined.sqlite` (`sha256=fdd3a25014c8a312b3edbfb6c5816920e80bf60e09575d3e2bacd66e37b007a0`), verified with all 7 `verify-learner` flags.

## December 25 Round 2 full-corpus audit (100% of 3,669 kanji), zero over-length convergence (`aboveSuggestedMaximum=0`), 17 label upgrades/additions & blind 500-card re-score

Round 2 completed **100% competitor-audit coverage of all 3,669 kanji** by auditing the remaining **1,169** cards not included in Round 1’s 2,500-card benchmark (`retain=375`, `polish=613`, `rewrite=181`; pre-refinement means: `composite=3.980`, `targetRetrieval=4.191`, `causalCues=3.938`, `conciseStyle=3.737`, `lookalikeAndChunking=3.906`, `dataAlignment=4.126`). [Structured Round 2 benchmark & blind re-score report](../data/coverage/competitor-benchmark-round2-2026-12-25.json)

All **17** label actions (`4` upgraded classical radical heads + `13` unique parent-component labels), **1,707** refined stories, and **19** dependency-refreshed stories passed deterministic validation (`0` failures) and genuine independent multi-agent review (**`1,743 / 1,743` approved**, `0` revise, `0` missing; `5,187` fingerprints recorded in `data/reviewed-claim-revisions.yaml`; `5,319` valid claims, `68` sources, `7,395` exact references):

- **Classical radical heads & parent-component chunking**: Upgraded `戸/door`, `青/blue`, `彑/snout`, and `尢/crooked leg` from `selected-component-label` to `editorial-visual-name`, and added **13** unique parent labels (`氐/pedestal`, `耶/earring`, `娄/braid`, `㕣/gully`, `宁/lobby`, `桀/perch`, `敖/nomad`, `兀/stool`, `豈/kettledrum`, `尗/kinsman`, `聶/eavesdropper`, `朔/new moon`, `荅/chaff`), lifting `projectedVisualNames` from `2,184` → **`2,197`** and `distinctLabels` from `926` → **`940`**.
- **Story-aligned card vocabulary swaps (`CONTEXT_MATCHES`)**: Swapped 4 unpinned `vocab_mismatch` entries to match their Round 2 stories (`共` → `共同`, `候` → `気候`, `宮` → `宮殿`, `弊` → `弊害`) and regenerated all three `data/learner/mnemonic-*.json` overlays (`mnemonic-examples.json`: `116,255` B, `mnemonic-context.json`: `100,159` B, `mnemonic-readings.json`: `59,638` B — all well under `131,072` B), keeping `cardVocabularyExamples=1,880` (`pinnedSenses=1,880`, `wholeWordOnly=0`).
- **Zero over-length convergence & permanent ratchets**:
  - `aboveSuggestedMaximum`: `2,442` (baseline) → `1,258` (R1) → **`0`** (R2, **`-100%`**)
  - `over24Words`: `["拮", "未", "由", "那"]` → **`[]`**; `over22Words`: `196` → `13` → **`0`**; `over20Words`: `502` → `89` → **`0`** (`maxWords=20`, `meanWords=12.805`, `medianWords=13`, only `2` 5+-object stories above `18` words)
  - `ingOpeners`: **`0`**; `slopWordStories`: **`15`** (all target-gloss-inherent); `meaningConflicts`, `belowQuarter`, and `splitCountWarnings`: **`[]`**
  - Legacy `kanjidic2-2026-331` targets reduced from `128` → **`2`** (only pinned `休`/`語`; `kanjidic2-selected-meanings-2026-332=3,595`)
  - `tests/test_mnemonic_corpus.py` permanently tightened from `word_count > 45` to `word_count > 24` plus a permanent **`aboveSuggestedMaximum == 0`** guard coalescing split `part` groups from `data/structures.yaml`.
- **Blind 500-card corpus-wide validation re-score** (seed `2026122577`; `300` Jōyō + `195` non-Jōyō + `5` new JLPT N1; no R1/R2 edit status exposed to scorers):
  - **Overall (`n=500`)**: `retain=235` (**`47.0%`**, up from `14.4%` R1 baseline), `polish=209` (`41.8%`), `rewrite=56` (**`11.2%`**, down from `34.2%` R1 baseline), **`0` `over_length` flags**; means: `conciseStyle=4.034`, `targetRetrieval=3.968`, `dataAlignment=3.954`, `lookalikeAndChunking=3.856`, `causalCues=3.730`, `composite=3.908`.
  - **Matched difference-in-differences** (`n=171` R2-refined vs `n=160` untouched control; control reflects harsher fresh blind scorer calibration on `causalCues`/`lookalikeAndChunking`):
    - **R2-refined (`n=231`, `56.7%` retain, `8.2%` rewrite)**: `composite` `3.854` → **`3.980`** (`+0.126`; absolute `4.010` on all 231 cards), `conciseStyle` `3.337` → **`4.088`** (`+0.751`), `causalCues` `-0.039`, `lookalikeAndChunking` `-0.100`, `dataAlignment` `+0.017`, `targetRetrieval` `+0.001`.
    - **Untouched control (`n=269`, `38.7%` retain, `13.8%` rewrite)**: `composite` `3.919` → `3.819` (`-0.100`), `conciseStyle` `+0.124`, `causalCues` `-0.273`, `lookalikeAndChunking` `-0.361`, `dataAlignment` `+0.010`, `targetRetrieval` `-0.001`.
    - **Net DiD (refined − control)**: `composite` **`+0.226`**, `conciseStyle` **`+0.627`**, `lookalikeAndChunking` **`+0.261`**, `causalCues` **`+0.234`**, `dataAlignment` **`+0.007`**, `targetRetrieval` **`+0.002`**.

Qualified learner snapshot: `dist/manabi-kanji-r2-final.sqlite` (`sha256=59af591cecbf0e91a4b14f876cd91ad6a8560e24c33d5740d85385730e5e1c9f`), verified with all 7 `verify-learner` flags.

## December 25 Round 3 craft & non-mnemonic data leap: 29 parent labels, 36 Kanjipedia semantic roles, +12 Jōyō examples, 1,831 story rewrites & permanent anti-slop ratchets

Round 3 eliminated every remaining mechanical prose defect across all **3,669** English stories while upgrading non-mnemonic component chunking, Kanjipedia-cited `semantic-function` roles, and standalone Jōyō card vocabulary. [Structured Round 3 benchmark & blind re-score report](../data/coverage/competitor-benchmark-round3-2026-12-25.json)

All **1,896** Round 3 claims (**29** new parent-component labels, **36** new Kanjipedia-corroborated `semantic-function` claims, and **1,831** refined stories) passed deterministic craft validation (`0` failures) and genuine independent multi-agent review (**`1,896 / 1,896` approved**, `0` revise, `0` missing; `5,252` fingerprints in `data/reviewed-claim-revisions.yaml`; **`5,384`** valid claims, `68` sources, `7,395` exact references):

- **29 new single-word parent-component labels**: `昌/glowing`, `㑒/gable`, `𤇾/hearthfire`, `罔/hammock`, `奞/roost`, `乇/sprig`, `宓/cellar`, `晃/sunbeam`, `坐/bench`, `弔/wreath`, `㝵/ledger`, `旱/drought`, `瞿/owl`, `癸/compass`, `然/brazier`, `發/catapult`, `奠/chalice`, `敫/beacon`, `擧/hoist`, `夷/flatbow`, `奚/pouch`, `舀/bailer`, `牟/bellow`, `寉/loft`, `犮/hound`, `溥/mist`, `戎/poleaxe`, `帛/banner`, `彔/chisel`. `distinctLabels`: `940` → **`968`**; total story cues: `8,130` → **`8,059`** (`-71` fewer micro-cues); `boundStrokes`: `41,442` → **`41,477 / 42,140`** (`98.43%`).
- **36 new Kanjipedia-corroborated `semantic-function` (`Meaning`) claims** appended to `data/learner/semantic-component-selections.json` (total `91`): `俺(人)`, `喰(口,食)`, `嘘(口)`, `噛(齒)`, `国(囗)`, `嬉(女)`, `度(又)`, `強(虫)`, `怯(心)`, `悪(心)`, `意(音)`, `所(斤)`, `掴(手)`, `政(攴)`, `教(孝)`, `斐(文)`, `新(斤)`, `最(取)`, `様(木)`, `歪(正)`, `然(火)`, `狼(犬)`, `睨(目)`, `社(土)`, `私(禾)`, `策(竹)`, `繋(糸)`, `舐(舌)`, `蘇(艸)`, `表(衣)`, `覗(見)`, `讐(言)`, `阿(阜)`, `頬(頁)`, `馴(馬)`. `meaningFamilyPreviews`: `115` → **`120`**; `withMatchingGroupMeaning`: `1,279` → **`1,317`** (`+38`). (`projectedVisualNames` shifted `2,197` → `2,185` because 12 occurrences graduated from generic `Part` visual-name projections into full `Meaning` roles.)
- **+12 vacant single-kanji Jōyō `READING_ADDITIONS`** (100% compliant with `kanjidb/learner_vocabulary.py:335` single-kanji vacant-slot and sound-evidence invariants): `副`, `塔`, `寮`, `棺`, `欄`, `版`, `艇`, `艦`, `菌`, `賞`, `銃`, `零`. `cardVocabularyExamples`: `1,880` → **`1,892`** (`soundExamples`: `246` → **`258`**, `pinnedSenses=1,892`, `wholeWordOnly=0`). All three overlays stay well under `131,072` B (`mnemonic-examples.json`: `116,255` B, `mnemonic-context.json`: `100,159` B, `mnemonic-readings.json`: `65,065` B).
- **Zero mechanical prose defects & permanent ratchets**:
  - `maxWords`: `20` → **`18`** (`meanWords=12.768`, `medianWords=13`, `aboveSuggestedMaximum=0`, `over24Words=[]`)
  - `colons`: `119` → **`0`**; `commaIng`: `308` → **`0`**; `weakMeta`: `109` → **`0`**; `edOpeners`: `8` → **`0`**; `passive`: `2` → **`0`**; `ingOpeners`: **`0`**; `slopWordStories`: **`15`** (all target-gloss-inherent)
  - `tests/test_mnemonic_corpus.py` now permanently enforces **`colons == []`**, **`trailing_ing_clauses == []`**, and **`weak_meta == []`** alongside `ing_openers == 0`, `word_count > 24 == []`, and `aboveSuggestedMaximum == 0`.
- **Blind 500-card corpus-wide validation re-score** (seed `2026122588`; `300` Jōyō + `195` non-Jōyō + `5` new JLPT N1; zero edit status exposed):
  - **Overall (`n=500`)**: `retain=261` (**`52.2%`**, up from `47.0%` R2 / `14.4%` R1 baseline), `polish=187` (`37.4%`), `rewrite=52` (**`10.4%`**, down from `11.2%` R2 / `34.2%` R1), **`0` `over_length` flags**; means: `targetRetrieval=4.074` (`+0.106` vs R2), `dataAlignment=4.033` (`+0.079`), `lookalikeAndChunking=4.015` (`+0.159`), `conciseStyle=3.970`, `causalCues=3.754` (`+0.024`), **`composite=3.969`** (`+0.061` vs R2). Jōyō `composite=4.023`, non-Jōyō `composite=3.889` (`+0.124` vs R2).
  - **Structural issue counts vs R2 blind**: `vocab_mismatch` `25` → **`16`** (`-36%`), `lookalike_collision` `34` → **`24`** (`-29%`), `component_role_gap` `141` → **`126`** (`-11%`), `unbound_strokes` `48` → **`41`** (`-15%`).
  - **Matched difference-in-differences** (`n=170` R3-refined vs `n=163` untouched control — **positive on every single axis**): `composite` **`+0.197`**, `conciseStyle` **`+0.415`**, `targetRetrieval` **`+0.263`**, `causalCues` **`+0.146`**, `dataAlignment` **`+0.092`**, `lookalikeAndChunking` **`+0.070`**.

Qualified learner snapshot: `dist/manabi-kanji-r3-final.sqlite` (`sha256=0994c5750be05f4dd9166c221eb80fa246a9d92ec194f89b702fdc3e11cf470f`), verified with all 7 `verify-learner` flags.
## December 25 Round 4 causal craft, 59 parent labels, 25 semantic + 5 sound roles, 29 net-new vocab swaps & 4.004 blind composite

Round 4 tightened component-as-agent causality, eliminated slop/passive/`-ed`-opener phrasing, chunked **59** more parent components, added **30** corroborated `Meaning`/`Sound` role claims, swapped **29** net-new Jōyō `vocab_mismatch` examples (plus `社→会社`/`拠→拠点` aligned with PR #147 and `果`/`沢` retained under PR #149's `mnemonic-recall.json`), and reconciled cleanly with PRs #146, #147, #148, and #149 (`b098f101`). [Structured Round 4 benchmark & blind re-score report](../data/coverage/competitor-benchmark-round4-2026-12-25.json)

All **1,644** Round 4 claims (**59** single-word parent-component labels, **25** `semantic-function` claims, **5** non-Jōyō `modern-japanese-sound` claims, and **1,555** refined stories) passed deterministic validation, unmocked `scripts.audit_mnemonic_corpus` (**`0` `check_scene` errors** after restoring/fixing 32 incomplete split-`part` bindings and fixing `猪`/`秩`), and independent multi-agent review (`5,346` fingerprints in `data/reviewed-claim-revisions.yaml`; **`5,478`** valid claims, `69` sources, `7,397` exact references):

- **Corpus metrics (merged with PRs #146–#149)**: `stories=3,669`, `cues=7,970` (`-89` vs R3's `8,059`), `distinctLabels=1,029` (audit IDs; `1,018` casefolded texts), `withMatchingGroupMeaning=1,344` (`+27`), `boundStrokes=41,494 / 42,140` (`98.47%`), `meanWords=12.344`, `medianWords=12`, `maxWords=18`, `aboveSuggestedMaximum=0`, `colons=[]`, `commaIng=[]`, `weakMeta=[]`, `edOpeners=[]`, `passive=[]`, `splitCountWarnings=[]`, `meaningConflicts=[]`, `belowQuarter=[]`, `slopWordStories=2` (from `origin/main`).
- **Component roles & vocabulary overlays**: `semantic-component-selections.json` `91` → **`121`** (`meaningFamilyPreviews`: `120` → **`122`**, `soundFamilyPreviews`: `338` → **`339`**, `projectedVisualNames=2,179`). All 6 learner vocabulary assets stay under `131,072` B (`mnemonic-examples.json`: `116,247` B, `mnemonic-context.json`: `112,321` B, `mnemonic-readings.json`: `66,525` B, `mnemonic-recall.json`: `5,082` B, `card-vocabulary-nonjoyo.json`: `115,038` B, `card-vocabulary-reader.json`: `105,886` B); `cardVocabularyExamples=2,479` (`joyoCardVocabularyAdditions=1,774`, `nonJoyoCardVocabularyAdditions=587`, `mnemonicExampleReplacements=7`, `pinnedSenses=2,479`, `wholeWordOnly=0`).
- **Permanent ratchets added to `tests/test_mnemonic_corpus.py`**: `word_count <= 18` (tightened from `<= 24` while preserving PR #147/#149 17–18-word stories and strict `aboveSuggestedMaximum == 0`), `ed_openers == []`, `passive_constructions == []` (exempting bound labels and target-gloss-inherent nouns), and `incomplete_split_parts == []`.
- **Blind 500-card validation re-score** (pre-merge Round 4 snapshot, seed `2026122599`; `300` Jōyō + `195` non-Jōyō + `5` new JLPT N1; zero edit status exposed): `composite` `3.969` → **`4.004`** (Jōyō **`4.091`**, `60.7%` retain, `22` rewrites vs `28`), `retain=261` (`52.2%`), `polish=194` (`38.8%`), `rewrite=45` (**`9.0%`**, down from `10.4%` R3 / `11.2%` R2 / `34.2%` R1); `slop_filler` `141` → **`57`** (`-59.6%`), `weak_cloze` `129` → **`84`** (`-34.9%`), `component_role_gap` `126` → **`82`** (`-34.9%`). Isolated Round 3 → Round 4 overlap DiD (`n=57`): `composite` **`+0.183`**, `causalCues` **`+0.334`**, `conciseStyle` **`+0.317`**, `targetRetrieval` **`+0.266`**, `dataAlignment` **`+0.012`**, `lookalikeAndChunking` `-0.017`.

Qualified merged learner snapshot: `dist/manabi-kanji-r4-final.sqlite` (`sha256=6c8249854752ebba0479d3bf33f1495aba4e32d785ece96d9d4eaa4465c9183e`), verified with all 7 `verify-learner` flags.

## December 26 Round 5 causal depth, 82 parent labels, 57 semantic + 8 sound roles, 12 vocab swaps, 10 target retargets & 66–34 paired blind A/B win

Round 5 eliminated all **45** split-`part` double-mention bugs, chunked **82** more parent components (including `夗/futon` across `宛/怨/苑` and `匹/bale` in `甚`), added **65** corroborated `Meaning`/`Sound` role claims (**57** `semantic-function` + **8** non-Jōyō `modern-japanese-sound`, bringing `semantic-component-selections.json` to **`186`**), swapped **12** unpinned Jōyō `vocab_mismatch` examples via `CONTEXT_MATCHES`, retargeted **10** archaic/misaligned target glosses (9 PR #148 non-Jōyō alignments + `丑` zodiac sign), and tightened **1,065** net stories (`1,097` authored and independently reviewed − `31` restored to `origin/main` for `check_scene` split-group strictness; `彬` independently updated to bind `kvg:05f6c-g2` `木` + `kvg:05f6c-g3` `杉/bonsai`). [Structured Round 5 benchmark, blind re-score & paired A/B report](../data/coverage/competitor-benchmark-round5-2026-12-26.json)

During Round 5 validation, the initial blind 500-card re-score (`seed 2026122605`: `composite=4.002`, `causalCues=3.852`, `nonJoyo=3.940`, `rewrite=44/500 [8.8%]`) caught **181** modified stories whose authors had inadvertently dropped their target gloss keyword while trying to avoid early target echoes (`LOST_GLOSS` `n=31`: `targetRetrieval=2.906` vs `KEPT_GLOSS` `n=119`: `targetRetrieval=4.218`). Round 5b surgically recovered all **181** `LOST_GLOSS` + **3** `both_missing` stories plus all `r5Edited` blind-500 `rewrite`/`slop_filler`/`weak_cloze`/`targetRetrieval<3.8` cards (**226** stories total, `226/226` independently approved with **`0` missing target glosses** and unchanged `occurrences` bindings).

- **Claim validation & permanent ratchet**: `kanjidb validate` passed with **`5,625` claims**, `69` sources, and `7,397` exact references (`5,493` fingerprints in `data/reviewed-claim-revisions.yaml`). Added permanent `test_approved_english_stories_have_no_split_part_double_mentions` ratchet to `tests/test_mnemonic_corpus.py`.
- **Corpus metrics & unmocked audit**: `stories=3,669`, `cues=7,862` (`2.143` mean cues/story, `-108` vs R4), `distinctLabels=1,109` (`1,098` casefolded texts), `withMatchingGroupMeaning=1,402` (`+58`), `boundStrokes=41,500 / 42,140` (`98.48%`), `meanWords=12.158` (vs R4 `12.344`), `medianWords=12`, `maxWords=17` (vs R4 `18`), `aboveSuggestedMaximum=0`, `colons=0`, `weakMetaVerbs=0`, `edOpeners=0`, `passive=0`, `splitPartDoubleMentions=0`, `splitCountWarnings=0`, `meaningConflicts=[]`, `belowQuarter=[]`, `genericActors=3`, `slopWords=1`, `stativeVerbs=126` (down from `576`), `tackedEndings=92` (down from `335`). All 6 learner vocabulary assets stay under `131,072` B (`mnemonic-examples.json`: `116,247` B, `mnemonic-context.json`: `118,141` B, `mnemonic-readings.json`: `66,525` B, `mnemonic-recall.json`: `5,082` B verbatim, `card-vocabulary-nonjoyo.json`: `115,038` B [`286` entries], `card-vocabulary-reader.json`: `105,886` B [`301` entries]); `cardVocabularyExamples=2,479`, `pinnedSenses=2,479`, `wholeWordOnly=0`.
- **Fresh blind 500-card re-score (`seed 2026122606`) & isolated R4→R5b DiD**: Raw means (`composite=3.962`, `causalCues=3.770`, `dataAlignment=4.033`, `newN1=4.048`, `retain=257/500 [51.4%]`, `rewrite=47/500 [9.4%]`, `vocab_mismatch` `31 → 20` [`-35.5%`], **`r5EditedMissingGloss=[]`**) reflected `-0.178` stricter blind-rater calibration measured directly on identical untouched control cards (`n=34`). Isolated Round 4 → Round 5b overlap Difference-in-Differences (`n=27` edited vs `n=34` untouched control) is **positive on all 6/6 axes**: `composite` **`+0.228`**, `causalCues` **`+0.332`**, `targetRetrieval` **`+0.254`**, `dataAlignment` **`+0.248`**, `lookalikeAndChunking` **`+0.223`**, `conciseStyle` **`+0.082`**.
- **Blind coin-flipped paired A/B head-to-head (`n=100` edited stories, `seed 2026122699`)**: Round 5b beat Round 4 **`66–34` (`0` ties, `66.0%` win rate, two-sided sign test `p = 0.00179`)**.

Qualified merged learner snapshot (reconciled with PRs #151 and #152 at `f077a234`): `dist/manabi-kanji-r5-final.sqlite` (`sha256=cea8559fdb164bcc6a6c7e6f3f41737226243a92cb64cb802775f2ee14b1194b`), verified with all 7 `verify-learner` flags.
