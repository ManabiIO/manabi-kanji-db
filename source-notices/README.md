# Imported source notices

Notices here apply only to the named material and do not license unrelated
fields or media. Each notice is retained beside a pinned source record in
`sources/registry.yaml`.

## Initial sources

- **KanjiVG** (`r20260714`): Ulrich Apel and contributors, CC BY-SA 3.0.
  Original notice: `KANJIVG-COPYING.txt`. Only Japanese stroke/group structure
  is imported; the complete KanjiVG drawings are not bundled in this project.
- **KANJIDIC2** (`2026-331`, file version 4): EDRDG and contributors, CC BY-SA
  4.0. Literal and codepoint provide the overlay join. Individual teaching
  claims cite exact selected sense or Japanese-reading fields; general reading
  and meaning lists are not copied.
- **Kanji Alive Japanese Radicals**: Kanji Alive, CC BY 4.0 for the radical
  language data. Radical names and variant relations are imported from the two
  pinned CSV files. The project selected, shortened, or reworded English terms
  from these exports for individual visual labels. Each adapted claim identifies
  the source row and the Japanese glyph group used in review.
  Mnemonic hints, images, animation and font files are
  excluded from this license scope.
- **ManabiDictionaries editorial data v26**: project-authored explanatory data
  offered under CC BY-SA 4.0 in the donor's data distribution. Only eligible
  data fields are migrated. Missing public evidence remains in typed intake;
  the donor repository is not used as sole factual evidence.
- **Kanjium**: Kanjium contributors, CC BY-SA 4.0. The pinned import includes
  phonetic families and memberships, component structure, radical names, and
  compact meaning candidates. Reading and component suggestions remain
  unreviewed, and Kanjium lineage is not independent corroboration.
- **kanji-db.com data**: uball and contributors, CC BY-SA 4.0. The published
  relation tables are retained with upstream KANJIDIC2/JMdict/KanjiVG/IDS/
  Unihan lineage. Every row remains a candidate, not an approved Japanese cue.
- **Wikimedia Commons ACC assets**: only the 17 exact Sears-derived SVGs in
  `assets/historical-forms/` use the per-file public-domain dedication and
  fallback recorded in the preserved notice and permission file. 山-oracle.svg
  is Wargaz's separate public-domain transcription.
- **川 oracle image**: one Commons public-domain transcription from the Sinica
  CC0 inscription 43.E993 is recorded separately in
  `HISTORICAL-FORMS-NOTICE.md`. It is not a Sears-derived asset and uses no
  Sears permission.
- **Kanji Alive drawings**: three modern teaching illustrations (山, 木, 貝)
  under CC BY 4.0. The exact attribution is in
  `KANJI-ALIVE-ANIMATIONS-NOTICE.md`; these are not historical forms. Hints,
  other graphics, and fonts are excluded.
- **JMdict and JmdictFurigana**: EDRDG and contributors, and Doublevil and
  contributors, CC BY-SA 4.0. Selected teaching examples cite exact spelling,
  reading, and per-character ruby alignment records. Bulk dictionaries and
  generator code are not included. See `VOCABULARY-EVIDENCE-NOTICE.md`.
- **Official Jōyō main-table vocabulary** includes public-domain reading labels,
  example groups and remarks from the 2010 Cabinet Notification, checked
  against the Agency for Cultural Affairs index. See
  [JOYO-MAIN-TABLE-VOCABULARY.md](JOYO-MAIN-TABLE-VOCABULARY.md).
- **Unicode CJKRadicals 17.0.0**: Unicode, Inc., under Unicode License V3.
  The exact 214 classical radical-number mappings are retained in
  `sources/CJKRadicals-17.0.0.txt`; only its explicit radical number, radical
  character, and unified-ideograph fields are used. The license is retained in
  `UNICODE-LICENSE.txt`.
- **CODH 篆書字体データセット v2**: one identified TE00039 seal-script crop
  under CC BY-SA 4.0. Its original image providers are listed in
  `CODH-provider.ja.txt`; no full book scan is included.
- **CODH 篆書字体データセット v2 seal-script index** includes the selected printable
  references and metadata for the TE00039 edition under CC BY-SA 4.0.
  See [CODH-TE00039-history.txt](CODH-TE00039-history.txt).
- **Academia Sinica 小學堂**: three individual glyph images under CC0 1.0.
  The selected fontcode identifies each record; fonts and full scans are not
  included. These assets remain candidates pending distinct asset review.

The corresponding license evidence URLs and exact pins are recorded in the
source registry. Changes to upstream bytes require a new source revision and
review, not an in-place overwrite of community claims.

- **Additional Commons radical-head artwork**: twelve verified Shang oracle-bone vectors are included under per-file public-domain releases, linked to matching Sinica CC0 query records; four visually unresolved source candidates remain withheld. Exact identities and attributions are in `HISTORICAL-FORMS-NOTICE.md`, `assets/assets.yaml` and `commons-assets-provenance.json`.

The [CODH seal-script work catalogue notice](CODH-TENSHO-catalogue.txt)
records attribution and the commercial reuse scope of the 36 additional
work indexes. The separate [TE00039 notice](CODH-TE00039-history.txt)
covers the scan-coordinate catalogue.

The [Jiten kanji frequency notice](JITEN-KANJI-FREQUENCY-NOTICE.md) covers the
ranked character snapshot used to select the editorial cohort. The
[Japanese structure notice](JAPANESE-STRUCTURE-NOTICE.md) records BabelStone's
data-presentation waiver and upstream sources. A separate
[mnemonic quality review](MNEMONIC-QUALITY-REVIEW.md) describes the sampled
comparisons and ongoing text-review rubric.
