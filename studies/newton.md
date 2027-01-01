# What falls when the Moon goes round?

Press a fingertip against a stone. Now ask two questions. Why does the finger feel pressure? Why does the Moon, moving across the sky, stay near the Earth? Newton answers them in different parts of the *Principia*. He also translated a text in which the Sun and Moon are parents. The fact that all three passages passed through the same hands is unusually good evidence for contact. To find out what each passage can explain we have to read past the striking pairs of words.

## A translation we can actually locate

In Isaac Newton’s English rendering of the *Emerald Tablet*, the lower is **like** the upper and the comparison runs both ways. The next words give that likeness a purpose, the work of one thing. Follow the subject through the passage. It has the Sun for father and the Moon for mother. The operator must separate fine and gross. Something goes up from earth and back down, acquiring powers in the passage. The closing words return to a solar operation. Reading this as a description of two static opposites would lose the actions that give the comparison its point. See [Keynes MS 28, ff. 2r–v, normalized text, The Chymistry of Isaac Newton, Indiana University, June 2010](https://newton.dlib.indiana.edu/text/ALCH00017/normalized).

The same manuscript preserves a Latin text on f. 6r. Its *sicut* supports the English comparison. But the English account of origin through mediation and the Latin reference to deliberation and counsel deserve separate entries in a notebook. The English need not be a word-for-word rendering of this Latin copy. In the *Commentarium* opening on ff. 6r–v, the fixed and volatile, sulphur and quicksilver, are explained by differences in maturation. Husband and wife and their offspring supply a further model. These are the commentator’s categories for interpreting a process. Reading today’s table of chemical elements into the passage would change what the words do. [Latin and commentary in the same transcription, ff. 6r–7r](https://newton.dlib.indiana.edu/text/ALCH00017/normalized).

Two cautions change the history.

- **Direction in time.** The [Newton Project catalogue, ALCH00017, “Contents” and “Related Material”](https://www.newtonproject.ox.ac.uk/catalogue/record/ALCH00017) reports B. J. T. Dobbs’s handwriting-based proposals. She places the Latin copy in the early 1680s, the commentary close to it, the English translation from French in the late 1680s or early 1690s, and some annotations later still. There is no precise date on the manuscript. The [Royal Society’s account of its printer’s manuscript](https://royalsociety.org/blog/2014/07/principia/) puts Book I before the Society in 1686 and the first printed *Principia* in 1687. The surviving English formulation may therefore be later than the published laws. Earlier familiarity remains possible.
- **Direction of inference.** A reader can reasonably investigate whether work across chymistry and mechanics encouraged a search for common processes. To establish dependence of a particular proposition we would need something like a dated draft transferring a step of the argument, or a specific reference in the demonstration. The passages here document engagement with both subjects. They supply no such step. “As within, so without” also changes the terms of the comparison. It is a possible new question about experience, absent from the English wording on f. 2r.

## A pair of forces needs two bodies

Read [Isaac Newton, *The Mathematical Principles of Natural Philosophy*, trans. Andrew Motte, London, 1729, vol. I, pp. 19–21, Laws II–III, PDF pp. 64–66, Law III on PDF p. 65](https://pages.jh.edu/rrynasi1/dnl/Newton1729TheMathematicalPrinciplesOfNaturalPhilosophy-MotteTranslation-Vol_I.pdf#page=65). Newton follows the third law with the finger, the stone, a horse and a rope. He distinguishes changes of motion from changes of velocity. In modern vector notation for a Newtonian pair,

`F(stone on finger) = −F(finger on stone).`

For the subscripts and the separate force diagrams, compare [Peter G. Steeneken, *Introductory Dynamics*, TU Delft, ed. 1.1 (2025), §6.3.2, eq. 6.5 and fig. 6.2, p. 104](https://books.open.tudelft.nl/home/catalog/download/170/302/547#page=105). The modern equation makes the choice of body explicit.

Pick the finger alone as the system. Only the left-hand force in this equation acts on it. Other forces, including those from the hand, can balance that pressure. The equal partner acts **on the stone**. If the stone rests on a table, the table’s support and the stone’s weight act on the same object. Even when equal and opposite they are not a third-law pair. The gravitational partner of the Earth pulling the stone is the stone pulling the Earth.

Add the equations of motion of two interacting bodies. Their internal forces cancel in the total momentum balance. With no net external force the total momentum is constant. With unequal constant masses, equal force magnitudes give unequal acceleration magnitudes, in inverse proportion to the masses. The forces are simultaneous in this model. No period of waiting for a later “reaction” is involved.

Try a counterexample to a common inference. Imagine two masses pulling equally in opposite directions with a force proportional to their separation, like an ideal spring with zero natural length. This satisfies Law III at every separation. Double the distance and the magnitude doubles. With inverse-square attraction it falls to one quarter. **Reciprocity alone leaves the distance law undecided.** A symbolic pair such as fixed and volatile specifies neither the bodies and vectors of Law III nor a dependence on distance.

## A comparison that can fail

Now turn to [Motte, vol. II, Book III, Proposition III, corollary, and Proposition IV, pp. 215–217, PDF pp. 242–244](https://pages.jh.edu/rrynasi1/dnl/Newton1729TheMathematicalPrinciplesOfNaturalPhilosophy-MotteTranslation-Vol_II.pdf#page=242). Newton compares the Moon’s departure from a tangent in one minute with a terrestrial fall in one second, using an orbital distance of roughly sixty Earth radii. He discusses conflicting distance estimates and a pendulum at Paris. The unit is the Paris foot. On p. 217 he explicitly returns to the assumption of a stationary Earth and considers motion about a common centre of gravity. The previous proposition discusses the Sun’s contribution. These qualifications are part of the argument.

Why those two times? In a short interval the departure from a tangent is approximately `a t² / 2`. If the acceleration at sixty radii is one part in 3,600 of the surface value, increasing the time by sixty restores the same displacement. That choice makes two very different motions comparable.

Here is a modern calculation that keeps the logic visible. The inputs are rounded and the model is deliberately crude.

1. Take the Moon’s mean semimajor axis as the radius of a circle, `r = 384,400,000 m`, and its period as `T = 27.322 × 86,400 = 2,360,620.8 s`. The [JPL Solar System Dynamics mean elements, Satellites of Earth, DE405/LE405, epoch 2000-01-01.5 TDB](https://ssd.jpl.nasa.gov/sats/elem/sep.html) also give eccentricity 0.0554. The table describes fitted mean elements and warns against using them to compute a precise position.
2. In uniform circular motion the velocity turns once per orbit. Its length is `v = 2πr/T`. Over a small angle the magnitude of its change is approximately `v × angle`. Dividing by time gives `a = v × 2π/T = 4π²r/T²`. The result is **0.00272327 m/s²**. The departure in one minute is about **4.90 m**.
3. Independently of that circular calculation, start with the [mean Earth radius, JPL Planetary Physical Parameters, Earth row](https://ssd.jpl.nasa.gov/planets/phys_par.html), `R = 6,371,008.4 m`, and [NIST standard gravity](https://physics.nist.gov/cgi-bin/cuu/Value?gn), `g₀ = 9.80665 m/s²`. The latter is a conventional value. It need not equal the local reading of a particular pendulum. At `r/R ≈ 60.34`, inverse-square scaling gives `g₀(R/r)² = 0.00269383 m/s²`, about **1.1%** below the orbital estimate. At the surface one second of fall gives about **4.90 m**.
4. Change just the exponent. Inverse-distance scaling gives `g₀R/r ≈ 0.163 m/s²`. That is about sixty times too large. A claim of similarity that permits either result does much less work than the physical hypothesis.

Keep the discrepancy. The observed orbit is relative to the Earth, which is itself accelerated. In the isolated two-body approximation the relative acceleration has magnitude `(GM_Earth + GM_Moon)/r²`, while the acceleration of the Moon due to Earth alone is `GM_Earth/r²`. Taking [JPL Astrodynamic Parameters, DE440, Earth and Moon rows](https://ssd.jpl.nasa.gov/astro_par.html) in km³/s², the two numerators use 398600.435507 and 4902.800118. With `r = 384,400 km`, convert the answers to m/s² by multiplying by 1,000. They are about **0.002731** and **0.002698**, respectively. Earth’s acceleration is roughly 1/81 of the Moon’s. Both forces have the same magnitude.

That correction is of the right order to matter. It does not account exactly for the mismatch. The orbit is perturbed, the circle idealized, and conventional gravity paired with a mean radius is only a proxy for the Earth’s gravitational parameter. Fitted modern orbital tables already embody dynamical models. This is a consistency check and a comparison with a failed alternative, not a fresh independent determination of gravity. For the larger argument from several orbits and the role of approximations, see George E. Smith, [“Newton’s Philosophiae Naturalis Principia Mathematica,” sections on Books 1 and 3](https://plato.stanford.edu/entries/newton-principia/).

## Try the distinction on paper

Draw the tangent and the short arc. With a calculator compare `r[1 − cos(2π × 60/T)]` in radians with `a × 60²/2`. Now keep the same period but raise the assumed distance by 1%. The circular estimate rises 1%, the surface extrapolation falls about 2%, and their ratio changes by about 3%. Which historical measurement would you want to check first?

Next copy three verbs from the Tablet and draw arrows only for operations the passage names. On a second sheet draw the force arrows for Earth and Moon. Write the evidence for every arrow beneath it. The first drawing can help reconstruct an operator’s aims. The second should let another person recover a number with units and tell you when it is wrong. Preserve both questions.

Continue with [geometry and proportion](geometry.md), [scale and self-similarity](scale.md) or [the history of correspondence](hermetic.md). Compare the two London volumes in Thoth’s [1729 first volume](https://archive.org/details/bub_gb_Tm0FAAAAQAAJ) and [second volume](https://archive.org/details/bub_gb_6EqxPav3vIsC) by printed page. The PDF counters above belong to the linked Johns Hopkins copies.

Sources consulted 1 January 2027.
