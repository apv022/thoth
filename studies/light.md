# Why is Andromeda coming closer?

Multiply a 2022 estimate of the local cosmic expansion rate by the distance to the Andromeda galaxy. The answer is about **56 kilometres per second away**. Yet light from Andromeda has shown a shift toward us since the first successful measurements in 1912. Before deciding which number to distrust, try to find the step where the calculation assumes too much.

Two quite different readings of light will be needed. A spectrograph spreads the light out by wavelength. A series of photographs records changes of brightness with time. One can take the first measurement even when the second is out of reach. The two readings can disagree with a simple model even if both measurements are sound.

## A small displacement on a plate

In September 1912 V. M. Slipher exposed a photographic plate to the light of the Andromeda nebula for six hours and fifty minutes. Read the foot of the left column and then the right column of [*The Radial Velocity of the Andromeda Nebula*, Lowell Observatory Bulletin 58 (1913), p. 56](https://www.roe.ac.uk/~jap/slipher/slipher_1913.pdf#page=1). Look for the comparison with a spectrum of Saturn and the record of four plates. One problem was to find where the same features should fall in a comparison spectrum. Another was to decide how much precision the small displacements warranted.

In the scan, minus signs appear beside the first and last velocities. The stated mean and Slipher's account of an approach indicate that the two middle entries also carry a negative sign. The four velocities average to `−(284 + 296 + 308 + 301)/4 = −297.25 km/s`. Slipher gives about `−300 km/s`. The decimal places in our division tell us how we averaged. The repeatability of four results alone could never rule out an error common to all four.

### What would one line do?

Hydrogen can absorb a photon that raises its electron from energy level 2 to level 4. The reverse transition gives blue-green emission. In the simplified energy diagram this is a single arrow. In the [NIST *Strong Lines of Hydrogen* table, air wavelengths for neutral hydrogen near 4861 Å](https://physics.nist.gov/PhysRefData/Handbook/Tables/hydrogentable2.htm), there are three close entries from 4861.2786 to 4861.3615 Å. Compare the level diagram in Andrew Fraknoi, David Morrison and Sidney Wolff, [*Astronomy 2e* (2022), §5.5, Figs. 5.19–20](https://openstax.org/books/astronomy-2e/pages/5-5-formation-of-spectral-lines). A spectrograph with limited resolution would blend these components into one line.

Use 486.13 nm as a representative wavelength. Define `z = (observed wavelength − rest wavelength) / rest wavelength`. For a small radial speed relative to light, the Doppler approximation gives `z ≈ v/c`. See [*Astronomy 2e*, §5.6, equation preceding Example 5.6](https://openstax.org/books/astronomy-2e/pages/5-6-the-doppler-effect). With `c ≈ 300,000 km/s`, Slipher's rounded result gives `z ≈ −0.001`. A line would move by about `−0.486 nm`, to roughly `485.64 nm`.

That is an illustrative prediction using his velocity. Slipher does not report this particular wavelength measurement. Test the reasoning on a second line near 656.28 nm in the NIST table. The predicted shift is larger, about −0.656 nm. What stays the same is the *fractional* shift. A wavelength calibration error that simply added −0.486 nm everywhere would fail this test. A multiplicative error could pass it, which is one reason the comparison spectrum matters.

## A regularity in another set of photographs

A different difficulty appears in Henrietta S. Leavitt's [*Periods of 25 Variable Stars in the Small Magellanic Cloud*, Harvard College Observatory Circular 173 (1912), pp. 1–2](https://articles.adsabs.harvard.edu/pdf/1912HarCi.173....1L#page=1). The opening credits the work to Leavitt. Edward C. Pickering signed the circular on 3 March. Faint stars in crowded fields demanded long exposures. Some stars rose to maximum light very quickly, and there were few photographs. The photographic magnitudes were provisional. The twenty-five included seventeen with periods previously reported and eight more. The italic Harvard numbers mark the new periods.

Turn to [Table I, p. 2](https://articles.adsabs.harvard.edu/pdf/1912HarCi.173....1L#page=2). Read down the left block, then down the right. Use the column headed *Period*, in days, and take care with *Max.* A brighter star has a **smaller** magnitude. At maximum light star H. 818 has magnitude 13.6 and H. 823 has 12.2. Their periods are 10.336 and 31.94 days.

- The periods differ by a factor of `31.94/10.336 ≈ 3.09`.
- The maxima differ by 1.4 magnitudes. On the standard scale that implies a received flux ratio of `10^(0.4 × 1.4) ≈ 3.63`. At minimum the magnitudes are 14.7 and 14.1. The ratio there is only `10^(0.4 × 0.6) ≈ 1.74`. See [*Astronomy 2e*, §17.1, Example 17.1](https://openstax.org/books/astronomy-2e/pages/17-1-the-brightness-of-stars) for the magnitude convention.

In [Figures 1 and 2, p. 3](https://articles.adsabs.harvard.edu/pdf/1912HarCi.173....1L#page=3), cover the graph on the right. On the left, a jump from 2 to 4 days takes little horizontal space compared with 20 to 40. Uncover the graph on the right. Equal ratios now occupy equal intervals because the axis measures logarithms. Leavitt estimates about 0.48 more in the logarithm of the period for each magnitude brighter. This gives a factor of `10^0.48 ≈ 3.02` in period and a slope of about `−1/0.48 ≈ −2.08` magnitudes per tenfold increase. Our two stars span almost exactly that factor of three. Neither their maxima nor their minima differ by exactly one magnitude.

### Refit the points

A spreadsheet or a calculator with a two-variable statistics mode will do. Use all 25 rows. Let `x = log10(period in days)` and `y = Max.` Fit a line `y = a + b x` with equal weights. These are independent calculations from the printed values. Leavitt's plotted lines need not have been drawn by this method.

- The means should be `x̄ = 0.84455` and `ȳ = 13.856`. The sum of squared deviations of x from its mean is 5.67092. The sum of the products `(x − x̄)(y − ȳ)` is −11.44202.
- Divide the second sum by the first to get `b = −2.018`. Subtract `b x̄` from `ȳ` to get `a = 15.560`. The root mean square vertical departure from the line is 0.256 magnitude.
- Repeat with *Min.* The line is `16.766 − 2.049 x`. The average of *Min.* minus *Max.* is 1.18 magnitudes, a check on both the transcription and the direction of the scale.
- Temporarily cover H. 824 and H. 821, the two longest periods. The maximum-light slope changes to −1.784. Restore them. The exercise shows how strongly a few points at the end of the range can influence a line. It gives no reason to reject the observations.

Why could a relation among *apparent* magnitudes say anything about how much light these stars emit? Leavitt explicitly appeals on p. 3 to their probably being at nearly the same distance.

For a source radiating uniformly into transparent space, received flux is `F = L/(4πd²)`. At a common distance the denominator cancels in ratios. Double every assumed distance and quadruple every inferred luminosity. Every observed flux stays the same. The relation needs a separate distance measurement to fix its scale. Improving the standard stars used to judge photographic magnitudes, discussed on pp. 1–2, solves a different problem. Leavitt asks about parallaxes of brighter examples and remarks on the difficulty of getting spectra of the faint ones.

Spectra of brighter stars offer a particularly good check. A Cepheid pulsates. As its visible surface moves toward us and then away, the spectral lines shift back and forth about the star's overall motion. Observing at several phases helps separate this oscillation from a steady approach. A single plate of one star could confound the two. See [*Astronomy 2e*, §19.3, Pulsating Variables and the calibration of Cepheids](https://openstax.org/books/astronomy-2e/pages/19-3-variable-stars-one-key-to-cosmic-distances).

## What a rising line could mean in the 1920s

The two kinds of measurement can now meet on one graph. Place distances on the horizontal axis and velocities inferred from spectra on the vertical. Before fitting a line, ask what kind of universe could give one.

In 1927 Georges Lemaître considered successive light waves emitted when the radius of his model universe was smaller. The interval between their arrivals is stretched. Using modern notation for the measured shift, his equation gives `1 + z = R(observation)/R(emission)`. For nearby sources he obtains an approximately linear distance relation. His velocity is the one that *would* yield the same shift. The explanation he is testing involves the changing cosmic radius. Read [*A homogeneous universe of constant mass and increasing radius*, trans. Jean-Pierre Luminet from the French, 2013, pp. 1642–1643, equations 22–24](https://www.physics.umd.edu/grt/taj/675e/Lemaitre1927.pdf#page=8).

On those pages Lemaître describes 43 available velocities from Strömberg, then uses 42 objects in common with Hubble's list. His distance estimates rely on a common assumed absolute magnitude for galaxies, with large scatter. He reports roughly 625 km/s per megaparsec. This calculation predates Hubble's 1929 paper. The idea of expansion and the work of estimating distances were already interacting.

Now find [Andromeda under its other name, NGC 224](https://esahubble.org/images/opo1204c/), in Edwin Hubble's [*A Relation Between Distance and Radial Velocity Among Extra-Galactic Nebulae* (1929), p. 169, Table 1 and notes](https://www.pnas.org/doi/pdf/10.1073/pnas.15.3.168#page=2). The distance is 0.275 million parsecs, or 0.275 Mpc. The velocity is **−220 km/s**. The note credits a recent determination by Humason. Substituting Slipher's −300 would quietly change the evidence.

### Try a deliberately simple fit

Take the 24 printed distances `r` in Mpc and velocities `v` in km/s. Force a line through zero, minimizing the sum of squared vertical errors. In two new columns calculate `r × v` and `r²`. Divide their sums.

- All 24 rows give `K = 12513.695 / 29.517795 ≈ 424 km/s/Mpc`.
- The last four rows share one assigned Virgo Cluster distance of 2 Mpc. They account for `16 / 29.517795 ≈ 54%` of the denominator. Without them the result is `6033.695 / 13.517795 ≈ 446 km/s/Mpc`. Four measured velocities can share a single error in distance.
- Multiply all distances by an arbitrary factor `f` and keep velocities fixed. The numerator grows by `f`, the denominator by `f²`, so the slope falls by `1/f`. Adding more galaxies cannot by itself remove a shared error in the distance scale.

The paper gives **465** for individual objects and **513** for nine groups. See [p. 170, equation of condition and two solutions](https://www.pnas.org/doi/pdf/10.1073/pnas.15.3.168#page=3). Hubble fitted three additional terms depending on sky direction to account for the Sun's motion. He also distinguished the first seven distances from the next thirteen, which depended on a presumed upper limit to the brightness of individual stars. Even within this small table, a single rescaling would require justification. Read [Figure 1 and the closing paragraphs, pp. 172–173](https://www.pnas.org/doi/pdf/10.1073/pnas.15.3.168#page=5). The figure includes a correction for solar motion. Hubble describes a limited first approximation and considers a de Sitter interpretation. How much of this graph could survive a change in the interpretation of the redshift?

## How far away is Andromeda?

Siyang Li and colleagues observed 55 Cepheids in Andromeda, also called M31. Their comparison was with Cepheids in the **Large** Magellanic Cloud, whereas Leavitt's 1912 sample was in the **Small** Cloud. Their distance calculation uses mean light measured through three filters. A combination called a Wesenheit index reduces the effect of dust under an assumed reddening law. See [Li et al., *A Sub-2% Distance to M31* (2021), p. 4, §2.4, equation 1](https://inspirehep.net/files/085b8e856c5000a93ccc4c57486a0289#page=4).

`W = m(F160W) − 0.386 × [m(F555W) − m(F814W)]`

The coefficient is chosen to compensate for dimming estimated from colour. A photographic maximum and this colour-corrected mean are different observables. Their slopes against log period can differ without either fit failing.

Find the near-infrared *Gold+silver* line with 55 stars in [Figure 4 and Table 3, p. 9](https://inspirehep.net/files/085b8e856c5000a93ccc4c57486a0289#page=9). The intercept 21.839 goes with a freely fitted slope. Use **21.803**, the intercept for the fixed slope −3.26, to compare like with like. The note beneath the table says a correction for detector response is already included.

Follow [§4.1, p. 6](https://inspirehep.net/files/085b8e856c5000a93ccc4c57486a0289#page=6). The distance modulus is the difference between apparent and absolute magnitude after the relevant corrections. At equal period the fainter, more distant population must have the larger apparent magnitude. The subtraction in the prose reads in the reverse order. Check its sign against the authors' numerical result.

- Start from the Large Cloud's geometrical distance modulus of 18.477, determined using eclipsing binary stars.
- Add the difference between the two intercepts, `21.803 − 15.915 = 5.888`, and the authors' rounded correction of +0.04 magnitude for chemical composition.
- The sum is 24.405. Their published combined result is `24.407 ± 0.032`. The difference is two thousandths of a magnitude using the rounded inputs.

For distance `D` in Mpc, `μ = 5 log10(D) + 25`. This follows from the inverse-square law, the logarithmic magnitude convention and the reference distance of 10 parsecs. See [Adam G. Riess et al., *A Comprehensive Measurement of the Local Value of the Hubble Constant* (2022), p. 6](https://inspirehep.net/files/644aa8025712149faf2b702ca9c295f4#page=6). Thus `10^[(24.407 − 25)/5] ≈ 0.761 Mpc`. Substituting the two ends of the uncertainty interval gives 0.750 and 0.772 Mpc. That reproduces Li's 761 ± 11 thousand parsecs, about 2.77 times the distance Hubble assigned M31.

## The limit of the inference

To estimate expansion, Riess and colleagues used geometric distances from stellar parallaxes, eclipsing binaries and the masers in NGC 4258. Cepheids carried that calibration into 37 galaxies hosting 42 Type Ia supernovae. The calibrated supernova brightness could then be applied to explosions much farther out, with the baseline sample spanning `0.0233 < z < 0.15`. Follow [Figure 1, p. 3](https://inspirehep.net/files/644aa8025712149faf2b702ca9c295f4#page=3) to [Figure 12, p. 21](https://inspirehep.net/files/644aa8025712149faf2b702ca9c295f4#page=21). Our Andromeda calculation illustrates one transfer of the distance scale. The expansion estimate uses the full network of measurements.

Check the final arithmetic. Use the standardized absolute magnitude `M = −19.253` and the intercept of the distant supernova relation `a = 0.714158` in [Table 5, baseline row, pp. 22–23](https://inspirehep.net/files/644aa8025712149faf2b702ca9c295f4#page=22). In the authors' units [equation 5, p. 7](https://inspirehep.net/files/644aa8025712149faf2b702ca9c295f4#page=7) gives

`H₀ = 10^(0.2 M + a + 5) = 10^1.863558 ≈ 73.04 km/s/Mpc`.

Page 23 gives ±1.04 including systematic uncertainty. The [Planck Collaboration, *Planck 2018 results VI*, 2020, corrected manuscript v4, abstract](https://arxiv.org/abs/1807.06209v4) inferred 67.4 ± 0.5 in the same units from microwave background data under the standard flat ΛCDM model. Each estimate belongs to a particular analysis. Reproducing the arithmetic leaves the difference between them unexplained.

Either number leads to the opening puzzle. Using 73.04 gives `73.04 × 0.761 ≈ +55.6 km/s`. The questionable step was to treat the velocity of a single nearby galaxy as pure cosmic expansion. Andromeda and the Milky Way are massive neighbours in one gravitationally interacting group. Local motions can exceed this small predicted scale and reverse the sign. The observer's motion also matters. Subtracting our product straight from Slipher's historical result would give a misleadingly precise estimate of that local motion. See [*Astronomy 2e*, §26.5, Slipher's measurements](https://openstax.org/books/astronomy-2e/pages/26-5-the-expanding-universe) and [§28.3, The Local Group, Fig. 28.14](https://openstax.org/books/astronomy-2e/pages/28-3-the-distribution-of-galaxies-in-space).

## Return to the evidence

- Compare gravity in [the Moon calculation](newton.md) with light spreading over a sphere. Both involve an inverse square. What happens to the gravitational acceleration and to the received light if the source doubles its luminosity while its mass and distance stay fixed?
- In [the study of scale](scale.md), compare Hooke's estimate for a volume of cork with our change of distance scale by a factor of `f`. Sketch how a common calibration error propagates in each case.
- In [the study of celestial timing](astrology.md), an observed position and a decision about when to act appear together. What additional evidence would test the proposed connection? Here the atom and the galaxy are connected by measured light. The link can fail at specific, inspectable steps. No resemblance between small things and large things was required.

Sources checked 1 January 2027. Calculations from the historical tables use the values printed in the linked scans.
