# What survives when a shape changes?

Place two identical paper tetrahedra on a table. They have eight triangular faces between them. An octahedron also has eight. Could you dismantle the two and build the one? Would you have the same amount of space inside?

A speaker in Plato’s *Timaeus* proposes just such an exchange between fire and air. Before trying it, work through three different uses of geometry. A geometer must establish that a construction works. A ritual specialist needs a rule for laying out a prescribed space. An architect wants worshippers to fit through the entrance. The same diagram can serve different ends.

Use a compass, an unmarked straightedge and paper. Pencil points have width. An error of half a millimetre in a drawing and a false step in a proof are different problems.

## Two circles and an assumption

Draw a segment AB. Set the compass to AB and draw a circle centred at A, then one centred at B. Choose either crossing C. Join AC and BC. Since AC and AB are radii of the first circle and BC and BA are radii of the second, all three sides are equal.

Read John Casey’s 1885 third edition of [*The First Six Books of the Elements of Euclid*, I.1, solution, demonstration and examination questions](https://www.gutenberg.org/cache/epub/21076/pg21076-images.html). He asks where each postulate entered. Add one question of your own. Which one guaranteed that the circles crossed?

David Joyce’s [commentary following I.1, “Critiques of the proof”](https://mathcs.clarku.edu/~djoyce/java/elements/bookI/propI1.html) identifies that missing justification. A modern check makes the assumption visible. Put A at (0, 0), B at (1, 0) and work in the usual real coordinate plane. The two equations are `x² + y² = 1` and `(x − 1)² + y² = 1`. Subtraction gives `x = 1/2`, then `y = ±√3/2`. If both coordinates had to be rational, neither crossing would be available. The radii argument proves something about an intersection once it exists. The existence question asks more.

Now choose A as centre, leave the compass at AB and step that length along the first circle from B. Choose either direction for the first step. Then take the crossing ahead to avoid retracing your last step. Each step cuts off a 60° central angle because its two radii and chord make an equilateral triangle. Six steps complete a regular hexagon. Joining alternate vertices gives two equilateral triangles. This is one way a sixfold pattern can recur in different settings. Its presence alone cannot identify a maker, community or meaning. Compare [Euclid IV.15 and its corollary](https://mathcs.clarku.edu/~djoyce/java/elements/bookIV/propIV15.html).

## A pentagon one can draw and check

Try a different opening of the compass. This is a shortcut assembled from Euclidean results. [Euclid IV.11](https://mathcs.clarku.edu/~djoyce/java/elements/bookIV/propIV11.html) uses a different route through an isosceles triangle.

1. Draw a fresh circle with centre O and radius R. Draw a horizontal diameter AB and a perpendicular radius OT directed upwards. Bisect AO at M. For the auxiliary operations see [I.10](https://mathcs.clarku.edu/~djoyce/java/elements/bookI/propI10.html) and [I.11](https://mathcs.clarku.edu/~djoyce/java/elements/bookI/propI11.html).
2. With centre M and radius MT draw an arc to cut OB at H. Of the two crossings with the diameter line, use the one between O and B.
3. Set the compass to TH. Start at T and step this length around the original circle five times. Join successive marks to make the pentagon. If the last mark misses T, check the midpoint and the perpendicular before adjusting the final side.
4. Draw two crossing diagonals. Compare the longer part of a cut diagonal to one side. They should match. This is the prediction of [XIII.8](https://mathcs.clarku.edu/~djoyce/java/elements/bookXIII/propXIII8.html).

Why does TH work? The [right-triangle theorem, I.47](https://mathcs.clarku.edu/~djoyce/java/elements/bookI/propI47.html), gives `MT² = R² + (R/2)²`. Subtract MO from MH to get `OH = R(√5 − 1)/2`. Call this shorter length d. It satisfies `(R + d)/R = R/d`. The common ratio is φ, about 1.618. It compares the whole with the longer part and the longer part with the shorter, the relation Euclid calls [extreme and mean ratio, VI.30](https://mathcs.clarku.edu/~djoyce/java/elements/bookVI/propVI30.html).

The side of the inscribed hexagon is R. [XIII.9](https://mathcs.clarku.edu/~djoyce/java/elements/bookXIII/propXIII9.html) makes d the side of the inscribed decagon. [XIII.10](https://mathcs.clarku.edu/~djoyce/java/elements/bookXIII/propXIII10.html) says that the square of the pentagon’s side is the sum of the squares of those two lengths. Our right triangle TOH supplies exactly that sum. No decimal measurement entered the construction.

Here a ratio follows from the stated geometry. Finding a ratio close to φ after trying many pairs of measurements on a building raises a different question. Before measuring, write down which edges count, which points end them and what tolerance the instrument allows. Keep the failed comparisons. [How surprising is a match?](probability.md) explains why that last step matters.

## When geometry serves ritual

### A cord and a square

*Śulba* refers to a measuring cord. The Śulbasūtras accompany Vedic ritual texts and give directions for making ritual grounds and brick structures. Satyanad Kichenassamy gives a broad 800–400 BCE range for this group of texts. Treat that as a scholarly estimate for a tradition, with individual rules still difficult to date. See his [“Baudhāyana’s rule for the quadrature of the circle,” *Historia Mathematica* 33 (2006), 149–183, §§1–1.2](https://www.sciencedirect.com/science/article/pii/S0315086005000479), DOI 10.1016/j.hm.2005.05.001.

The [TITUS Sanskrit text of the *Baudhāyana Śulbasūtra*, section 2, sentences 9 and 12](https://titus.uni-frankfurt.de/texte/etcs/ind/aind/ved/yvs/baudhsbs/baudh002.htm) places two useful rules close together. This is a [preliminary electronic edition by Jost Gippert, 2001/2008, after Sen and Bag, 1983](https://titus.uni-frankfurt.de/texte/etcs/ind/aind/ved/yvs/baudhsbs/baudht.htm). Kichenassamy numbers the rules I.58 and I.61–62. Follow his text and translation in §1.2, then try both rules on a drawing. This is a study of the measurements. The religious use of a prepared site belongs to its practitioners.

- For a square of side one, stretch a cord from the centre to a corner. Swing that length towards the midpoint of the east side. It extends beyond the square. Add one third of this excess to the half-side to get the proposed circle radius. In modern notation, `r = 1/2 + (√2 − 1)/6`. The circle’s area is `πr² ≈ 1.01725`. The target was one. The circle exceeds it by about 1.73%.
- For the diagonal itself, increase the side by a third, then by a quarter of that third, less a thirty-fourth of that quarter. For a unit side, `1 + 1/3 + 1/12 − 1/408 = 577/408`. Squaring gives an exact check, `577² − 2 × 408² = 1`. A square built on this approximate diagonal has area greater than two by just `1/408²`. This second operation is much more accurate. Greater precision in the diagonal alone cannot repair the first rule’s choice of one third.

The final word *saviśeṣaḥ* matters. Vinod Mishra treats it as indicating approximation or further terms in [“Computing √N,” *Indian Journal of History of Science* 46.1 (2011), p. 50, §1.2](https://cahc.jainuniversity.ac.in/assets/ijhs/Vol46_1_4_VMishra.pdf#page=2). Kichenassamy, §§1.2 and 4.4, reads it as naming the increased measure with its extra part. Both readers can check the numerical excess. The calculation cannot settle what the ancient author meant by one word. Nor does our reduction to a common denominator tell us how a cord user devised the rule. Kichenassamy discusses precisely this historical problem in §§1.3–1.4.

### Six columns and an entrance

In the Roman architect Vitruvius, *symmetria* concerns the agreement of parts through a shared measure. In [*De architectura*, I.2.4 and III.1.1–4, Latin edited by Valentin Rose, second edition, 1899](https://www.gutenberg.org/cache/epub/51812/pg51812-images.html), look for *commodulatio*. In [*The Ten Books on Architecture*, trans. Morris Hicky Morgan, Harvard, 1914, same sections and preface](https://www.gutenberg.org/cache/epub/20239/pg20239-images.html), “symmetry” can suggest a mirror to a present-day reader. The passage itself compares the measures of a body’s parts to the whole. The preface identifies Rose’s text and explains how Albert A. Howard completed the translation from X.13. We have documentary evidence of one edition’s use in another.

Draw the preferred *eustyle* temple front described in III.3.3–7. Let one lower column diameter be four small squares of graph paper. Mark six columns of width four each, leaving four ordinary gaps of nine squares and a central gap of twelve. Ignore the projecting bases and substructure, as instructed. The total is `6 × 4 + 4 × 9 + 12 = 72` squares, exactly eighteen modules. Each column is nine and a half modules tall, or thirty-eight squares.

Why a wider central opening? Vitruvius discusses the approach of women coming to pray, the view of the doors and statues, circulation and the danger of making the span too wide. These are clues to what the design is for. A narrower centre could have kept perfect left-right reflection while making passage harder. The part-to-whole analogy and a practical constraint work together here. Neither requires φ.

## Five solids and the scope of the proof

For a convex regular polyhedron let every face be a regular polygon with p sides, with q meeting at every vertex. Both p and q are at least three. The face angle is `180° × (p − 2)/p`. At a convex corner the q angles must add up to less than 360°. Equality leaves the paper flat. This is the angle argument in the [remark following Euclid XIII.18](https://mathcs.clarku.edu/~djoyce/java/elements/bookXIII/propXIII18.html).

- With triangles, three, four or five fit. They give the tetrahedron, octahedron and icosahedron.
- With squares, only three fit. They give the cube.
- With pentagons, only three fit. They give the dodecahedron.
- Three regular hexagons already fill the plane. Larger regular polygons have even larger angles.

The angle test limits the possibilities. The actual constructions are in [Book XIII, propositions 13–17](https://mathcs.clarku.edu/~djoyce/java/elements/bookXIII/bookXIII.html). Count edges twice using `pF = 2E = qV`, then use Euler’s relation `V − E + F = 2` to check the counts. For instance five triangles at each vertex imply `V = 2E/5` and `F = 2E/3`. Substitution gives 30 edges, 12 vertices and 20 faces. See Oscar Levin, [*Discrete Mathematics*, third edition, §4.3, pp. 259–265](https://discrete.openmathbooks.org/pdfs/dmoi3-tablet.pdf#page=275).

Test the assumptions. Glue two identical tetrahedra base to base. The six exposed faces are all equilateral triangles. Three meet at each tip and four at each vertex of the seam. This triangular bipyramid fails the uniform vertex condition. Simply counting equal faces would have let it in.

### An exact duality

Mark the centres of a cube’s six faces. Join the centres of faces that share an edge. The result is an octahedron. To check, put the cube’s corners at all eight sign choices of (±1, ±1, ±1). The six centres lie one unit from the origin on the three axes. Every pair on different axes is √2 apart. Three faces around each original corner now give one equilateral triangle. Faces and vertices exchange roles. Each cube edge corresponds to exactly one octahedron edge. A vertex lying on a face becomes a face containing the corresponding vertex. This reversal of incidence is exact. That is what *dual* means here.

Every rotation preserving the cube carries those centres and joins into one another. There are six choices for the top face and four ways to orient it. Compare Thomas Judson, [*Abstract Algebra*, 2025, §5.2.1, proposition 5.2.8 and figure 5.2.10](https://judsonbooks.org/aata-files/aata-20250801.pdf#page=110). Felix Klein’s [Erlangen programme, 1872, §1](https://www.gutenberg.org/cache/epub/38033/pg38033-images.html) gives a more general question to ask of any such construction. Which properties persist under a specified group of transformations? A half-turn, a reflection and a doubling of the object’s dimensions need separate tests. Only the first two preserve all distances.

## What the *Timaeus* builds from the faces

Timaeus distinguishes an account of an eternal model from the more tentative account possible for a changing world. See Plato, [*Timaeus* 29b–d, trans. R. G. Bury, 1929](https://beta.perseus.tufts.edu/urn:cts:greekLit:tlg0059.tlg031.perseus-eng2:29/). That qualification leaves room for quite specific reasoning.

At [54a–e](https://beta.perseus.tufts.edu/urn:cts:greekLit:tlg0059.tlg031.perseus-eng2:54/) and [55a–e](https://beta.perseus.tufts.edu/urn:cts:greekLit:tlg0059.tlg031.perseus-eng2:55/), six scalene right triangles make an equilateral face. Four isosceles right triangles make a square face. Earth gets the stable cube. Fire gets the small, sharp pyramid or tetrahedron, air the octahedron and water the icosahedron. Fire, air and water can exchange constituents in a way earth cannot because their faces have a common stock of triangles. At [56a–e](https://beta.perseus.tufts.edu/urn:cts:greekLit:tlg0059.tlg031.perseus-eng2:56/) the visible mass is an aggregate of individually invisible bodies. The choice of shapes offers a physical explanation within this cosmology.

The fifth figure has a different job. At 55c [Benjamin Jowett’s translation](https://www.gutenberg.org/cache/epub/1572/pg1572-images.html) speaks of the “delineation” of the universe where Bury has “decoration.” Neither gives this figure a fifth material to exchange with the others. The identification with the dodecahedron is explained in Donald Zeyl and Barbara Sattler, [“Plato’s *Timaeus*,” §§4 and 8](https://plato.stanford.edu/entries/plato-timaeus/). Compare what the passage actually specifies with what a diagram of five labelled solids might tempt you to fill in.

### The two paper tetrahedra

At 56e two particles of fire can make one of air. For this check assume equal edge lengths a and ideal closed solids. Cut out eight equal equilateral triangles. Fold two sets of four into tetrahedra, then reuse the eight faces in two square-based caps joined at their rims. Leave the square between the caps open. You have used the same paper area throughout. In the dialogue’s smaller units the count is also unchanged, `2 × 4 × 6 = 8 × 6 = 48`.

For volume use the [corollary to Euclid XII.7](https://mathcs.clarku.edu/~djoyce/java/elements/bookXII/propXII7.html). A pyramid encloses one third of base area times perpendicular height.

- One tetrahedron has base area `√3 a²/4`. The distance from the centre of the base to a corner is `a/√3`, so the height is `a√(2/3)`. The volume is `√2 a³/12`.
- Each half of the octahedron has square base area `a²`. The centre-to-corner distance is `a/√2`, giving height `a/√2`. Together the halves enclose `√2 a³/3`.

The octahedron encloses twice the volume of the original pair. This is a modern test of what follows under our equal-edge assumption. Timaeus did not promise the conservation of enclosed volume here. Matching face counts alone cannot establish conservation of mass, the composition of actual water or a law of transformation in consciousness.

## Reading backwards in time

The Neoplatonist Proclus took the construction of Platonic figures to be Euclid’s goal. See [*Commentaries on the First Book of Euclid*, trans. Thomas Taylor, vol. I, “On the Origin of Geometry,” ch. IV, p. 101](https://www.gutenberg.org/cache/epub/74253/pg74253-images.html). The digital header says 1791. The title page reads 1792. The latter is the imprint used here.

Proclus lived in 412–485 CE. He writes many centuries after Plato and Euclid, whom he places after Plato’s circle. His passage is direct evidence for a Platonist way of reading the *Elements*. Treat his claim about Euclid’s intentions as a later interpretation. See Christoph Helmig and Carlos Steel, [“Proclus,” §§1–2](https://plato.stanford.edu/entries/proclus/), and J. J. O’Connor and E. F. Robertson, [“Euclid,” biography, opening discussion of Proclus](https://mathshistory.st-andrews.ac.uk/Biographies/Euclid/). Nothing in the resemblance between the Indian cord rules and the Greek constructions establishes a channel of transmission. A dated translation or an explicit citation would be stronger evidence.

For a final observation, draw a temple front twice. Preserve its mirror symmetry but change the gap widths. Then preserve its proportions but double every dimension. Ask which change a worshipper would notice, which a geometer would detect and what evidence could show an architect’s intention. Continue with [Leonardo’s two centres](microcosm.md), [scale and emergence](scale.md) or [Newton’s Moon experiment](newton.md).

Euclid links use David Joyce’s [Clark University edition, with notes on its use of T. L. Heath’s English text](https://mathcs.clarku.edu/~djoyce/java/elements/aboutText.html). Links and cited passages checked 1 January 2027.
