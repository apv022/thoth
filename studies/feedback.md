# How can a governor make an engine less steady?

A governor is supposed to keep an engine running at something like a chosen speed. James Clerk Maxwell describes a machine whose regulation could be made faster by adjusting it. Then the governor began to dance and the shaft to jerk. The correction still pointed in the right direction. What had gone wrong?

Three ideas often travel together under the name of balance. A symmetry is a change that leaves a specified rule or object invariant. A feedback loop returns the consequences of an action to influence the next action. A conservation law constrains what can be gained or lost. An engine gives us a chance to pull these ideas apart.

## Follow the metal before the mathematics

Open [Robert H. Thurston, A History of the Growth of the Steam-Engine, second revised edition (1886), figures 29 and 31](https://www.gutenberg.org/cache/epub/35916/pg35916-images.html#Fig29). Start with the spindle in figure 29. The engine drives it. Faster rotation carries the suspended balls farther out. The arms move a sliding piece, the lever moves the rod, and the throttle admits less steam. Slower rotation reverses the adjustment. Trace the path back from the steam supply to the speed of the engine. The machine that moves the measuring device is also the machine whose input the device changes.

Thurston gives a numerical rule for the vertical distance from the suspension to the balls. It is worth deriving because it tells us exactly what his diagram can and cannot promise.

Idealize one ball as a mass `m` going round a horizontal circle of radius `r` at `N` revolutions per second. Let `h` be the vertical drop from a pivot on the axis. For steady rotation with a light arm and no load from the linkage, the ratio of horizontal to vertical components of the arm force is `r/h`. The horizontal component supplies the inward force `m(2πN)²r`. The vertical component supports `mg`. Equate the two expressions for the ratio and cancel the nonzero radius.

`h = g / (2πN)² ≈ 0.248 / N² metres`, using `g ≈ 9.81 m/s²`.

At one turn per second the drop is about 25 cm. At two turns per second it is just over 6 cm, provided the arm length permits both positions. The ball rises as the engine speeds up. This relation concerns a settled position. It says nothing about the time the mechanism needs to reach that position, the inertia of the engine, friction, or how far a valve must move to change the flow.

## Read Maxwell's distinction closely

In [J. Clerk Maxwell, “On Governors”, Proceedings of the Royal Society of London 16 (1868), pp. 270–283](https://doi.org/10.1098/rspl.1867.0055), everyday terminology is a trap. On [pp. 271–272 of the original printing](https://www.damtp.cam.ac.uk/user/gold/pdfs/teaching/old_literature/Maxwell1868.pdf#page=3), he puts Watt's familiar steam governor in a class he calls moderators. A direct adjustment dependent on present speed can leave the engine running a little faster under increased drive. A different mechanism can go on changing the resistance for as long as the speed is too high. It can settle with a new resistance at the old speed.

In modern language the first behavior resembles proportional action. The second resembles integral action, which remembers accumulated error. These are comparisons of behaviors. Specific machines have their own dynamics. On p. 272 the apparatus Maxwell describes becoming violently unsteady is Fleeming Jenkin's. It would be a mistake to read this as an experimental report about the Watt diagram in Thurston's later history.

Maxwell identifies growing and decaying disturbances, with and without oscillation. His continuous-time calculation asks about the real parts of roots. A mode proportional to `exp[(a + ib)t]` has an envelope proportional to `exp(at)`. Negative `a` makes it decay. The sign of the correction at the valve alone cannot settle the question. For a searchable text see [“On Governors”, opening discussion through the Jenkin example](https://en.wikisource.org/wiki/On_Governors).

## Run a small experiment on paper

Consider a different device. A heater supplies just enough power to hold a room at a reference temperature under usual conditions. Let `x[k]` be the room temperature minus the reference at the start of interval `k`, in kelvins. Suppose the room retains four fifths of a deviation in each interval. Let `u[k]` be the effect, in kelvins by the next reading, of changing the heater above or below its usual output. Let `d` be a constant extra warming per interval in the same units. Our invented local model is

`x[k+1] = 0.8 x[k] + u[k] + d`.

Use `u[k] = −K x[k]` with positive dimensionless gain `K`. If the room is warm the controller turns the heater down. A negative adjustment is possible because we started with a heater already running. For now set `d = 0` and start one kelvin too warm.

The whole loop reduces to multiplication by `0.8 − K`. Start four columns with 1. In each column multiply repeatedly by the factor below and plot the first six readings on the same vertical scale.

- At `K = 0.3` the factor is `0.5`. The sequence begins `1, 0.5, 0.25, 0.125`.
- At `K = 1.4` the factor is `−0.6`. The sequence begins `1, −0.6, 0.36, −0.216`. It crosses the target and still settles.
- At `K = 1.8` the factor is `−1`. The ideal model alternates forever.
- At `K = 2` the factor is `−1.2`. The successive peaks increase in magnitude. A real heater would reach a limit and invalidate this linear prediction.

Here decay requires `|0.8 − K| < 1`. A negative multiplier can be perfectly satisfactory. Discrete time brings a different test from Maxwell's because a mode now evolves as powers of a number. See [Stephen Boyd, Stanford EE263, autumn 2007, lecture 11, slide 11–34, “Stability of discrete-time systems”](https://web.stanford.edu/class/archive/ee/ee263/ee263.1082/lectures/eig.pdf#page=34).

### Keep the gain and delay the news

Return to `K = 1.4`. Cover the latest reading when computing the adjustment. Use the previous one. The room itself still evolves from its present temperature.

`x[k+1] = 0.8 x[k] − 1.4 x[k−1]`

With two initial readings of 1 the next five are `−0.6, −1.88, −0.664, 2.1008, 2.61024`. The second correction is especially revealing. The room is already too cool, yet the controller is still reacting to a warm reading.

To check whether the growth continues, try a solution proportional to `λ^k`. Cancel the common power and obtain `λ² − 0.8λ + 1.4 = 0`. The discriminant is negative, so the two roots are complex conjugates. Their product is 1.4. Each therefore has magnitude `√1.4 ≈ 1.183`. The oscillation has a growing envelope even though individual steps sometimes get smaller. A single interval of delay has reversed the stability verdict.

### What if the disturbance lasts?

Remove the delay and introduce `d = 0.3`. At a settled temperature the current and next deviations agree, so `x = 0.3/(0.2 + K)`. With no adjustment the offset is 1.5 K. At gain 0.3 it is 0.6 K. Turning the heater down by an amount proportional to the error requires an error to keep it turned down. A controller with memory could retain an adjustment when the current error reaches zero. Stability would need checking again.

Compare [Karl J. Åström and Richard M. Murray, Feedback Systems, second edition, web text of 24 July 2020, §2.3, pp. 2-14 to 2-16, equations 2.24–2.26 and figure 2.8](https://www.cds.caltech.edu/~murray/books/AM08/pdf/fbs-principles_24Jul2020.pdf#page=15). They analyze a continuous model and discuss the cost of neglecting additional dynamics. The numerical room model above is a separate exercise with chosen coefficients. It is unsuitable for tuning equipment.

## Where is the symmetry?

For zero disturbance, reversing all the deviations and adjustments gives another allowed history. Starting one degree too cold produces the mirror of starting one degree too warm. The well-behaved and unstable columns both have this symmetry. Holding a positive extra heat input fixed breaks the symmetry about the target. So can unequal limits on raising and lowering the heat.

The sign reversal is a statement about two possible histories. The action and reaction in [Newton's third law](newton.md) are simultaneous forces on different bodies in the classical account. A governor's correction is a causal sequence and may arrive late. There is no requirement that the measured speed error and the valve displacement have equal magnitude. They do not even have the same units.

## Heat can balance while entropy grows

Place two idealized solid blocks in thermal contact inside an insulated enclosure. Each has constant heat capacity `C = 100 J/K`. Assume negligible work and no phase change. Start one at 300 K and the other at 330 K. For a common final temperature `T`, energy conservation gives

`C(T − 300) + C(T − 330) = 0`.

The result is 315 K. One block gains 1,500 J and the other loses 1,500 J. Interchanging labels leaves the prediction unchanged. The same energy balance would also permit two blocks at 315 K to separate spontaneously into our original temperatures. Why should the direction matter?

Compute each entropy change along an imagined reversible path between the same equilibrium states, integrating `C dT/T`. Actual contact across a finite temperature difference is irreversible. The reversible path is a device for calculating a state difference.

- The cooler block gains `100 ln(315/300) ≈ 4.879 J/K`.
- The warmer block has an entropy change of `100 ln(315/330) ≈ −4.652 J/K`.
- Together they gain `100 ln(315²/(300 × 330)) ≈ 0.227 J/K`.

The reverse would decrease total entropy in an isolated macroscopic system, contrary to the second law. The energy transfers cancel. The entropy changes are weighted by temperature and do not cancel. See [Samuel J. Ling, William Moebs and Jeff Sanny, University Physics, vol. 2 (2016), §1.4, equation 1.5](https://openstax.org/books/university-physics-volume-2/pages/1-4-heat-transfer-specific-heat-and-calorimetry) and [§4.6, equation 4.12 and example 4.5](https://openstax.org/books/university-physics-volume-2/pages/4-6-entropy).

Read a historical account beside this calculation. In [Sadi Carnot, Reflections on the Motive Power of Heat (1824), R. H. Thurston, editor and translator, second revised edition (1897), part III, pp. 45–47](https://www.gutenberg.org/cache/epub/78610/pg78610-images.html#Page_45), the steam carries caloric to the condenser. Carnot explains the role of a temperature difference while treating the caloric as transported intact. Turn to appendix A, pp. 224–225. At the end of p. 224 he proposes a comparison. Send steam through the engine in one trial and directly to the condenser in the other. Does the same quantity of heat reach the condenser? On p. 225 the possibility of converting heat and mechanical power into each other becomes explicit. Reading one passage as if it were the other erases a live question.

For a modern cyclic engine with heat input and rejected heat both counted as positive magnitudes, [Ling, Moebs and Sanny, §4.2, equation 4.1](https://openstax.org/books/university-physics-volume-2/pages/4-2-heat-engines) gives `work out = heat in − heat rejected`. Unlike the two blocks, this system exports work. Deciding what crosses the boundary changes the accounting.

## An exercise in attention

At the next disagreement that invites an immediate correction, notice how old your information is. Ask whether the other person's position has changed since you formed your reply. A fair restatement may uncover a change that a faster rebuttal would have missed. This is an analogy worth trying for its own ethical purpose. Neither participant has to accept the other's target, and a quieter exchange is no proof that either was right.

Return to [scale, structure and emergence](scale.md) to see how a steady quantity can also arise from averaging many independent contributions, with no controller at all.

Try [testing a population threshold against its graph](equilibrium.md#the-graph-and-the-paragraph-disagree). Compare [Stewart’s pulley and Bain’s question about the cost of pleasure](energy.md).

Sources checked 1 January 2027.
