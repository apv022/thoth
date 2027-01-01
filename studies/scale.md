# What survives a change of scale?

Robert Hooke reports 1,259,712,000 cells per cubic inch of cork. The count he actually made along a short line was about sixty. How did a reasonable piece of microscopy produce a number with ten digits? And how could we tell whether he was right?

Three different operations can feel like looking from a small world into a large one. We can infer the properties of a whole from its parts, build a larger copy of a thing, or measure the same thing with a finer ruler. Each asks us to keep something different fixed. Confusing them makes a coincidence of shape look like a law.

## The billion cells in a stopper

In [Robert Hooke, Micrographia (London, 1665), Observation XVIII, Scheme XI, figures A and B](https://www.gutenberg.org/cache/epub/15491/pg15491-images.html#obsXVIII), a smooth surface gives him an uncertain view. He changes the preparation. A very thin slice against black, lit with a lens, reveals thin walls, irregular compartments and partitions across long pores. Read his comparison with a honeycomb twice. On the second pass look for the ways in which he says it fails.

Near the end of the observation he counts along several lines. His typical sixty cells span one eighteenth of an inch. The arithmetic can be reconstructed.

- One inch would span about `60 × 18 = 1,080` cells.
- A square inch would contain `1,080² = 1,166,400` cells in a layer.
- A cubic inch would contain `1,080³ = 1,259,712,000` cells.

The last two steps quietly give all three directions the same spacing. Using the modern inch of 2.54 cm for comparison, this is a spacing of about 23.5 micrometres and a density of about 77 million cells per cubic centimetre. A 5% increase in the count per length would increase the inferred volume count by `1.05³ − 1 ≈ 16%`. Keep two spacings the same and double the third, and the volume count halves. The least secure step is deciding what one line represents.

Compare [Helena Pereira, M. Emília Rosa and M. A. Fortes, “The cellular structure of cork from Quercus suber L.”, IAWA Bulletin 8 (1987), p. 216, figure 2 and adjoining text](https://brill.com/downloadpdf/view/journals/iawa/8/3/article-p213_3.pdf#page=4). Their estimates range from 40 to 70 million cells per cubic centimetre in early cork and 100 to 200 million in late cork. The distinction matters because cells formed later in the growth ring are shorter along the prism axis. See also the dimensions in [Carla Leite and Helena Pereira, “Cork-Containing Barks”, Frontiers in Materials 3 (2016), table 2](https://doi.org/10.3389/fmats.2016.00063).

Hooke's estimate falls in the gap between those ranges. He got the scale remarkably well. We lack the sample, growth history and orientations needed to test his last digits. Even the modern prismatic diagram is an idealization. The authors discuss departures from the tidy lattice on the very page where they draw it.

Hooke also tries to explain why cork is light, resists soaking and springs back. These are three separate inferences. Little solid material per unit volume makes low bulk density intelligible. For water uptake the arrangement of the voids matters. Imagine two blocks with the same empty fraction. In one, air pockets are sealed. In the other, connected channels link opposite faces. Only the second has a continuous open path across it. For recovery after compression we would also need to know how the walls bend and recover. Even a perfect count could leave both questions open.

## Galileo's enlarged machine

In [Galileo Galilei, Two New Sciences (1638), First Day, pp. 1–4, Henry Crew and Alfonso de Salvio translation, Dover pagination](https://galileoandeinstein.phys.virginia.edu/tns_draft/tns_001to061.html), the speakers recall a conversation at the Venetian arsenal about supports for launching ships. Sagredo sees a difficulty. If every part is enlarged in the same ratio, what geometric reason could make the larger machine worse? Salviati asks him to consider a rod sticking out of a wall under its own weight.

Here is a simpler version of the challenge. Hang a uniform bar vertically instead, so the principal load is tension. Call its length `L`, cross-sectional area `A`, mass density `ρ` and local gravitational acceleration `g`. Neglect stretching and the details of the fastening. In static equilibrium the top must carry the weight `ρALg`. Divide by area to find the average tensile stress there.

`stress = weight / area = ρgL`

Double every length at the same density and gravity. Weight rises eightfold. The supporting area grows fourfold. Stress doubles. A thicker uniform bar carries more weight of its own in precisely the proportion in which the area available to carry it increases. To actually reduce the top stress from its own weight one could shorten it, change material density, or give it a different shape with more material near the top.

This is a calculation for a hanging bar. The horizontal rod in the dialogue also involves bending. Compare the definition of stress in [Moebs, Ling and Sanny, University Physics, vol. 1 (2016), §12.3, “Stress, Strain, and Elastic Modulus”](https://openstax.org/books/university-physics-volume-1/pages/12-3-stress-strain-and-elastic-modulus) and the method of tracking powers of length in [Sanjoy Mahajan, The Art of Insight in Science and Engineering (MIT Press, 2014), §4.2, p. 106, equations 4.8–4.10](https://ocw.mit.edu/courses/res-6-011-the-art-of-insight-in-science-and-engineering-mastering-complexity-fall-2014/resources/open-textbooks/).

The large copy preserves angles and length ratios exactly. It can fail a material test that the small one passes. The useful question then becomes which ratio one wants to preserve. A designer might care more about stress divided by allowable stress than about the proportions of a drawing.

## A line that grows as the ruler shrinks

Draw a straight line 27 cm long. Divide it into thirds. Replace the middle third by the other two sides of an equilateral triangle built on that third. Repeat the same operation on every new segment, keeping the bumps on a consistent side as you walk the line.

- Initially there is one edge of 27 cm.
- After one pass there are four edges of 9 cm, totalling 36 cm.
- After two there are sixteen of 3 cm, totalling 48 cm.
- After three there are sixty-four of 1 cm, totalling 64 cm.

After `n` passes the length is `27 × (4/3)^n` centimetres. At every finite stage the edges are straight. Below the last step, a finer ruler following each edge finds no new detail. The limiting Koch curve is a different mathematical object. Four reduced copies, each at one third scale, make the whole. Its similarity dimension is the exponent for which their contributions add to one.

`4 × (1/3)^D = 1`, hence `D = ln(4)/ln(3) ≈ 1.262`.

Make the same construction outwards on all three sides of a triangle and a surprise follows. Each generation adds four times as many little triangles with one ninth the individual area. Measured in units of the original triangle, the extra area starts at `3/9` and then shrinks by a factor of `4/9` each time. The limiting area is `1 + (1/3)/(1 − 4/9) = 8/5` even as the perimeter grows without bound. [Eric W. Weisstein, “Koch Snowflake”, MathWorld, equations 1–11](https://mathworld.wolfram.com/KochSnowflake.html) gives the three-sided formulas. Our first calculation used one side.

A coastline poses another question. We keep the coast fixed and change how we measure it. In [Benoît Mandelbrot, “How Long Is the Coast of Britain?”, Science 156 (1967), pp. 636–638](https://doi.org/10.1126/science.156.3775.636), the measurements are Lewis Fry Richardson's. Mandelbrot considers what it would mean to treat geographical curves as statistically self-similar. His [author's copy, pp. 1–2](https://users.math.yale.edu/mandelbrot/web_pdfs/howLongIsTheCoastOfBritain.pdf#page=1) describes walking a divider of opening `G` along the coast and discusses a fit of the form `L(G) = F × G^(1−D)`. The constant `F` depends on the curve and units. The exponent concerns how length changes.

For the west coast of Great Britain he gives `D ≈ 1.25`. In a range where that fit works, halving the divider predicts about `2^0.25 ≈ 1.19` times the measured length. Its closeness to the Koch dimension is striking. It does not license drawing equilateral triangles on a headland. One number summarizes a trend over scales. The geometric rule specifies the position of every bend.

### Try the claim on paper

Trace one irregular stretch of shoreline on a map. Mark endpoints. Walk a pair of dividers from one end to the other, always taking the first intersection ahead. Count the full steps and add the straight distance remaining to the end. Repeat backwards. Record both results at openings of 16, 8, 4 and 2 mm, stopping before line thickness makes the placements ambiguous.

For each adjacent pair calculate `1 + ln[L(G/2)/L(G)] / ln(2)`. A straight line gives 1. How much do your three estimates scatter? Is the change between scales bigger than the effect of reversing direction? The trace already embodies choices about map resolution and what counts as shore. Even excellent agreement tests this trace over this interval. No finite set of divider placements settles what happens at arbitrarily small scales.

## When the large thing looks steadier than any part

[J. Willard Gibbs, Elementary Principles in Statistical Mechanics (1902), preface, opening two paragraphs](https://www.gutenberg.org/files/50992/50992-pdf.pdf#page=5) makes a change of question. Instead of following a particular mechanical system through time, consider a collection of possible systems and ask how they are distributed. A little counting model shows why that change can help. It is our illustration, far simpler than Gibbs's mechanics.

At one instant imagine eight labelled particles in a box. Each is equally likely to be in the left or right half, independently of all the others. There are `2^8 = 256` equally likely left/right assignments. Exactly four on the left occurs in `8!/(4!4!) = 70` of them. The most likely count still has only a 27% chance.

For `N` such particles the mean count on the left is `N/2` and the standard deviation is `√N/2`. Divide both by `N`. The typical size of fluctuations in the fraction, measured by its standard deviation, is `1/(2√N)`. It falls from 0.25 for four particles to 0.005 for ten thousand. See the probability mass function and common statistics in the [NIST/SEMATECH e-Handbook of Statistical Methods, §1.3.6.6.18, “Binomial Distribution”](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366i.htm).

Now let all the particles move as one clump, equally likely to be left or right. Each particle individually still has a half chance of being on the left. The fraction is always zero or one. Its standard deviation stays at 0.5 for any population. A stable macroscopic fraction emerged in the first model because of a relation among parts, independence, that inspecting a single part could never reveal. Neither model yet tells us how long a real gas takes to mix.

## A question to carry across shelves

When a small form seems to mirror a larger order, write down the feature you think persists. Ask what you had to ignore to see it. Try to construct two worlds that share the feature yet differ in the conclusion you hoped to draw. The closed pockets and communicating channels in cork are one such pair. The independent particles and the clump are another.

A repeated motif can direct attention or sustain contemplation. Attributing it to a shared historical source calls for a trace of transmission. Treating it as a physical mechanism calls for a prediction that distinguishes alternatives. None of these calculations determines whether the world has a divine significance or an inner life.

Continue with [Thompson’s changing grids](shape.md), [a calibration error in astronomy](light.md), [geometric constructions](geometry.md), [Newton's comparison of motions](newton.md) or [why feedback can amplify a disturbance](feedback.md).

Sources checked 1 January 2027.
