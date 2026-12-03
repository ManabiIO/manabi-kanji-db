# Jiten kanji frequency ranking

Jiten (Jitensoft) publishes the kanji frequencies used in the learner's
editorial priority cohort. The December 3, 2026 CSV contains 14,271 rank
assignments and is retained as `sources/jiten-kanji-2026-12-03.csv`.
The snapshot SHA-256 is
`59a67cc30fbc863acf2632dd4fe717e66fa038f533f0506d0c9e8481b463d89d`.

The source ranks characters in Jiten's Japanese media corpus, which includes
anime, drama, films, books, games, and manga. The project combines exact
Jiten scalars and ranks with the pinned KANJIDIC2 dictionary to select the
top 1,000 ranked non-Jōyō entries. In the learner SQLite, the cohort table
preserves the rank, line locator, and citation for each selected scalar.
The separate KANJIDIC2 newspaper rank is retained where available.

Attribution for the frequency data and its indexed projection goes to Jiten
(Jitensoft) and contributors, under Creative Commons Attribution-ShareAlike 4.0.

[Frequency dataset and licence statement](https://jiten.moe/frequency-dictionaries) · [Jiten terms](https://jiten.moe/terms) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
