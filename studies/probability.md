# How surprising is a match?

Draw a regular hexagon. Number its corners clockwise from 1 to 6 and colour them dark, light, light, dark, light, light. Turn the paper halfway round. The colours return to the same places. Now imagine finding those six marks on a fragment of pavement. How much have you learned about the person who laid it?

You can settle the symmetry question by looking. To say how surprising it is, you need to say what else might have happened. To infer a maker’s intention, you need a further account of how the marks got there.

## A word, a pyramid and a length of cord

Laplace imagines letters arranged on a table to spell *Constantinople*. Under a suitably random arrangement that exact order is as unlikely as any particular jumble. Yet a reader who knows the name has good reason to suspect that someone arranged the letters. A writer has a use for this particular sequence. Language supplies evidence about which arrangements a person might choose.

Read Pierre Simon Laplace, [*A Philosophical Essay on Probabilities*, chapter III, sixth principle, pp. 15–17](https://www.gutenberg.org/cache/epub/58881/pg58881-images.html), translated by F. W. Truscott and F. L. Emory from the sixth French edition, Wiley, 1902. Look first at his account of causes with unequal initial probabilities. Then read the paragraph on symmetry. Does the mere appearance of regularity always suffice to make the regular cause more likely? His own equation in words gives us a way to test that inference.

John Venn opens a similar question from the other end. A stretch of the digits of π stripped of its familiar beginning could pass for a chance sequence even though a rule fixed every digit. The look of a series and its mode of production can come apart in either direction. This observation about recognition establishes no theorem about how frequently digits occur in π. See [*The Logic of Chance*, third edition, Macmillan, 1888, chapter X, §§11–13, pp. 247–251](https://www.gutenberg.org/cache/epub/57359/pg57359-images.html).

In [§§15–17, pp. 251–255](https://www.gutenberg.org/cache/epub/57359/pg57359-images.html), Venn examines Piazzi Smyth’s claim about the Great Pyramid. In notes 4 and 5 he names the third edition of Smyth’s book (1877), distinguishes Smyth’s argument for divine design from his own question about human agency and credits a proposed construction to J. G. Jackson. The reference leads to Jackson’s [letter in *Nature* 17, 24 January 1878, pp. 243–244](https://www.nature.com/articles/017243b0), DOI 10.1038/017243b0. Here we can trace the path of an idea from one text to another.

Try Jackson’s method on an ideal square pyramid with height h. Trace a circle of radius h with a cord. Lay a second cord around the circumference and stretch that loop around four pegs into a square. Each side is now `πh/2`. The base perimeter divided by twice the height is exactly π. A builder following this procedure could realize the ratio without ever calculating it.

That is a proposed method in a nineteenth-century argument. It gives us no record of an Egyptian building crew using it. Venn asks about the range of sensible heights, the survey’s precision, the other ratios observers might have accepted, and the ratios a builder could plausibly have known. He still leans towards a meaningful match **if** the claimed precision holds. He offers no numerical odds for the builder’s purpose. Retain both the conditional judgment and its limits.

Now suppose that a builder chose a side of 11 units and a height of 7. Then `perimeter / (2 × height) = 22/7`. The relative difference from π is about 0.0402%. A survey with uncertainty of 0.1% in the resulting ratio cannot reliably distinguish those targets from that ratio alone. These invented dimensions demonstrate the ambiguity. They are not survey data.

## A drawing for which we know the alternatives

Use the [compass construction for a regular hexagon](geometry.md). Keep the corners numbered, including after you colour them. Toss a fair coin independently at each corner. Heads means dark, tails light. There are `2⁶ = 64` equally likely assignments. We count a pattern starting at corner 1 separately from a different sequence starting there. Counting unmarked necklaces up to rotation would answer another question.

Write one of the following predictions down before tossing.

- The colours will be exactly dark, light, light, dark, light, light. Only one assignment works. Its probability is `1/64`.
- The pattern will survive a half-turn. Opposite corners must agree. Choose the first three freely, then copy them in order. Eight assignments work, giving `8/64 = 1/8`.
- The pattern will survive some rotation short of a full turn, chosen from 60°, 120°, 180°, 240° or 300°. Now ten assignments work. Their probability is `10/64 = 5/32`.

Here is the count for the third prediction. A 120° turn cycles corners 1, 3 and 5 among themselves and likewise 2, 4 and 6. Choose one colour for each triple. This gives four assignments. The inverse turn of 240° works on exactly the same four. A 60° or 300° turn forces all six corners to agree. Both constant patterns have already been counted, both among the four and among the eight half-turn matches. They are the only overlap because a half-turn swaps the two triples. Thus `8 + 4 − 2 = 10`. We allowed uniform colour and left out reflections. Change either condition and check the count again.

For the group of motions see Thomas W. Judson, [*Abstract Algebra*, 2025 edition, §5.2, theorems 5.2.2–3, pp. 93–94](https://judsonbooks.org/aata-files/aata-20250801.pdf#page=106). For intersecting events and independent trials see David Diez, Mine Çetinkaya-Rundel and Christopher D. Barr, [*OpenIntro Statistics*, fourth edition, updated 12 August 2019, §§3.1.4 and 3.1.7, pp. 85–86 and 89–91](https://www.openintro.org/go/?id=os4_tablet#page=85). The six-corner experiment and counts here are applications of those rules.

### What did the observer get to choose?

Make twenty independent hexagons by the same process. The probability that one specified hexagon has no rotational match is `1 − 5/32 = 27/32`. For all twenty to miss, multiply that probability twenty times. The chance of at least one match is therefore `1 − (27/32)²⁰ ≈ 96.66%`.

A visitor who sees only the most striking of the twenty might reasonably want to know where the other nineteen went. A historian should also ask whether the twenty panels were independent. A workshop reusing a single template could make twenty copies of one drawing. In that case twenty panels give just one opportunity, and the chance of any rotational match stays at 5/32 under this model.

## The same condition twice

George Boole gives an unusual safeguard against double counting. In [*An Investigation of the Laws of Thought*, chapter II, §9, equation (2), p. 22, Gutenberg transcription](https://www.gutenberg.org/files/15114/15114-pdf.pdf#page=30), his multiplication of class symbols selects things belonging to both classes. Select all drawings that survive a half-turn. Apply the same selection to that pile. The same eight remain. In this algebra `x² = x`.

A probability of 1/8 behaves differently from a class symbol. Testing the same undisturbed drawing twice leaves the chance of two affirmative answers at 1/8. Testing two fresh independent drawings gives `(1/8)² = 1/64`. The product in Boole’s equation and the product of independent probabilities have different meanings.

Boole also warns against cancelling a common factor in [chapter II, §14, p. 26](https://www.gutenberg.org/files/15114/15114-pdf.pdf#page=34). Let X be the eight half-turn drawings, Y the ten drawings with any rotational symmetry and Z the two single-colour ones. Intersect X and Y separately with Z. Both answers are Z, so `ZX = ZY`. Yet `X ≠ Y`. The alternating pattern dark, light, dark, light, dark, light belongs to Y alone of those two. If a collection admitted only single-colour tiles, their perfect agreement would hide a real difference between the rules.

## Did the maker use a stencil?

Suppose, for one exercise, a workshop has exactly two procedures. It can toss six independent fair coins as above, or toss three and repeat the first half with a stencil. The latter guarantees a half-turn match. A match does not entail stencil use. One perfectly possible counterexample is that six independent tosses happened to repeat their first three. For this test of a logical consequence, see P. D. Magnus, Tim Button and collaborators, [*forall x Calgary*, revised by Aaron Thomas-Bolduc and Richard Zach, Fall 2021+ edition, §2.2, pp. 8–10](https://forallx.openlogicproject.org/forallxyyc-f21.pdf#page=18).

Yet a half-turn match is evidence. It is eight times as probable under the stencil procedure as under the six-coin one. Start with a hypothetical workshop where one drawing in ten uses the stencil. Think in batches of eighty.

- Expect eight stencil drawings. All eight match.
- Expect seventy-two other drawings. On average nine of these match.
- Among matching drawings the conditional probability of stencil use is `8/(8 + 9) = 8/17`, just under half.

These are expected frequencies. For an exact calculation, let s be the chance of stencil use before seeing the drawing. The fraction of all drawings made with the stencil and matching is s. The fraction matching by either route is `s + (1 − s)/8`. Divide the first by the second. With `s = 1/100` the answer drops to `8/107`, about 7.5%. See [*OpenIntro Statistics*, §3.2.8, pp. 104–107, especially the formula on p. 106](https://www.openintro.org/go/?id=os4_tablet#page=104).

This is where Venn’s insistence on evidence about the prevalence of each procedure matters. Laplace gives the weighting rule. Venn asks where a reader would obtain the weights. Neither our 10% nor our 1% is an estimate for an actual workshop.

Change the materials as well. If each independent mark has an 80% chance of being dark, an opposite pair agrees with probability `0.8² + 0.2² = 0.68`. All three pairs agree with probability `0.68³ = 0.314432`. Even our eightfold comparison depended on how the alternative was specified.

## An observation to keep

1. Choose one object that bears repeated decoration. Sketch the whole object, including damaged and irregular parts. Mark where the numbered positions would be **before** testing a symmetry.
2. Write down one pattern you expect and the tolerance you allow. Record any extra patterns you notice afterwards as questions for a second object.
3. Imagine two processes capable of producing the same marks. What would distinguish them? Look for setting-out lines, repeated flaws, a dated workshop description or instructions for use. A flaw recurring at the same place in many copies may tell you more about a template than the intended pattern does.
4. In a separate paragraph, record what the repetition does to your attention. If the object belongs to a living practice, ask how its practitioners describe it before assigning a meaning.

A reusable stencil and a religious intention can coexist. They answer different questions. A coin model cannot estimate the value of a prayer. For a prediction that can be checked against measurements made outside the diagram, continue to [Newton’s Moon experiment](newton.md).

Links and cited passages checked 1 January 2027.
