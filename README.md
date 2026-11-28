# ManabiIO Kanji DB

ManabiIO Kanji DB is a community maintained, open data overlay for kanji. It
keeps Japanese glyph structure, component labels, occurrence roles, readings,
historical evidence, and mnemonic stories traceable to their sources. The
canonical authoring format is small YAML files; the release format is a
deterministic, indexed SQLite snapshot.

The overlay identifies KANJIDIC2 entries by the exact literal Unicode scalar
and its `U+` codepoint. It does not duplicate general readings, glosses,
frequency, grades, strokes, or dictionary IDs. Claims identify the specific
source, revision, selector and rights scope that supports them. Candidate or
unresolved material remains out of the current approved learner view.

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
source backed labels.

## Scope and attribution

The [reuse catalogue](sources/reuse-scopes.json) records field and asset restrictions across
45 researched sources. The [registry](sources/registry.yaml) records the pins used by the database.
The [coverage manifests](data/coverage) identify imported donor rows, public passage bindings,
component naming gaps, example-reading decisions, 181 independently approved donor claims,
11 held revisions, and source candidates awaiting review.

### Using a snapshot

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

Initial structural coverage follows the pinned KanjiVG release and the
KANJIDIC2 identity baseline. Each release includes the generated database,
input manifest, checksums, schema, attribution and source notices. Review
counts distinguish imported candidates, Japanese applicability, editorial
approval, redistribution permission, and current publication eligibility.
