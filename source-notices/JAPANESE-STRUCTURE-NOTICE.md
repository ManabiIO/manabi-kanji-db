# Japanese character structures from BabelStone

The learner dictionary includes a Japanese-source projection of Andrew West's
BabelStone IDS snapshot dated 2025-06-27 (Unicode 16.0). The source record uses the custom identifier
`LicenseRef-BabelStone-IDS-Waiver`. Andrew West grants personal and commercial
use of the IDS data and expressly waives copyright claims to its presentation
format in section 2 of the file header. This custom waiver applies to the
BabelStone edition as maintained and presented by West; the source states that
it incorporates data provided by Kawabata Taichi, John Knightley, and IRG
member-body encoding submissions. Contributions and source lineage are kept
separate; this record does not relabel those upstreams under a blanket
public-domain license. The original download's
SHA-256 is `cc2a0a97e6a51ed6ebe59870ef2af66e83f3c3c27387d79b4441bb2d791d78b1`.

[Original data and terms](https://www.babelstone.co.uk/CJK/IDS.TXT)

The projection uses only an explicit Japan source flag `J`. A bracketed
`[J]` describes a virtual component form in the source. The reader keeps
each ideograph scalar as written and includes the original flags and the
one-based text line and tab field. The linked citation identifies the exact
snapshot retained in `sources/babelstone-ids-2025-06-27.txt.gz`.

| Status | What the source provides |
| --- | --- |
| `complete` | An IDS that specifies the placement and encoded operands of the layout. |
| `partial` | An IDS with an unencoded or unknown component, an unspecified shape difference, or placement ambiguity involving overlay or subtraction. |
| `self-only` | The source repeats the whole character without describing smaller parts. |
| `unrepresentable` | The source uses only the unknown marker `？`. |
| `unavailable` | The snapshot has no explicit Japanese-source description for this exact scalar. |

The descriptions concern layout in the cited Japanese source. They carry no
stroke order, component meaning or sound, or etymology. A font may draw the
same component differently. The reverse index records encoded leaves with
their positions in the expression, including repeated leaves. It excludes
unencoded and unknown operands or uncertain shapes under the approximation,
overlay, subtraction, mirror, and rotation markers. An encoded leaf can lack
a dictionary card of its own.
