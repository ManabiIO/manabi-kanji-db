# Contributing

Choose one character, visible form, or source correction. Give reviewers a concrete question, such as whether a particular 青 group supplies a useful clue to a selected Japanese on reading. A community patch can include an unresolved item while its evidence is being investigated.

## Start from the glyph

Join a character to the external KANJIDIC2 baseline by literal and codepoint. Look up the pinned Japanese decomposition and identify the exact group or stroke set. For 林, specify which 木 you mean. Keep source group identities when strokes form a split component. An encoded lookalike is insufficient to identify an unencoded fragment.

Choose the kind of contribution before writing the explanation. Visual labels describe what someone can see. Semantic and historical phonetic claims describe an evidenced role in formation. A present-day sound clue connects an occurrence to a particular Japanese reading. A fictional scene can help recall a meaning without implying any historical connection.

## Supply evidence for each fact

For an independently authored formation explanation, run `python -m kanjidb draft-history --help`.
The command checks the reference against the current registry and prints candidate YAML. Save it in
`content/` with a new claim ID, run validation, and request an independent review.

Reuse the source record when it already exists. Add an exact reference identifying an upstream record, its public URL and the passage, row, or group that supports the claim. Include the immutable revision or retrieval timestamp and content hash. Bind each claim to its references. Check whether two sources derive from the same dataset before treating them as corroboration.

For an example, identify the intended JMdict entry and spelling/reading combination. Check that the alignment supports the reading assigned to this kanji. A grouped ruby annotation may cover several characters. A missing common example leaves an attested reading eligible for further investigation.

## Check rights before importing

Record the grant for the field, passage or asset you propose to redistribute. Preserve its original attribution and record changes. For images, supply the description page, media URL, license evidence, creator, revision, and image type. A modern tracing and a photographed inscription require different descriptions. A source can supply a factual citation even when its wording or images cannot be redistributed.

Keep imported assertions and editorial changes in their respective collections. Re-running a source adapter must preserve community edits. Put unresolved rights, contradictory evidence and incomplete selectors in intake with the specific reason and the next decision needed.

## Write labels, stories and translations

For worked examples and the editorial recall check, see the [mnemonic review guide](docs/mnemonic-review.md).

For a new visual nickname, cite the Japanese glyph and exact occurrence that makes the name recognizable. For a mnemonic, choose a sourced meaning or reading, bind the labeled occurrences visible in the chosen glyph, and write a short scene that calls the target to mind. Credit its author and state whether it is original or adapted. Adaptations require a compatible grant and precise attribution. An original story has no external source for its fictional events. Do not copy scenes or signature hooks from competing mnemonic products. Make the visible cue lead to the selected target, and keep a meaning story distinct from reading support and etymology. The story should rely on the actual bound occurrences, including repeated or nested groups. Review the completed text with its exact source selector and occurrence bindings before approval.

Check the number of objects against the drawing. Keep all stroke bindings for
a split KanjiVG component, but count parts with the same element and number
as one object. In 嗅 the final dot completes one dog. In 林 each tree has its
own complete group. Check `splitCountWarnings` in the corpus audit for possible
overcounts and compare similar characters with the target word hidden.
Check partial groups separately. In 形 the second group named 干 is a
single vertical stroke. In 栞 both groups are complete. See the
[worked comparison](docs/mnemonic-review.md#checking-the-order-and-number-of-shapes).

Specify the target language and reader locale separately. An English explanation can describe Japanese using Japanese-language evidence. When translating, identify the exact revision of the localized text you translated. A change to that text requires a stale designation until the translation is checked again. Independently authored localized wording has its own revision history.

## Mnemonic editorial rubric

- Hide the meaning label and check whether the scene retrieves the selected target. Each visible cue should cause, change, or distinguish the outcome.
- Check each exact glyph occurrence against the scene, including repeated and nested groups. Count repeated forms separately when the count matters, as in the three 車 occurrences in 轟.
- Keep meaning, reading, and formation claims distinct. A meaning story needs a selected meaning source; a pronunciation cue needs an exact Japanese reading source; neither implies historical component function.
- Compare nearby forms and likely competing answers. Revise when another target is easier to retrieve than the selected one.
- Use original scenes and wording. Do not reuse a competitor’s story, distinctive setup, or signature hook. Record comparisons by public reference and describe only the design choice being assessed.

### Style guide for concise, memorable stories

- **Explain what is happening, not just the parts.** Every story must answer *what is happening* and *why* the components lead to the target meaning, in **8–14 words** (1–2 cues) or **10–18 words** (3–4 cues). Cut decorative adjectives and unrelated setup, but keep the concrete noun or verb that explains the link. For example, for `答` (*answer* = bamboo + fit), write *“Slide the bamboo puzzle strips until they fit together to show your answer.”* instead of *“When the bamboo strips fit, you have your answer.”* (which omits the puzzle and leaves no reason why fitting gives an answer).
- **Give short stories real stakes or motivation.** When a story is under ~12 words, add the concrete reason or urgency that makes it stick (for example, `名`: *“It is too dark in the evening to see faces, so your mouth calls out your name.”* rather than *“In the evening, your mouth calls out your name.”*; `近`: *“Don’t walk too near while I am swinging this ax.”* rather than a polite flat statement).
- **Minimal cast only.** Include only the bound components (plus `you`/`I` and the literal target). Do not invent unrelated framing events or props (balloon races, orchestras, stadium counters, random professions) that compete with the real components for memory.
- **Drop straight into action.** Prefer active or imperative beats (*“Press your ear inside the gate.”*) and direct second-person *you*. Avoid repetitive front-loaded participial or prepositional openers (*“Lifting…, the…”*, *“Beneath…, the…”*).
- **Embed spatial layout in the verb.** When layout helps, show it through action (*towers above*, *ducks under*, *weighs down on*, *press inside*) instead of spending a separate sentence announcing geometry (*“X sits on top of Y.”*). Skip geometry when the meaning does not need it.
- **Avoid AI-slop markers and recycled scenery.** Do not use em dashes (`—`) or semicolons (`;`). Use plain periods, commas, and occasional quotes or question marks. Avoid stiff leading or trailing participial clauses (*“Fearing …, the …”*, *“Painted on …, the …”*, *“, leaving …”*, *“, holding …”*, *“, proving …”*, *“, revealing …”*); start with an action or concrete subject and finish with a direct verb or crisp second sentence instead. Avoid filler adverbs (*neatly*, *gently*, *smoothly*, *utterly*, *briskly*) and overused default nouns/adjectives (*crisp*, *sturdy*, *gleaming*, *cedar*, *brass*, *lacquered*, *fragrant*, *hushed*, *shrine*, *lantern*, *plaza*, *apprentice*, *grower*, *clerk*, *sentry*, *envoy*, *curator*, *mason*).
- **Guard core concrete radicals only.** Avoid mentioning unrelated high-frequency concrete radicals (like *fire*, *water*, *tree*, *mouth*, *hand*, *dog*, *moon*, *sun*); ordinary verbs, adjectives, and function words are fine so prose stays natural.

## Review and qualify

For included historical radical art, record the reviewed asset digest and the
revisions and hashes of its description and media references in
`data/learner/radical-art-review.yaml`. Review the new evidence before updating
those pins when the source changes.

A different reviewer checks the cited evidence, Japanese applicability, rights, and usefulness of the actual wording. Record the reviewed revisions, date, reviewer identity and type, decision, and reason. Identify automated or agent review explicitly. Reassess approvals when the facts, evidence, labels, or text they depend on change.

Record the reviewer’s identity separately from the PR number. The frozen
`data/coverage/legacy-review-identities.json` records the unresolved identities
from the earlier editorial passes. Each entry covers only the exact old claim,
review metadata and dependency fingerprint. Never add to it or regenerate it
when editing a claim. Record an independent review on the changed claim instead.

After an independent review approves a claim, record its exact fingerprint in `data/reviewed-claim-revisions.yaml` alongside the claim update. Compute it with `kanjidb.validation.claim_review_fingerprint`, passing the reviewed claim, claims by ID, registered references by ID, and imported structures by ID. The fingerprint binds the wording, citations, selectors, and any source text and labeled occurrences used by the claim. A change to those inputs requires a fresh review for each affected approved claim. While that review is pending, use `status: stale` and retain the historical review record. Rebuilding or importing claims does not renew approval.

The seed importer also applies `data/mnemonic-approval-receipt.json`. Keep the receipt, source TSVs, and generated claims together so an import reproduces the reviewed text, exact target selector, author credit, and approval fingerprint.

Run the shared validator and tests from the repository root.

```sh
python -m kanjidb validate
python -m unittest discover -s tests
python -m kanjidb verify-reproducible
```

For revision-pinned MediaWiki citations, preserve the same wiki and numeric
revision through redirects. The citation audit recognizes `oldid` and
`Special:PermanentLink/<revision>` forms. A matching redirect only confirms the
revision identifier; review the cited passage and its support for the claim
separately. Changed, missing, ambiguous, and cross-wiki destinations require
manual review before treating retrieval as successful.

Maintainers dispatch **Validate a pull request** from main with the PR number and its full current head SHA. Check that the successful `kanji-db/manual-validation` status belongs to the revision being merged. Repeat after any push to that PR. A schema migration may need staged backward compatibility so the trusted validator can check the submitted content.

**Qualify and optionally publish main** runs on manual dispatch. Publishing defaults to off. Select it to release a qualified main snapshot and its checksums.

## Contribution terms

By submitting original data, explanations, translations, mnemonic stories or documentation, you agree to license your contribution under CC BY-SA 4.0. Newly written software, schemas, and tests use MIT. Include the original rights and attribution for third-party material and identify any modifications.
