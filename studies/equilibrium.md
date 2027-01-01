# What can stay still while things move?

Put a clean glass plate under a drip in a limestone cave. Come back to find a pale crust. Suppose a chemist tells you that the water at the end of its journey is in equilibrium with calcite. How could anything have been deposited?

Here is a second puzzle. A graph in a biology textbook shows two attracting steady populations at the same level of predation, with an unstable one between them. The numbers under the graph appear to disagree with its own axes. Can you work out which to trust?

Both questions get easier when we specify **what can change, what we are holding fixed and when we are looking**. The first question concerns two different chemical environments. The second involves several possible futures in just one environment. We will use the same word, equilibrium, with different tests for it.

## Follow one litre of water

Read Jack J. Middelburg, [*Thermodynamics and Equilibria in Earth System Sciences*, Springer, 2024, §6.3, box 4, pp. 74–75](https://oer.usk.ac.id/files/original/90410c263930747330c626065e5c0167.pdf#page=79), DOI 10.1007/978-3-031-53407-2. The numbers in the box are **model values**. Consider an idealized litre, without dilution or evaporation. Imagine the soil, the water travelling through rock and the cave as three scenes in sequence.

1. Soil air contains extra carbon dioxide from respiration. Water in contact with that air and calcite dissolves some of the rock. Write the net reaction as `CaCO₃ + CO₂ + H₂O ⇌ Ca²⁺ + 2 HCO₃⁻`. One carbon atom on the left comes from gas and the other from the mineral.
2. Carry the water to the cave. For this part of the trip Middelburg lets the amounts of dissolved calcium, total inorganic carbon and alkalinity travel unchanged. This is the transport assumption. It ends when the water exchanges gas with the new surroundings.
3. The cave air in the example has a smaller partial pressure of CO₂. Some gas escapes from the water. The balance among dissolved carbon species shifts. The water can become supersaturated with respect to calcite. Reverse the reaction above and watch where the two carbon atoms can now go.

There are two distinct comparisons. One asks how much carbon dioxide would be in equilibrium with the gas above the water. The other asks whether the water is saturated with respect to the mineral. The same water can move towards one condition and away from the other.

For the latter, see [Middelburg, pp. 56–57, equations 5.17–5.19](https://oer.usk.ac.id/files/original/90410c263930747330c626065e5c0167.pdf#page=62). In the book’s concentration approximation, multiply the calcium concentration by the carbonate concentration and divide by the solubility product. A ratio of one means saturation. Above one, precipitation is favoured. This gives a direction and leaves open how fast crystals will grow.

### Check three rows of the table

Cover the final column of [box 4, p. 75](https://oer.usk.ac.id/files/original/90410c263930747330c626065e5c0167.pdf#page=80). Start with a dissolved calcium concentration of 0.81 millimoles per litre. What would you expect if the CO₂ level fell from 2,000 to 420 parts per million at the same total pressure?

- **Calcium.** Equation 6.38 makes the cube of the equilibrium concentration proportional to the CO₂ partial pressure, keeping the constants fixed. The predicted endpoint is `0.81 × (420/2000)^(1/3) ≈ 0.481` millimoles per litre. Uncover the table. It gives 0.48. The cube root follows from an approximation in which bicarbonate carries most of the balancing negative charge. See [pp. 70–71, especially equations 6.30–6.32](https://oer.usk.ac.id/files/original/90410c263930747330c626065e5c0167.pdf#page=75).
- **Carbon.** On the table’s figures, total dissolved inorganic carbon falls from 1.63 to 0.97 millimoles per litre. Where did the missing 0.66 go? The decrease in calcium is about 0.33. If calcite is its only sink, the solid accounts for about 0.33 millimoles of carbon. That leaves 0.33 for CO₂ escaping as gas, if we accept the totals as printed. Assigning the entire decline in dissolved carbon to gas would count the carbon in the crust twice. Compare the definitions of inorganic carbon and alkalinity on [p. 66, equations 6.17–6.18](https://oer.usk.ac.id/files/original/90410c263930747330c626065e5c0167.pdf#page=71).
- **Carbonate.** Its concentration actually **rises**, from 4.1 to 6.8 micromoles per litre. Convert both concentrations to moles per litre before multiplying. The two endpoint calcium–carbonate products are `0.00081 × 0.0000041` and `0.00048 × 0.0000068`, about `3.32 × 10⁻⁹` and `3.26 × 10⁻⁹` in squared molar units. Within the precision of the table the products agree. The factors have changed greatly.

The two endpoints can both satisfy the mineral test. In between, the water encounters a new gas pressure. The crust records a passage between conditions. A cave supplied by a succession of drops can keep gaining solid even if each litre leaves in the same final state.

### Does all the carbon add up?

There is a catch in that second row of our calculation. Look at the definition in equation 6.17. It counts bicarbonate, carbonate **and** a third pool. The book combines dissolved CO₂ and carbonic acid under the one symbol H₂CO₃. Find that convention and Henry’s law in [§6.2, pp. 64–65, equations 6.8–6.10](https://oer.usk.ac.id/files/original/90410c263930747330c626065e5c0167.pdf#page=69).

For this rough check take one litre of dilute solution as one kilogram. At 25 °C and a total pressure of one atmosphere, take the two partial pressures as 0.002 and 0.00042 atmospheres. Use the same freshwater constants as the [calculation below equation 6.34 on p. 71](https://oer.usk.ac.id/files/original/90410c263930747330c626065e5c0167.pdf#page=76). With `pK_H = 1.47`, the combined pool in millimoles per litre is `1000 × 10^(−1.47) × P_CO₂`. Add it to the table’s two ion concentrations, converting micromoles to millimoles.

- Soil water gives `1.62 + 0.0041 + 0.0678 ≈ 1.69`.
- Cave water gives `0.97 + 0.0068 + 0.0142 ≈ 0.99`.

These sums exceed the totals printed in the table, particularly for the soil. Using the displayed species and this pressure assumption, about `1.69 − 0.99 − 0.33 = 0.37` millimoles of carbon per litre escape as gas. The exact split is sensitive to approximation and rounding. Keep both calculations beside the table. One reconstructs the budget implied by the printed totals. The other tests those totals against the book’s own definition. Neither measures a real drip.

## A cave that reverses the season

Suppose someone finds a thick band in a deposit and announces that it must have grown in a warm season. Before looking at any data, write down what information about the cave you would need.

- Jay L. Banner and colleagues monitored three central Texas caves. In two of them growth nearly stopped in the warmest months. The third showed no growth on the collectors. The authors examined ventilation, cave air and drip water as possible controls. See their [2007 study, USGS abstract, paragraphs on annual cycles and site differences](https://www.usgs.gov/publications/seasonal-variations-modern-speleothem-calcite-growth-central-texas-usa), DOI 10.2110/jsr.2007.065. This summary uses the abstract.
- Richard C. Casteel and Jay L. Banner report a different seasonal pattern at well-ventilated Westcave. They report growth across the year at Westcave. This does not mean that every collector gained calcite between every pair of visits. Check WC-1 and WC-7 for 13 November 2011 in their appendix table A.1. August averaged roughly 25 milligrams a day and January roughly 6. Read [*Chemical Geology* 392 (2015), pp. 43–58, §4, p. 46 and figure 2, p. 47](https://www.jsg.utexas.edu/banner/files/Casteel-Banner-2014-Temperature-driven-calcite-growth-and-trace-element-variations.pdf#page=4), DOI 10.1016/j.chemgeo.2014.11.002. The numerical rates come from the prose. The coloured traces compare drip sites by centring each series and dividing by its own standard deviation. The grey average has a separate scale in milligrams per day.

At Westcave, §§4 and 5.2 give a narrow range of cave-air CO₂, 390–510 ppm. Table 1 prints 400–510. They consider changes in soil CO₂ and the temperature dependence of mineral solubility. Temperature can enter the process at several points. See their discussion of seasonal growth on pp. 48–49 and the comparison with predicted rates in figure 5, p. 51. A positive association at one site does not tell us which route mattered most. Neither the model litre nor the plate alone can give us a thermometer for ancient summers.

## The graph and the paragraph disagree

Take up Alex Best’s [*Introducing Mathematical Biology*, University of Sheffield, July 2023, chapter 1, pp. 12–14](https://sheffield.pressbooks.pub/introducingmathematicalbiology/open/download?type=pdf#page=20). Look at the page images. Plain-text extraction drops some of the mathematics. The population density of spruce budworm is `N`. In the model the growth contribution tapers off as the population approaches `K`. The total loss to birds approaches a ceiling `ρ`. Bird numbers have no separate equation here.

`dN/dt = N [r₀(1 − N/K) − ρ/(N + A)]`

A constant population requires the right side to be zero. Divide through by `N` and you immediately lose one solution. At zero there can be neither growth nor predation in this model. Put that solution back before sketching the rest.

For positive populations, the graph is easiest to draw sideways. Treat the predation parameter as the value to be calculated. With the [caption on p. 13](https://sheffield.pressbooks.pub/introducingmathematicalbiology/open/download?type=pdf#page=21), use `r₀ = 2`, `K = 1000`, `A = 250`. Then

`ρ = 2(1 − N/1000)(N + 250) = 500 + 1.5N − 0.002N²`.

Complete the square. The right side is `781.25 − 0.002(N − 375)²`. The positive branch approaches **500** as the population tends to zero. It folds back at **781.25**, where the two positive roots meet at 375. On the printed diagram, population is vertical. There is a tiny gap in the drawing. Put your finger at the tip of the bend where the branches would meet and read **across to the vertical axis** for population and **down to the horizontal axis** for predation.

The paragraph below the graph and its [continuation on p. 14](https://sheffield.pressbooks.pub/introducingmathematicalbiology/open/download?type=pdf#page=22) place the two changes at 100 and around 300. Those numbers do not follow from the caption. The drawing agrees with 500 and 781.25. The code exercise further down p. 14 switches to still another set of parameters. Keep its example separate. The correction here is a derivation from this particular printing. It says nothing about thresholds in a real forest.

Before treating the smaller numbers as arbitrary, open [Best’s lecture 2 on the MAS377 site, on transcritical and saddle-node bifurcations](https://abestshef.github.io/mas377/ch2.html). The [lecture diagram](https://abestshef.github.io/mas377/budworm-bif.png) has a horizontal scale ending at 400. The lower branch starts near 100 and the two positive branches turn near 300. Here the smaller numbers make sense.

Can the same equation make that second shape? Try `r₀ = 1`, `K = 1000`, `A = 100`. Completing the square gives `ρ = 302.5 − 0.001(N − 450)²`. That is one reconstruction from the picture. The lecture caption does not give those parameters. In [Additional reading in the course introduction](https://abestshef.github.io/mas377/intro.html), Best says he turned very similar lecture notes into the textbook. That establishes a relationship between teaching materials and book. It still leaves open how these particular numbers arrived under this particular graph. Compare [the change of source inside an English Freud volume](compilations.md). A repeated phrase can point towards another witness. Recovering the history of an edit takes further evidence.

### Check the arrows yourself

Return to the textbook’s parabola, `781.25 − 0.002(N − 375)²`. Take `ρ = 750`. The two positive solutions are 250 and 500. Put dots at 0, 250 and 500 on a horizontal population axis. To give each interval a direction, subtract 750 from the parabola above. For positive `N` the omitted multiplier `N/(N + 250)` is positive. It cannot change the sign.

- At 100 the sign is negative. The trajectory heads towards zero.
- At 300 the sign is positive. The trajectory heads towards 500.
- At 600 the sign is negative. It heads back towards 500.

A population of exactly 250 would stay there in this deterministic equation. Start it slightly to one side and it moves away. The equilibrium at 500 attracts nearby trajectories even while the two terms in the original equation each have magnitude 500 density units per unit time. Equal opposing contributions to a rate can conceal substantial turnover.

At zero there is a different test. For a very small positive population, growth per individual is close to `2 − ρ/250`. It changes sign at 500. This checks the first threshold without reading a pixel of the graph. The contrast with [a governor that oscillates](feedback.md) is also instructive. Here the sign of a single continuous rate fixes the direction along a line. Giving the birds a separate history would change the question.

### Before running the computer exercise

Try the first instant by hand. On p. 14 Best sets `r₀ = 5`, `K = 10`, `A = 1`, `ρ = 20` and begins one run at `N = 8`. The slope there should be `5 × 8 × (1 − 8/10) − 20 × 8/9 ≈ −9.78`. The printed example defines the function with population first. The [SciPy documentation for solve_ivp, parameter fun](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) specifies time first. Calling the printed function that way would substitute zero for population at time zero and return a zero slope. For this example use `def budworm(t, N):` and check the first derivative before trusting the plot. The [University of Sheffield web chapter, “Explore the model”](https://sheffield.pressbooks.pub/introducingmathematicalbiology/chapter/single-population-models/) already puts time first. Record which version you use.

## A test for the word “balance”

Ask someone to describe a steady bank balance over a month. Can they tell from the two statements alone whether a large payment came in and went out again, whether nothing moved, or whether tomorrow’s balance would return after a disturbance? Now identify which of the three questions the calcite product, the carbon budget and the arrows on the population line can answer.

A final comparison leads out of natural science. Read [Qur’an 55.7–9 on the balance and fair weighing](islam.md#what-does-a-balance-ask-of-us). A merchant can take the same small amount from every customer and maintain perfectly steady accounts. The question about the justice of a measure survives every equality in the ledger. What would have to be observed to answer it?

Continue with [how scale alters a measurement](scale.md), [how to keep an energy account](energy.md) or [the distinction between two rates and the forces on two bodies](newton.md).

Sources and page images checked 1 January 2027. The litre budget, sign test and checks against the printed graph are worked here from the cited models. Both textbooks are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original PDFs remain unchanged.
