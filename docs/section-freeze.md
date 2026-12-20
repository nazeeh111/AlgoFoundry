# Does experience choosing a coefficient transfer to forecasting?

The [original question](section-plan.md) followed a [negative neural
transfer result](guard-report.md). The [representation change](section-development.md)
and [forecast law](forecast-law.md) were disclosed before evaluating
any nontrivial predictions. This file fixes the study alongside the
trained weights and solver code. The public revision containing these
files seeds the first final test. Neither outcomes nor timing from the
test may be used to choose a new checkpoint. Preserve failures.

## Inputs, target and available choices

Use the grid $0,\ldots,n$, $s=n-k$, and rational normalized filters
$x_i/2^a$ with integer numerators. Determine the smallest nonnegative a
achieving the prescribed moments at norm at most $1.01R$. For
observation bounds $w_i>0$ the norm is $\sum w_i |x_i|/2^a$ and R
is the minimum for real weights. The prescribed binomial moments are
$(-1)^jg_j$ through degree k. For a kth derivative source, $g_k=1$
and all previous entries vanish. For a collection T of future offsets
use $g_j=\sum_{t\in T}\binom{t+j-1}{j}$. Its response on any polynomial
f of degree at most k must be $\sum_{t\in T} f(-t)$.

The [signal module](../algofoundry/signal.py) extends the
[exact solver](bit-results.md) to these tasks. For either objective
the unique interpolant on sorted k+1 nodes has alternating signs,
starting positive. At a node i its absolute numerator in the Lagrange
formula is $k!$ for the derivative and
$\sum_{t\in T}\prod_{j\ne i}(t+j)$ for future offsets, with the
product over the other interpolation nodes. The denominator is
$\prod_{j\ne i}|i-j|$. This also proves support nondegeneracy,
since including a zero entry in such a solution is impossible.
The dual must equal the alternating signed observation bounds on
the nodes and stay inside the bounds elsewhere. These conditions
are shared by all objectives. They certify optimality by evaluating
the dual polynomial against any feasible formula.

On k+2 nodes U, parameterize the line by displacements from the
solution with zero at the first node $u_0$, along the alternating
null vector with absolute entries $1/\prod_{j\in U\setminus i}|i-j|$.
For prediction the zero at i occurs at
$(i-u_0)\sum_{t\in T}\prod_{j\in U\setminus\{i,u_0\}}(t+j)$,
with the first crossing at zero. These crossings are strictly
ordered. For derivatives use $(i-u_0)k!$. The weighted norm is
a sum of weighted distances to these crossings. Intersect each line
with the exact noise budget and use both rational endpoints.

All methods use the centered integer chart with fixed polynomial
$\sum_{j=0}^k g_j(1-z)^j$ and columns
$(1-z)^{k+1}(-z)^{\lfloor(s-1-j)/2\rfloor}(1+z)^j$ for
$0\le j<s$. They start at zero fractional bits and stop at the
first feasible depth. At each section an empty integer projection
ends the branch. Otherwise the next coordinate is the only learned
choice. Try integer values in order of distance from the midpoint
of the real interval using identical floating order and an exact
rational test. No rounding can omit a legal integer. With only one
coordinate left use its projection directly. No further learning,
external retrieval or speculative branching is permitted for the
primary neural actor.

## Development and fitted weights

All policy development uses derivatives. The
[generator](../algofoundry/slice_data.py) samples 64 problems in each
of three stages with 3–4, 4–6 and 5–7 free entries. It varies degree,
noise weights and the relative tolerance. For each case follow one of
five fixed rules, logging up to the first 64 nonterminal decisions with
a real choice. Re-run every alternative with identical continuation.
Charge one unit per nonterminal section and one per interpolated
vertex record before deduplication. These two expensive operations
are individually recorded along with pair tests. Stop a counterfactual
after a section when its cost reaches at least four times the incumbent
and at least 32. Such a censored cost is a lower bound and cannot be a
winner. Directly check the correctness of any successful formula.

Reserve every eighth task starting at index seven in each stage for
development. All 24 development tasks use integer weights from 16 to 24, and
stage one development tasks have dimension four. These tasks are a
limited development slice. There is no exact specification overlap with
the 168 training episodes, which contain 165 distinct specifications.
Discard decisions where all alternatives cost the same. This gives
127, 349 and 577 training decisions across the stages and 163 development
decisions. The first 12 source cases per stage were also inspected in
an early pilot. The development split is for tuning, including the choice
of training loss. It is unrelated to the unseen forecasting panel.
Earlier implementation tests allowed $k\le3,\ n\le6$ forecast or
block fixtures for exact cross-checks.

The [model](../algofoundry/section_model.py) scores each legal axis
with a shared network of 338 scalar weights. For 18 scaled descriptors
u it uses $u a+\tanh(uB+b)c$ with hidden width 16. Features include
widths, distances of integers to the edges and center, vertex counts,
dispersion and the fraction on either side of the first slice. They
also include the axis index and indicators for minimum integer range
and span. They contain no family, response labels, degree or target
outcomes. Inference rounds scores at $10^{-7}$, choosing the first
maximum. The blind control zeros the index and both minimum indicators.

The [trainer](../algofoundry/train_section.py) maximizes the probability
of choosing a minimum-work continuation, assigning equal target weight
to ties. We tested plain cross entropy, logarithmic, relative and two
absolute regret penalties at seeds 101, 211, 307 on the development
tasks. The retained loss adds expected excess work divided by three,
clipped to 60 for each action. The purpose is to reduce the influence
of rare large mistakes across seeds. With plain cross entropy the
development counts of interpolated records were 3,098, 4,014, 3,132.
With the retained loss they were 3,136, 3,134, 3,132. Plain cross
entropy at the designated seed 101 did slightly better. Include
it in the comparison. All 45 fits use the same source logs. The fixed and learned rules
also receive an identical [development comparison](../results/section-dev.json).
On that split the strongest fixed rule was the corner tie break at
3,422 units. The cost-sensitive network used 3,394–3,410, median
3,399. Taking the best fixed rule separately for each task in
hindsight used 3,375. The strongest fixed rule thus leaves little
room if the policy merely selects a rule for the entire problem.
A comparison of all recorded local decisions, with overlaps among
subtrees, gives 7,326 units for the observed choices and 6,261
with their best counterfactuals. The target cases were defined independently of this development margin.

Use five seeds 101, 211, 307, 401 and 503. Three stages each have
256 updates with batches of 32, mixing 30 percent earlier data into
later stages. Save initialization and all stage ends. Publish final
seed 101 regardless of outcome. Include repeated first stage, recent
stage alone, rearranged intact minibatches at matched rates, scrambled
within-decision costs, a linear model, the blind model and plain cross
entropy. Compare an evolutionary search for the same weights scoring
16 policies on a shared minibatch per generation and averaging four
elites. It sees the same number of decision examples counted across
forward calls, with fewer distinct batches. It optimizes recorded
capped costs. Report actual training cost separately.

## Frozen panels and resources

Use both T=(1) for forecasting and T=(1,2,3) for block sums. Cross
orders 5, 8, 11, 14, 17 with s equal to 5, 6, 7 and two error profiles.
One uses all ones. The second gives site i weight eight plus byte i
modulo nine from the digest of the freeze revision, k and n, identical
for both families. There are 30 problems per family. No matching claim
on arbitrary future observations is intended.

Each procedure must resolve the full threshold problem. A budget
check at each recursion entry stops a method after 512 nonterminal
sections, 200,000 crossing pair tests or 16,384 interpolations,
whichever happens first. Finish the atomic slice before checking
again. The additional lookahead control checks its budget after each
preview. Projection counts record each vertex visited in an exact axis-bound
scan, including unsuccessful scans and preview scans. Floating feature
calculations have separate computational costs captured in timings.
The bit loop has a safety limit of 80. If that limit is ever
exceeded preserve the case and disclose the failure. No test case
can be exchanged for another or discarded.

* Fixed rules include shortest integer range with first-index, span,
  corner proximity or projection spread as tie break, plus smallest
  real span, smallest projection spread and an integer misalignment
  rule. The last breaks range ties by distance of the projected mean
  to the nearest integer divided by projection standard deviation.
* The memory solver uses five nearest source action vectors in
  scaled Euclidean distance. It minimizes their summed logarithmic
  cost ratio clipped at five before taking logs. It receives the
  same source evidence and has an explicit database at test time.
* The lookahead procedure actually slices once per proposed axis
  at the first integer. It gives priority to an immediately
  impossible single-value branch, otherwise minimizing child vertex
  count times candidate count. It reuses the chosen child. All
  preliminary work counts. The [other 68 methods](../algofoundry/section_trial.py)
  never evaluate a child when scoring its parent.
* Run the packaged SciPy HiGHS mixed-integer optimizer separately
  using the same integer coordinate bounds. Allow 2,048 nodes per
  nonempty bit box. Use one numerical thread. Check any returned
  coefficients exactly. An infeasibility status is a numerical
  comparison. It cannot by itself certify the integer threshold.
  This solver is outside the matched exact-slicing budget.
* No external language model was used. A preliminary local model
  availability check succeeded but a synthetic three-number prompt
  failed in the model service. The separate CLI requires acceptance
  of machine-wide terms. No acceptance was made. The Ollama service
  was also inaccessible.

## Registered decisions

Rank the 69 matched methods first by the number of completed problems,
then by total section and interpolation work on their common completions
in paired comparisons. Use the total over all problems a method
completes to give a descriptive overall ordering, identifying caps
explicitly. Compare against initialization, 256 updates and 512
updates separately at each seed. A robust transfer claim requires
the 768-update rule to beat initialization and 256 updates at every
seed on **each** family. A separate feedback-specific claim requires robust transfer and
paired superiority to the same training with scrambled decision costs
at every seed on each family. A cumulative advantage additionally requires
beating repetition, recent-only and rearranged experience under the
same criterion. A claim about progress at every checkpoint additionally
requires strict improvement at each transition. Report the strongest
fixed, learned, memory and search alternatives even if these criteria
fail. Include aggregate work, paired problems, per-order results,
both noise profiles and all costs. Small family counts and shared
inputs preclude an independent population interpretation.

Interleave three fresh solves per method on all ten uniform s=7 cases
for the seven fixed rules and seed-101 initial, final, linear, blind
and evolutionary weights. Time complete solves including geometry
and the search part separately. Exclude model loading. Compare sums
of per-problem CPU medians on the completed cases. Call the final
policy faster only if it completes every timed case and beats the
fastest fixed rule over each family's five full solves. Record wall
times on the shared machine. Independently verify the bit threshold
on all grids and preserve any unresolved results. A solver or verifier
fix must retain the original run and a record of the discrepancy.
