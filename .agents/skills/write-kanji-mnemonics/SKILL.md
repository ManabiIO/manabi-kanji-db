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
python -m scripts.audit_mnemonic_cues "$LEARNER_SQLITE" --neighbors 犬 --context
```

Look for useful historical imagery in cited formation records or a verified early form, especially for pictographs. Ask what the original picture makes easier to see today. Some characters changed substantially. Leave uncertain connections out. Keep this background in the writer’s notes unless it earns a place in the scene.

## Read the card as the learner sees it

Put the drawing, component names, meaning, example and any picture or origin note next to the line. In learner records check `takeaway` and `wholeCharacterLessons` as well as `history`. Verify what is actually present. The drawing shows where the parts sit. An adjacent lesson may already tell the reader what an early form depicted. Use those details to choose the image. The mnemonic can spend its few words on the connection the reader still needs.

Read the line aloud and try cutting its last phrase. Does the reader lose a useful association, a sound, or a way to distinguish a likely mix-up? If the same image still comes to mind from the card and ordinary experience, stop at the earlier word. Try the same test on opening scene-setting, adjective pairs, and explanations after a good punchline. Keep a detail that changes the answer. In 未 and 末 the relative lengths of the branches matter. In 永 the wait for a splash gives the drop a sense of eternity.

Then read the shorter version with the answer covered. What might the reader wonder about now?

* **Can I supply that myself?** In 卯 the rabbit stamps a seal. The paw comes to mind on its own.
* **Why did that happen?** In 逡 the nails groan underfoot. Without the sound the reader has to invent a reason to hesitate.
* **Which one?** Compare neighboring cards and the example word again. The old dragon in 瀧 and the young one in 滝 help separate two forms of “waterfall”. In 旦 the New Year’s Day setting ties dawn to 元旦.

## Find the smallest useful detail

* **Name what is missing.** If a reader asks “a drop of what?”, try answering with one noun. A familiar association, distinctive texture or sound can connect the cues without a plot.
* **Let the drawing help.** A verb like “peeks through” locates an object and gives it a role. Compare the mouth above the tree in 呆 with the mouth catching an apricot below it in 杏. Put a position in the prose when the reader needs it to tell two characters apart.
* **Give abstract targets something observable.** Let a tremor show fear or a kept promise show trust. Leave room for the reader to make the connection.
* **Read it aloud.** Cut stage directions, gratuitous danger, decorative adjectives and punchlines. An odd image can work if the reader can picture it immediately. Prefer ordinary English to forcing label words into awkward grammar. When a cue itself makes a good line impossible, flag the label and its exact occurrence for separate review.

### Worked example · 犬

The [drawing](https://github.com/KanjiVG/kanjivg/blob/d95a97627fd9fe5b2c8d06ca81e38149609c0c1e/kanji/072ac.svg) shows 大 “big” and an upper-right 丶 “drop”. The [picture lesson](https://en.wiktionary.org/w/index.php?title=%E7%8A%AC&oldid=94100401#Glyph_origin) already describes a dog seen from the side. A reader who sees a big dog and a drop might still wonder what the drop is.

> A big dog with a drop of drool.

“Drool” answers that question and ends the line on a sound that echoes “dog” and “drop”. Try adding “on its upper lip”. You already pictured the mouth. The drawing supplies the location. Now you have to decide which lip, and the sentence lands on “lip”. Cut the phrase. The drool is an invention for recall. Keep it out of the origin note.

Compare 太. Thick paint caught between bristles gives the same two shapes a different use. Check both drawings and their exact bindings even when the prose can leave the position implicit.

## When the component name gets in the way

Try removing the name from the scene. If all that disappears is a word like “moreover”, reconsider the cue before adding plot. A dictionary meaning can be correct for a standalone character and give a reader nothing to point to in this drawing.

1. Look at the Japanese strokes together. In 祖 the two sides, crossbars and broad foot of 且 suggest a shelf. “My ancestor’s portrait rests on a shelf beside the altar.” The shelf now holds something.
2. Try one level deeper. In 鰭, 耆 contains 老 and 日. “The old man spots a fish. Its fin glints in the sun.” The glint picks out the fin. Verify that the child groups cover the intended strokes exactly once. Keep the parent out of the story bindings when using its children.
3. Check every affected card, including those outside your sample. Follow the [nickname evidence rules](../../../docs/mnemonic-review.md#naming-a-shape-for-a-story). Keep the nickname local to the drawings reviewed. Leave the standalone meaning and historical roles alone. Before introducing a new name, search the whole story collection for the phrase. In 瓢 the ballot box already belongs to a story about 票 and 瓜. Reusing “ballot box” for 尚 in 党 would point readers to a different shape.

## Check what the word actually names

A compound can make a usage note concrete. In 桔, “used in plant names” leaves the reader looking for a plant. The tag on a bellflower can supply the name *kikyō* (桔梗). Keep the tree nearby as a separate cue. Check the whole word and its reading before using it. A flower named in a compound need not grow on the tree in the drawing.

Check place names with the same care. In 湘, the train name 湘南電車 illustrates ショウ. It cannot decide which river the story should name. Check the Japanese headword, pin the exact target sense, and cite the extra evidence for the choice. Try covering just the proper name. Does the rest of the line still show the reader what kind of thing to remember?

## Decide what to keep

Cover the target word. What comes to mind first? Read the line once, then point to the cues on the drawing. Try the closest confusing form. If the old wording works as well, keep it. Preserve a good clue even when a rewrite is shorter.

For a sample, record the source revision, population, exclusions and random seed. Draw distinct characters before judging quality. Give each a keep, rewrite or revisit decision and a short specific reason. Show original and proposed wording together. Keep proposals outside approved content until the user requests changes.

For edits, follow the [contribution rules](../../../CONTRIBUTING.md) and [review guide](../../../docs/mnemonic-review.md). Use original scenes. Preserve the target, locale and exact bindings unless separately justified. Fiction needs authorship and evidence for its target and cues. Keep factual origins and modern sound claims separately cited. Recheck vocabulary bindings and translation dependencies after a wording change. A different reviewer must check the exact new text and evidence before approval. Identify agent reviews accurately.
