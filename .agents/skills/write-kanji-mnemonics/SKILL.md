---
name: write-kanji-mnemonics
description: Write, sample or review Manabi’s English kanji mnemonics for meaning or reading recall. Use for original stories, component imagery, lookalike comparisons and decisions about keeping existing wording.
---

# Write kanji mnemonics

Aim for one image the reader can see at a glance and use to recover the target. A short phrase can do this. Prefer one natural sentence. Use two when the second makes something click.

## Before writing

Work from the repository root. For an existing card, open its YAML in `content/stories/en/`. The filename for 犬 (U+72AC) is `story-en-u72ac.yaml`. Read the selected sense or reading at `story.targetReference` and `story.targetSelector`. Resolve the referenced entry in `sources/registry.yaml`. Check the displayed vocabulary separately. A word may teach a sound while using a different sense.

Inspect the actual Japanese drawing. Follow `story.occurrences` to the labels in `content/labels/`, the versioned groups in `data/structures.yaml` and their cited KanjiVG SVG. Look at position, size, orientation, overlaps and gaps. Count a split shape once and keep all its selectors. 林 has two trees. In 束 one tree continues through the middle.

With the corresponding **learner** SQLite, compare the visible cues and their neighbors, including reversed arrangements.

```sh
python -m scripts.audit_mnemonic_cues "$LEARNER_SQLITE" --neighbors 犬
```

Look for useful historical imagery in cited formation records or a verified early form, especially for pictographs. Ask what the original picture makes easier to see today. Some characters changed substantially. Leave uncertain connections out. Keep this background in the writer’s notes unless it earns a place in the scene.

## Find the smallest useful detail

* **Name what is missing.** If a reader asks “a drop of what?”, try answering with one noun. A familiar association, distinctive texture or sound can connect the cues without a plot.
* **Let the drawing help.** A verb like “peeks through” locates an object and gives it a role. Compare the mouth above the tree in 呆 with the mouth catching an apricot below it in 杏. Put a position in the prose when the reader needs it to tell two characters apart.
* **Give abstract targets something observable.** For 永 a drop hangs above water and the wait for the splash feels like eternity. The waiting earns its place. Avoid explaining the lesson again at the end.
* **Read it aloud.** Cut stage directions, gratuitous danger, decorative adjectives and punchlines. An odd image can work if the reader can picture it immediately. Prefer ordinary English to forcing label words into awkward grammar. When a cue itself makes a good line impossible, flag the label and its exact occurrence for separate review.

### Worked example · 犬

The [modern drawing](https://github.com/KanjiVG/kanjivg/blob/d95a97627fd9fe5b2c8d06ca81e38149609c0c1e/kanji/072ac.svg) gives 大 “big” and an upper-right 丶 “drop”. [CUHK’s 犬 entry](https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/search.php?word=%E7%8A%AC) describes early depictions of a dog in profile. For this memory aid, imagine a big dog facing right, muzzle high, with a droplet at its lip. The direction and drool are invented. Compare 太, where the dot sits between the legs.

> A big dog with a drop of drool.

“Drool” explains the drop and brings the dog to mind. The repeated sounds help. The short draft works alongside the drawing. The [approved card](../../../content/stories/en/story-en-u72ac.yaml) adds “on its upper lip” to keep the dot high even when the reader has to picture 犬 from memory. Adding a walk, a rainstorm or a reason for the dog to be big would introduce more to remember.

## Decide what to keep

Cover the target word. What comes to mind first? Read the line once, then point to the cues on the drawing. Try the closest confusing form. If the old wording works as well, keep it. Preserve a good clue even when a rewrite is shorter.

For a sample, record the source revision, population, exclusions and random seed. Draw distinct characters before judging quality. Give each a keep, rewrite or revisit decision and a short specific reason. Show original and proposed wording together. Keep proposals outside approved content until the user requests changes.

For edits, follow the [contribution rules](../../../CONTRIBUTING.md) and [review guide](../../../docs/mnemonic-review.md). Use original scenes. Preserve the target, locale and exact bindings unless separately justified. Fiction needs authorship and evidence for its target and cues. Keep factual origins and modern sound claims separately cited. Recheck vocabulary bindings and translation dependencies after a wording change. A different reviewer must check the exact new text and evidence before approval. Identify agent reviews accurately.
