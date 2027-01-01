# Where should the missing joint go?

Imagine a drawing of an ox’s foot beside one of a giraffe’s. Both have been made ten centimetres high. A drop of ink hides the level of a joint on the giraffe. You have a ruler, the other joints and a proposal from D’Arcy Thompson. Can you put the missing joint back?

Suppose a curve passes through every joint in the drawing. Would you trust it more if the person who drew the curve had never seen the missing joint?

## A change of ruler

Thompson takes a difficulty seriously. Even a leaf can defeat an attempt to write down an equation for its outline. Yet the **difference** between two elaborate outlines may be quite simple. Draw the first on squared paper. Narrow every square by the same fraction, carrying each piece of the drawing along with its square. A new outline appears without anyone having to find an equation for the old one. See [D’Arcy Wentworth Thompson, *On Growth and Form*, Cambridge, 1917, ch. XVII, pp. 723–726](https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#p723).

Try [figure 354, pp. 729–730](https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#fig354). The object is a single long bone of the forefoot, the metacarpal or cannon bone. Thompson draws the ox’s bone at A. With length held fixed, he gets an approximation to the sheep’s at B by multiplying every horizontal coordinate by two thirds. For the giraffe at C he uses one third.

For the giraffe the rule takes `(x, y)` to `(x/3, y)`. A square becomes a rectangle of the same height and a third the width. The rule acts on the picture. Simply measuring the original picture in different units would leave its shape alone. A dot halfway between two others stays halfway between them. The area in the drawing falls to one third. Ask how wide the actual giraffe bone is in centimetres. To recover that number we would need the scale discarded when we made the bones equally long.

Now change the standard. Make each **whole foot** the same length. Extending the earlier width change alone to the whole foot would leave every joint at its old height. Thompson immediately notices the trouble. The separate bones occupy different fractions of the total. He gives a short list of corresponding heights and admits how hard it is to identify matching points along the uninterrupted shaft of a bone. Look at [figure 362 and the table across pp. 738–740](https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#fig362). Each row starts at 0 and ends at 100. On our drawings one unit is a millimetre.

## Cover column b

In figure 362 read upwards from the bottom. Look for a, b and c on the ox and the same letters with little strokes on the other drawings. Level c lies at the lower end of the long cannon bone. Keep the middle one hidden on two of your drawings. These are his numbers with the two answers withheld.

- Ox — 0, 18, 27, 42, 100
- Sheep — 0, 10, ?, 36, 100
- Giraffe — 0, 5, ?, 24, 100

First try stretching the whole drawing uniformly along its length. A rule of the form `new height = m × old height + q` that sends 0 to 0 must have `q = 0`. Sending 100 to 100 then forces `m = 1`. The rule already fails at a. Any single straight line through both endpoints has this problem.

Try a rule that lets the stretch vary from one region to another. Within the interval from a to c, keep the fraction of the way travelled the same. The hidden joint is `(27 − 18)/(42 − 18) = 3/8` of the way along that interval in the ox.

- Sheep — `10 + (3/8) × (36 − 10) = 19.75`.
- Giraffe — `5 + (3/8) × (24 − 5) = 12.125`.

Uncover [column b on p. 739](https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#p739). The printed values are **19 and 10**. We overshot by 0.75 and 2.125 units. The second miss is only about two per cent of the entire picture. It is also more than two fifths of the five-unit gap between a and b in the giraffe. Which denominator would matter to someone trying to locate that particular joint?

The decimals record the arithmetic. The table reports neither measurement uncertainty nor variation among individuals. This exercise tests our interpolation against Thompson’s reported positions. He proposed no such straight-line rule for the interval.

### What happens between the marks?

Now pin down all five pairs and join successive points by straight lines. Every joint lands exactly. In the last interval the ox’s 42 and 100 correspond to 24 and 100 in the giraffe. Our line sends the halfway point, 71, to 62.

Make a second map by sending 71 to 70 and drawing two straight pieces through the new point. Both maps preserve order. Both hit every recorded mark. They put this one interior point **eight millimetres apart**. What anatomical feature would let you decide between them?

[Figure 363, p. 740](https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#fig363) shows three paths between the same corners. Trace the ox’s diagonal with a finger, then find where the other curves pull furthest away. In his account of the sheep Thompson sees an even curve and suspects a simple equation. That is a proposal worth pursuing. The very place where our two maps part company is where he said he lacked landmarks. A preference for smoothness can help us choose a line. It cannot supply a missing observation.

## Does the bone grow faster after birth?

The distance from c to the top in figure 362 occupies 58 of the ox’s hundred units, 64 of the sheep’s and 76 of the giraffe’s. Does the giraffe achieve its distinctive proportions by especially fast lengthening of that bone **after birth**? The three drawings contain no clock.

Sybrand van Sittert, John Skinner and Graham Mitchell explicitly cite Thompson and ask how giraffe limbs grow. They expected the exponents for limb length against body mass to be higher after birth than before. They compared animals of different sizes in a Zimbabwean conservancy. Their sample was cross-sectional. They compared different animals at different stages of life. See [“Scaling of the appendicular skeleton of the giraffe,” *Journal of Morphology* 276 (2015), 503–516](https://doi.org/10.1002/jmor.20358), [University of Pretoria manuscript, pp. 4–6, 8–9](https://repository.up.ac.za/bitstream/2263/45223/1/VanSittert_Scaling_2015.pdf#page=4).

Their model relates bone length L to body mass M by `L = k M^b`. The letter b here denotes an exponent. Each group gets its own constants. Doubling mass within a group multiplies fitted length by `2^b`. Read the **metacarpus** rows in [table 2, manuscript p. 12, and the test across pp. 13–14](https://repository.up.ac.za/bitstream/2263/45223/1/VanSittert_Scaling_2015.pdf#page=12).

- Before birth, the exponent was 0.390 in 10 specimens, with a 95% confidence interval from 0.337 to 0.451. Doubling mass gives a length factor of about 1.31.
- After birth, it was 0.300 in 36 specimens, with a 95% confidence interval from 0.271 to 0.333. The factor is about 1.23.

The order reverses their expectation for this bone. The authors report `p = 0.004` for the comparison of slopes. Both slopes are positive. Neither gives millimetres per day. The study compares one species at different stages using body mass, while Thompson compared different species using the length of the foot. Even the most accurate tracing of his figures would leave that new question open.

## Can the grid predict the crab’s spines?

Read down the **left column** of [Thompson’s figure 369, pp. 744–745](https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#fig369). Each drawing shows the upper shell, or carapace. In 1, *Geryon*, a spine sticks out on either side, beyond the rectangular frame. In 2, *Corystes*, the frame narrows. In 3, *Scyramathia*, the lines fan out towards the front. Look at the long pair of points there. Can you identify the two places on the first outline that ought to become those tips?

Thompson thinks even the spines around the edge can sometimes be brought into correspondence. He also allows them to vary independently. Which qualification will this particular pair need?

Gerhard Scholtz, David Knötel and Daniel Baum tried the calculation in both directions. Their letters a, b and c correspond to Thompson’s 1, 2 and 3. They sampled points on the drawn grids. For each pair of grids, a mathematical rule called a thin-plate spline carried the sampled points to their partners and interpolated between them. The remaining outline gave them something to check. See [their critical evaluation of Thompson’s Cartesian transformations, *Zoomorphology* 139 (2020), pp. 295–298, figures 1 and 3](https://link.springer.com/content/pdf/10.1007/s00435-020-00494-1.pdf#page=3).

In [figure 3, left pair of columns, first two rows](https://link.springer.com/content/pdf/10.1007/s00435-020-00494-1.pdf#page=6), blue shows the transformed drawing and red the target. Going from a to b works quite well. In a to c the blue outline spreads across the front where the red one draws together into two long spines. A resemblance between the grids has failed to locate conspicuous parts of the animal.

### Fitting the outline directly

Now allow the rule itself to change until the filled shapes agree as closely as possible. For this test look at their second set of images. The team scanned actual shells and projected them onto a plane. Thompson had named genera, so some choices of species were approximations. The researchers used eight landmarks, including the outer edges of the eye sockets, to help guide the fit. Compare [their methods and figure 2, pp. 295–297](https://doi.org/10.1007/s00435-020-00494-1) with [figures 7–9, pp. 302–304](https://link.springer.com/content/pdf/10.1007/s00435-020-00494-1.pdf#page=10).

- Look at a to c in figure 7. Almost the whole overlay is black, meaning agreement. In the enlarged detail the authors point out intersecting grid lines. They allowed a flexible fit with control points spaced 32 pixels apart.
- With the spacing increased to 320 pixels in figure 8 the grid behaves more regularly and some details at the edge are lost.
- In figure 9 the researchers fit just the eight landmarks. Look again at a to c. The two red tips at the front belong to the target alone.

Why worry about crossings? Vertical and horizontal lines already meet on squared paper. The warning sign would be **two lines that started disjoint meeting**. A single destination would then have two points of origin. A map with that property cannot give every point on the sheet a unique way back. That matters if the sheet is meant to track the same material points throughout. In a view from above, two actual points at different depths might project to the same spot. The flat drawing alone cannot resolve their paths.

## What would count as a cause?

E. S. Russell wrote a year before Thompson’s book appeared. His history of animal form poses a related problem. In his account of Cuvier, could one deduce the habit of chewing the cud from a divided hoof? Even a reliable association learned by looking at many animals would leave us asking how foot and digestion are connected. Read this as a historical question about the grounds of inference. [Russell, *Form and Function*, London, John Murray, 1916, ch. III, between notes 49 and 50](https://www.gutenberg.org/cache/epub/20426/pg20426-images.html#FNanchor_49).

Russell declares his own preference in the [preface](https://www.gutenberg.org/cache/epub/20426/pg20426-images.html). He wants to understand living creatures as purposeful agents and acknowledges that he offers no philosophical defence there.

His account of Wilhelm Roux makes a useful distinction. A muscle changes shape as it contracts and can return to its former length when it relaxes. A different question is what maintains an organ’s structure over a lifetime. Even a blood vessel that seems fully formed may depend on continued activity to preserve its wall. Russell praises Roux for asking what tissues do. He also tells us that Roux sought a mechanistic account in metabolism and natural selection. The two can agree on the importance of activity while disagreeing about what ultimately explains it. See [ch. XVIII, the muscle before note 486 and Russell’s assessment of Roux between notes 487 and 488](https://www.gutenberg.org/cache/epub/20426/pg20426-images.html#FNanchor_487).

Return to [Thompson, pp. 724–726](https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#p724). He hoped a simple transformation would make it relatively easy to propose the strength and direction of a force. Suppose two drawings at full size show the same spring at rest and then held one centimetre longer. For an ideal linear spring the pulling force equals the stiffness times the extension. A stiffness of one newton per centimetre gives a force of one newton. With ten times the stiffness, the same drawings would imply ten times the force. See [Peter G. Steeneken, *Introductory Dynamics*, TU Delft, ed. 1.1 (2025), §6.13.9, p. 123, eq. 6.39](https://books.open.tudelft.nl/home/catalog/download/170/302/547#page=124).

The feet pose a deeper difficulty. An ox’s foot was never an earlier state of a giraffe’s. To argue that a particular load shaped the growing bone, what would you want to know about the timing of the load and the response of the tissue?

In his [epilogue, pp. 778–779](https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#p779), Thompson moves from mathematical beauty to Milton’s compasses and the image of the heavens measured by a span. Sit for a moment with the pleasure of recognising an order. Then mark the point where the drawing least obeys it. Could attending to that one awkward detail also be a form of respect for the animal?

Continue with [a construction you can prove](geometry.md), [what changes with the size of a body](scale.md) and [how a law of force faces a measurement](newton.md).

Sources checked 1 January 2027.
