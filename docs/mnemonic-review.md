# Reviewing a kanji mnemonic

Start with the exact Japanese target and the visible occurrences in the learner’s glyph. A story for 間 can teach “interval” by showing sunlight cross between two gateposts. Showing the instant the sun appears at the gate leaves the learner to guess what time span to remember.

1. Cover the target word and read the scene. Write down the first meaning it brings to mind. For 曜, “Tuesday” cues a day of the week. Counting seven days can lead to “week.”
2. Point to each bound occurrence in the glyph. Ask what each one does in the scene. In 轟, three separate cars rev in turn and their engines make the roar. Each 車 has its own occurrence ID.
3. Compare a nearby form. For 問, 間, and 聞, the mouth, sun, and ear inside the gate should lead to three different answers. Keep a short existing story when it already makes the distinction.
4. For a reading mnemonic, identify the exact reading and verify it against the cited Japanese source. The stories screened in this review all targeted meanings. Historical sound roles and modern Japanese readings have their own evidence.
5. Draft from the project’s sourced cues. A reviewer can compare another course’s treatment of the same character and give a cue-level brief to a separate author. Use original wording and scenes. Record the target, occurrence IDs, exact text revision, outcome, and reviewer.

## December 2026 editorial sample

An agent screened the 150 stories in the December 3 snapshot and reviewed 35 closely, including both non-jōyō stories, 閃 and 柏, repeated components in 林 and 森, and the similar-looking gates. The reviewer retained 26, requested five substantive revisions, and identified four smaller improvements. The sample was selected to find editorial problems. Its results give no estimate of learner recall or a corpus-wide defect rate. [Reviewed snapshot](https://github.com/ManabiIO/manabi-kanji-db/releases/tag/snapshot-f47de159a4456dc38cac7614124fd4aa228149b8)

The reviewer compared twelve characters across WaniKani and KanjiDamage. On 林, WaniKani makes both trees visible, while its English keyword also applies to 森. KanjiDamage’s smaller “grove” sense helps distinguish the pair. On 銅, the alternatives introduce gold or a bronze-medal association. Manabi’s selected target is copper, so its revised scene has the same metal in a pipe and kettle. Course-specific component names and goals matter when comparing examples. [WaniKani 林](https://www.wanikani.com/kanji/林#meaning) · [KanjiDamage 林](https://www.kanjidamage.com/kanji/336-grove-%E6%9E%97) · [WaniKani 銅](https://www.wanikani.com/kanji/銅#meaning) · [KanjiDamage 銅](https://www.kanjidamage.com/kanji/975-bronze-%E9%8A%85)

Eight matched Koohii study pages required sign-in. Koohii’s own public teaching example uses 侍 and 持 to demonstrate a recurring sound-linked family. That technique can help a learner who knows the earlier association. For a standalone meaning card, check that the scene works on its own. The comparison covers that public example only. [Koohii teaching example](https://kanji.koohii.com/news/id/71) · [Koohii story guidance](https://kanji.koohii.com/learnmore)

## Release 40 editorial updates

An independent reviewer approved nine exact story revisions and ten new stories. Each approval is bound to its exact text, selected meaning, source revision, visual labels, and occurrence selectors in `data/mnemonic-approval-receipt.json`; the generated claim fingerprints are recorded in `data/reviewed-claim-revisions.yaml`. In the Release 40 snapshot dated 2026-12-03, the updated corpus had 160 approved English stories. The receipt confirms the three separate 車 occurrences in 轟 and the source-backed variant cue 氵 in 汲. These are editorial checks, not learner-recall measurements. No competitor story text is included in the comparison notes.

The earlier 150-story screen and 35-story close sample remain a record of the prior snapshot. The 19 changes extend that review; they do not turn the earlier selected sample into a representative quality estimate.

## English mnemonic coverage

This edition covers the 2,136 jōyō kanji and 1,000 additional kanji selected by the pinned Jiten frequency ranking. Each character has an original English story with a recorded independent agent review. The two cohorts are disjoint. The separate history, reading-example, and component-role collections have their own coverage.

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

## Round two sample

The second review uses the published SQLite snapshot from main commit `7471b59e86076a0b02ca81413455cf01c8ca235e` (SHA-256 `6dbd0383dbe9fc11631b8d49bade15c4a26e84a9f4571b3c1db25d3c3aed69df`). Its reproducible seed, rankings, population counts, sampled claim revisions, and overlap with the first random sample are in [the frozen selection](../data/coverage/mnemonic-review-selection-2026-12-04-round2.json).

The uniform part ranks every published learner story by SHA-256 and draws 16 jōyō and 16 frequent non-jōyō stories. A separate sample checks stories bound to exactly one whole-drawing KanjiVG root group: 12 of 82 jōyō stories and all four available frequent non-jōyō stories. This root-only condition differs from stories that happen to use one component group. The two draws overlap the earlier 64-story sample on 巴 and 曰. Three related reviews, 乙, 士, and 斤, remain outside the random sample and its rates.

The consolidated receipt records each disposition, approved text hash, Japanese target selector, component label, full stroke selector, and public comparison URL. WaniKani and KanjiDamage pages were used where available. Requests for individual Koohii study pages returned the same sign-in page, so they did not provide accessible comparator stories. The receipt records access status and snapshot hashes without copying competitor story text. This editorial review evaluates cue alignment; it does not measure learner recall.
