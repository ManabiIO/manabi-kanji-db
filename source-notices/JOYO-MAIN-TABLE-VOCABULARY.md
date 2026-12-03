# Official Jōyō Kanji main-table vocabulary

The Government of Japan's 2010 Cabinet Notification (常用漢字表) is the authority
for the main-table vocabulary. The transcription includes its reading labels,
their one-character indentation, the example groups and remarks. The source
registry applies Japan Copyright Act Article 13 to this material from the
Cabinet Notification. The adapted records reproduce those four fields via the
official Agency for Cultural Affairs index. [Cabinet Notification PDF](https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/pdf/joyokanjihyo_20101130.pdf) · [Agency reading index](https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/kanji/joyokanjisakuin/index.html) · [Copyright Act Article 13](https://laws.e-gov.go.jp/law/345AC0000000048#Mp-At_13)

- Cabinet Notification dated 2010-11-30. PDF SHA-256
  `d9f28aeb4ce8250dbde07de20ac66cca71805ba09d94e4942c752dffa84d8d42`.
  Physical pages 11–161 contain the main table. Sections 7–12 on physical
  pages 2–3 explain the reading indentation, example scope and remarks.
- Official Windows-31J HTML index, last modified 2024-03-18, retrieved
  2026-12-02. SHA-256
  `33cb7b99d88d069a5e6e228a71f587285c9fa3cc6937e74022928524569f26f3`.
  Table `#urlist` body rows 1–2136 are physical HTML source lines 143–2278.
- Canonical UTF-8 TSV SHA-256
  `219f9f710d944014273984e4ae84fe10df6b39a1d8bfe46f425f48d80425a14e`.
  Each row after the header has a physical PDF page, the character and the
  three index cells. Pipes retain intra-cell line boundaries. A final `-`
  denotes an empty remarks cell. Leading ideographic spaces in the reading
  cell retain the one-character indent. Trailing layout whitespace is dropped.

The pinned PDF and index were retrieved and hashed independently. The PDF's
character headings and page coordinates establish every locator. The complete
reading and example columns were checked by PDF coordinates against the index
for target scalars, reading order, indentation and which examples appear under
each reading. The PDF also resolves the continuation lines for 極, 真 and 把
and the shifted はね line under 羽. Empty lines used for formatting remain
in the canonical source cells, with only the lines that carry examples
grouped into the SQLite reading rows. Remarks are kept on the character
row, where the notes can supply context even when the third column is empty.

Full-width punctuation, bracketed text and parenthesized text in an example
group are part of its source display. No JMdict senses or readings were used
to construct the groups. The source's note column, including any appendix
references, is kept out of the example column.
