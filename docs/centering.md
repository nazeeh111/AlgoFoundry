# Learning the starting point of an integer search

A failure analysis of the [signed test](signed-results.md) found 37
problems with a feasible integer filter and no successful path in the
old search tree. On another 18, pruning discarded all successful paths.
Training a better score on the same tree has a hard limit. We changed
which numerical algorithms the model can express.

The next policy learned the following rule from 816 exposed tasks.
Measure the largest coordinate standard deviation of a continuous
approximation to the feasible region. At 0.709674 or below in the
quantized units below, move about 1.81 times the vector from the real
optimum toward the centroid and propagate rounding errors with a
metric derived from the active constraints. Above the cutoff, move
about 0.55 times that vector and propagate errors with the original
covariance. In both cases keep two partial solutions per step.

[Weights](../model/centering.json) ·
[Code](../algofoundry/centering.py) ·
[Optimizer](../algofoundry/center_fit.py) ·
[Every update](../results/centering/models/conditional.json) ·
[Audit](../results/centering/check.json)

## The question and the data boundary

Can experience teach where to search, even when two submissions and
a beam of width two are all a new problem allows? The proposed test is
that the benefit of changing the geometry depends on the scale of a
typical admissible perturbation relative to one integer step.

The training problems are the 432 heat and aperture tasks and 384 wave
and fringe tasks from two completed studies. All are development data.
Their results motivated this hypothesis. Preliminary reorderings,
floating-point sweeps of shifted means, fixed and conditional rules,
family omissions and calibration-witness coverage informed the choice
of program class. The early 216- and 432-case previews are exposed too.
A later study must measure transfer. Treating these four families as
held out again would invalidate that test.

The final compiler received only the [statements and bit counts](../results/centering/inputs.json).
It computed the continuous optimum and its sensitivities afresh. It
had neither certified integer answers nor prices from the old search.
The separate one-witness control deliberately receives a solution for
each calibration. Precision is supplied to every deployed policy.
Finding the minimum precision itself can require more computation than
finding a formula at that precision.

## A new 12-bin example

Run `python3 -m algofoundry.design_filter examples/light-band.json`.
This is a separate hand-built application with five measurement
channels, outside the tested moment sizes. The target adds the values
in bins two through six, counting from zero. The noise limit is 1%
above the continuous minimum. The model returns a complete filter and
a worst-case bound of $799/16=49.9375$. Its
[answer](../examples/light-band-answer.json) is different from
the [reference formula](../examples/light-band-proof.json).
An independent eleven-node exclusion shows why neither candidate
could have succeeded with seven bits. Eight suffice.

The application requires the operator, tolerance, noise weights,
bit count and released model. A failed search is inconclusive.
The mathematical infeasibility certificate for the previous bit
count is separate from the model's two misses.

## What the parameters mean

Write the numerator as $x=g b+H z$, where $b$ is a particular
solution, the columns of $H$ give the change per free coordinate and
$g=2^d$. For the studied instruments $H$ stacks the negative transpose
of the extra measurement matrix above the identity. The error
numerator is $\sum_i w_i |x_i|$. Passing requires this integer to be
at most $\lfloor gR(1+\epsilon)\rfloor$, where $R>0$ is the real
optimum at unit gain.

Let $z_\star$ and $c$ be the free coordinates of the real minimizer
and the mean of the hull of the incident rays, both at gain $g$.
The [earlier construction](../algofoundry/rounding.py) computes the
mean and covariance $V$ of a uniform point in that inner polytope.
It is an approximation to the feasible set. Let $u_i$ be
$\lfloor 10^6 \sqrt{V_{ii}}\rfloor$. The four gate choices are
the integer mean, maximum, minimum and floored population standard
deviation of the $u_i$. The objective sees integer descriptors. A gap
between adjacent distinct descriptor values admits a single canonical
split at their floored midpoint.

An action selects a geometry and one integer $t$ from 0 to 65,536.
Start at $z_\star+(t/32768)(c-z_\star)$. Extrapolation may leave the
feasible polytope. A successful integer formula still has to pass the
physical test. The incident geometry uses $V$. Given the unit-gain
dual certificate $y$ with $|y_i|\le w_i$, the other geometry uses

$$
\left(H^\top \operatorname{diag}
\left(\max\{w_i^2/100,w_i^2-y_i^2\}\right) H\right)^{-1}.
$$

The floor and both metric families were supplied. Strict positivity
and the identity block make the inverse well defined. With current
center $m$ and geometry $A$, choose the remaining coordinate $j$
with smallest diagonal, breaking ties by index. After assigning $a$
update each unfixed center by $A_{ij}(a-m_j)/A_{jj}$ and use the
Schur complement on the remaining coordinates. This equals minimizing
the quadratic displacement under the new equality constraint.

Branch on nearest-even and the other neighbor in the pair
$\lfloor m_j\rfloor,\lfloor m_j\rfloor+1$. At an exact integer this
chooses the integer and its successor. For a branch with updated mean
$m'$, temporarily fix the next pivot to its nearest-even value and
call that projection $m''$. Rank the branch by the physical absolute
norm at $(m'+3m'')/4$. The two least scores survive, with lexical
path ties. Use the nearest-even completion at the last coordinate.
Only complete submitted formulas receive a verdict. Stop on first
success. One search expands $2h-1$ prefixes, where $h$ is the number
of free coordinates less one. No training record is required at test
time. The feature, cutoff, metric choices and ticks are the weights.

## Computing a continuum of responses on an integer grid

Once a sequence of fixed integers is specified, conditioning is an
affine operation on the starting point. Its coefficients do not depend
on the tick. Each center and forecast numerator therefore has the form
$a+bt+\sum_j c_jz_j$ with a common positive denominator for competing
scores. The compiler uses exact integer arithmetic.

Starting at the leftmost uncovered tick, keep the linear inequalities
that fix every rounding decision and the sign of every absolute term.
After subtracting one unit on strict integer comparisons, each
inequality is $p+(t-t_0)q\ge 0$. When $q<0$ it allows at most
$\lfloor p/(-q)\rfloor$ more ticks. Require each retained candidate
to precede every rejected one. Only the last layer needs the internal
order of the two survivors. By induction all decisions required by the
next layer stay fixed up to the least endpoint. Resume at its
successor. An interval may be conservative and is never extended
based on sampled endpoints alone.

The [independent program](../verification/centering.py) constructs the
projections separately from the rational certificates, splits each
layer at all rounding, sign and pairwise score events and merges
equivalent states. The two implementations agree at all **106,956,384**
problem, metric and tick combinations. The forward compiler visited
90,512 cells. Merging adjacent equal ordered pairs leaves 19,640
intervals containing 16,699 distinct task and integer-formula pairs.
These compression factors are observations. In the worst case every
tick can require a separate step.

## Why the updates certify the whole empirical optimum

For a task and an ordered pair let $f_1,f_2$ be binary failure labels.
The loss is $f_1(1+f_2)$. Give every unmeasured formula the optimistic
label zero. This gives a lower bound on every policy, including
policies never tried. Split the action axis at changes of the current
loss. For each sorted descriptor sweep the task prefix, keeping the
loss of each action on the two sides. The minima on the two sides are
independent. This optimizes every split and both action parameters,
including every constant policy. After compression to $m$ distinct
action intervals, a sweep uses $O(nm+n\log n)$ arithmetic operations
and $O(nm)$ space per descriptor. Integer bit costs and trace
compilation are separate.

Prefer a constant policy at a tie. Among split policies prefer the
more even division, earlier descriptor in the listed order, then earlier
split. On either side prefer the tick closest to 32,768, then the
incident geometry, then the smaller tick. These choices are invariant
to subdividing an interval. Test only the current objective minimizer,
acquiring the second outcome only on a first failure. Cache each
observed label once per task and formula.

When the selected policy's measured loss equals its optimistic loss,
no other policy can improve on it. No earlier tie can appear because
all lower bounds are nondecreasing under disclosure. If equality
fails, at least one new failure has been discovered. This proves
termination on a finite set and exactness of the selected weights.
It gives no analogous guarantee for the entire set of ties. On the
last stage the optimistic minima include the mean descriptor at 158.
Checking every true price raises its best loss to 160. Both largest
and spread actually attain 158.

A consequence is that supplying any subset of true successes for free
cannot change the sequence of winners or bounds. Inductively such a
label is already zero and never alters a stopping decision. The
calibration certificates alone could have saved 450 of the 5,292
queries in this particular run. The quoted training counts give
no credit for that possibility.

## Measured development results

| Most recent family | Total tasks | Rounds in update | New prices | Cumulative prices | Available | Minimum failures |
|---|---:|---:|---:|---:|---:|---:|
| Heat | 216 | 50 | 1,922 | 1,922 | 5,128 | 20 |
| Aperture | 432 | 9 | 588 | 2,510 | 6,410 | 66 |
| Wave | 624 | 18 | 1,911 | 4,421 | 15,434 | 96 |
| Fringe | 816 | 11 | 871 | 5,292 | 16,699 | 158 |

Each update retains previously purchased outcomes and refits on
the entire prefix. On all 816 problems the four checkpoints incur
197, 167, 167 and 158 failures. The third changes a threshold without
changing the total. From stage three to four aperture gets 12 failures
worse and fringe improves by 21. These are retrospective measurements
on a common development set with different amounts of exposure.

| Program on the same 816 tasks | Heat | Aperture | Wave | Fringe | Total |
|---|---:|---:|---:|---:|---:|
| Unmoved incident centroid | 44 | 54 | 40 | 77 | 215 |
| Real optimum, incident metric | 80 | 87 | 88 | 112 | 367 |
| Best constant | 36 | 67 | 28 | 76 | 207 |
| Conditional, incident only | 22 | 44 | 30 | 71 | 167 |
| Conditional, dual only | 24 | 58 | 28 | 55 | 165 |
| Reversed outcome labels | 104 | 89 | 118 | 116 | 427 |
| Shuffled training descriptors | 32 | 60 | 30 | 62 | 184 |
| Final conditional | 22 | 56 | 30 | 50 | 158 |

The primary solved 737 tasks on attempt one. No second attempt
rescued a miss. On 28 problems neither action family can supply a
successful proposal at any tick with this beam. On all other tasks
some tick can supply a first success. A separate trial therefore
compares a classical coordinate repair after failure.

For the label reversal control optimization uses the opposite stopping
label. Its training minimum of 919 concerns the reversed objective.
The development table uses the true stopping rule for every method.
The shuffled fit pairs features with different problems by a fixed
permutation. Its training loss is 183 and deployment with the correct
features incurs 184.

On the shared Apple silicon run the final trace construction used
172.70 process CPU seconds. The four primary updates together used
2.79 more. A search for a single new formula is much cheaper. The
cost is incurred to fit a reusable policy. These clocks exclude prior
precision proofs, method development, other controls, scoring and
the independent audit that prices every candidate. The feedback count measures how much supervision the policy consumed.

## How much of the saving comes from retaining the archive?

If every update starts with an empty label log, the four stages need
1,922, 1,927, 4,473 and 5,505 prices. That is 13,827 total calls or
6,553 different task and formula pairs after removing duplicate calls.
Reusing the actual log needed 5,292 calls, all distinct. A single fit
on all four families from scratch needed 5,505. The advantage for the
chronological run against this single fit is only **213 queries**.

All strategies above, including revealing every price before fitting,
give exactly the same four weight vectors on corresponding prefixes.
This is a consequence of the canonical optimizer. At a fixed set of
examples the order of disclosures affects the cost of finding the
solution. It cannot improve this optimizer's solution. Carrying over
the log is external memory during training. The deployed model reads
only the weights and a new problem.

A second [control](../results/centering/witness.json) received a
known feasible answer at the supplied depth. For each such answer
and metric the admissible ticks form an interval or the empty set.
Indeed, conditioned on the fixed coordinates of the answer, the
current center is affine in the tick. For a nonfinal integer $z$
membership requires $z-1\le m<z+1$. The final interval has half
width $1/2$, both endpoints included precisely for an even integer.
Intersect these linear constraints without querying a single
new physical price. The [reader](../verification/witness_center.py)
independently finds the two endpoints by monotone binary search.

Exactly 115 answers could never be expressed. The model maximizing
containment missed 255 answers and had 209 actual search failures.
Containment allows a prefix that the beam will discard, and an
alternative solution may exist even if the reference is excluded.
This control is weaker on these data than learning from binary trials.

**Query savings and compute.** The four updates with a cache cost
2.79 CPU seconds after compilation. Four cold updates cost 5.45.
Pricing all 16,699 alternatives directly took 1.10 CPU seconds,
followed by 0.16 to fit all four stages. The all-label comparison
uses only the appropriate slice at each stage and can construct each
slice on admission. An application with this inexpensive price function
can afford exhaustive feedback. The adaptive method would be useful
where disclosure itself costs enough. This timing does not demonstrate
that such a regime occurs here.

## Reproduction

Install [verification dependencies](../requirements-verify.txt).
Use Python 3.12 and run from the repository root.

```sh
sh tools/check-centering.sh
sh tools/check-centering.sh train
```

The first command reads the saved traces. The second also compiles
the stripped inputs and reruns the primary updates and controls.
The numerical reader recomputes all prices, replays the lower-bound
winner before each disclosure and verifies equality to the full-data
optimum, including the chosen tie. The history and outputs must be
byte identical. Timings are kept separately.
