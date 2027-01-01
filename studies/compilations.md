# Who translated this dream?

Open the title page of [Sigmund Freud, *Dream Psychology: Psychoanalysis for Beginners*](https://www.gutenberg.org/ebooks/15489). The James A. McCann Company published this New York printing in 1920. André Tridon wrote the introduction. The title page names one translator, M. D. Eder. Imagine you are writing a footnote about Freud’s model of the mind. Can you attribute the English vocabulary of chapter IV to Eder?

Two other books in this library let us test that attribution. Set them side by side.

- [*On Dreams*](https://www.gutenberg.org/ebooks/75333) translates *Über den Traum*. The title page credits Eder, specifies the second German edition and names W. Leslie Mackenzie as the writer of the introduction. Gutenberg dates this Rebman printing to 1914.
- [*The Interpretation of Dreams*](https://www.gutenberg.org/ebooks/66048) translates *Die Traumdeutung*. A. A. Brill worked from the third edition. This copy carries the Macmillan imprint, New York, 1913.

A short book on dreams can cover the same ground as a long one. A translator may reuse a phrase. What pattern would make a reader suspect that an editor had actually joined two English texts?

## A promise to return

Search for **prescientific days**. The first paragraph of chapter I in McCann agrees with Eder’s §I. Chapter II starts with a **transformation of scene**, just where Eder opens §IV. The headings have changed and several sections have been brought together. So far, the wording supports the title page.

Now begin [McCann, chapter IV, “Dream Analysis”](https://www.gutenberg.org/cache/epub/15489/pg15489-images.html#page_078). The speaker cautiously suggests that interpretation might teach us something about the structure of the mind. In the next sentence he declines to pursue this promising line and proposes a return to an earlier problem. Read those sentences aloud. Why does a chapter open by turning back?

Search **Perhaps we shall now begin** in [Brill, chapter IV, “Distortion in Dreams”](https://www.gutenberg.org/cache/epub/66048/pg66048-images.html#rAH). The paragraph occurs well inside the chapter, just after the marker for note AH in this transcription. Go back one paragraph further. Freud has just compared his dream of extraordinary tenderness for his friend R. with a ruler giving an unpopular official a conspicuous honour precisely when the public is demanding a dismissal. The show of affection can serve an interest quite different from the interest it seems to express.

The reader of Brill has a particular example in mind when Freud asks how a distressing dream might fulfil a wish. One tendency could achieve a satisfaction that another would find disagreeable. That reasoning takes us from the tender gesture to a dispute over the interpretation of unpleasant dreams. McCann preserves the return to the problem and drops the ruler and his official at the join. A concrete reason for the turn has disappeared.

## What happens to a term?

Look back at the passage on censorship in [McCann III, p. 64](https://www.gutenberg.org/cache/epub/15489/pg15489-images.html#page_064) and [Eder X, “Why the Dream Disguises the Desires—The Censorship”, p. 88](https://www.gutenberg.org/cache/epub/75333/pg75333-images.html#Page_88). Both distinguish *two procedures* of thought. One has access to consciousness, and the products of the other must pass through it. Soon after the opening of McCann IV on p. 78 the text asks us to keep in mind the *two psychic instances*. This is Brill’s expression at [the corresponding place in chapter IV, p. 122](https://www.gutenberg.org/cache/epub/66048/pg66048-images.html#Page_122).

A reader could take the change from a word for doing something to one suggesting a pair of agents as evidence that Freud had just advanced his model. The sequence in this volume cannot establish that. The first task would be to compare the German terms in the two works, in the editions used by the translators. Even a genuine lexical difference there could arise from the different purposes of a short exposition and an extended argument. A question about Freud’s theory has turned into a question about which texts we are comparing.

Make a second check some distance from the join. McCann VIII opens with **In venturing to attempt**. In Brill that paragraph begins chapter VII, subsection (e), on primary and secondary processes and regression. A chapter number without a title and edition would send the reader of Brill to the literary index.

## How widespread is the change?

The following counts can be reproduced with the three Gutenberg EPUBs. They check whether we happened to pick unusually similar paragraphs.

1. Extract the text of each XHTML body in spine order as in Thoth’s `build.epub`. Count files from one, including the cover. For each comparison book join the bodies with spaces and stop before the Gutenberg end marker.
2. Convert the text to lowercase and take each run of letters `a` through `z` as a word. Take words 1–12, then 2–13, then 3–14, continuing to the end. In each book keep a single copy of every distinct sequence.
3. Treat each of the following McCann files separately. Count how many of its distinct twelve-word sequences also occur anywhere in Eder and how many in Brill. Look for a change of direction across the chapter boundary.

- File 3, chapters II–III, gives **11,777** sequences. Eder has **10,698** of them and Brill has **10**.
- File 4, chapters IV–V, gives **12,312**. Eder has **0** and Brill has **10,925**.
- File 5, continuing V through VII, gives **11,924**. Eder has **0** and Brill has **10,702**.
- File 6, chapters VIII–IX, gives **11,343**. Eder has **0** and Brill has **10,711**.

Adjacent sequences share eleven words. A single altered word can break twelve matches, and a single borrowed paragraph can generate hundreds. These are descriptive counts of repeated wording. They cannot be treated as independent observations or as percentages of pages copied. Nor can the figures identify a particular printing used by the compiler. A reprint with identical wording would give the same result. The chapter openings provide a more durable check when digital file boundaries move.

Michael Edmonds independently describes the combination of the two translations in his [*Checklist of U.S. Printings of Freud’s Books before the Standard Edition*, entry for *Dream Psychology*, 1920](https://michael-edmonds.com/u-s-editions-of-freuds-books-first-published-before-1925/). His distinction between the 1920 and 1921 title pages also explains why two people handling different copies could disagree about whether the book credits Eder.

## Writing the footnote

For the ruler and his official, cite Brill, chapter IV, paragraph ending with note AH. For what a beginner could have read in this particular book, cite McCann, chapter IV, first two paragraphs, and identify the parallel in Brill. To defend or criticize the psychological explanation, ask what would count against it independently of the way the dream is retold. A repeated string of words is excellent evidence for a textual relationship. It supplies no independent observation of a mechanism of the mind.

Try the same discipline on [Jung’s moth](jung.md), where an earlier phrase may have returned without conscious recollection. Then compare the evidence available to an experimenter who [controls what the reader sees](memory.md).

## Copies checked

The texts were compared on 1 January 2027. The SHA-256 digests identify the exact EPUBs used. Different generated covers or metadata can change a digest without altering the passage.

- McCann, Gutenberg 15489, `1ec8aac509a9d2ead50ecfe8932e23c06ce8706bc89b6cf592a8d0f43751fd0c`
- Eder, Gutenberg 75333, `a2793ef6f80ea06d1e71a252811c49c0b98621b017f99a0cff03118d4571a1c5`
- Brill, Gutenberg 66048, `5dadf6d78ecf43a65617fe473034df0b8219f881f191ec73f50cda643003e282`
