# Learning which candidate filters to keep

The strongest fixed-search rule on the [first field study](field-results.md)
solved more tasks than the two-attempt learner. It expanded two prefixes
at each step after the root, and all its solutions came from its first
submission. This suggested spending training effort on the choice of
which partial programs survive.

The resulting policy learns **96 integer coefficients**. The first
48 rank earlier candidates. The other 48 rank completed paths before
testing any of them. Each model starts without a cache of other
problems or previous outcomes. A held-out task supplies the real
geometry and common certified precision. The controller constructs
a new integer filter from those inputs.

[Trained weights](../model/frontier.json) ·
[All seven updates and prices](../results/frontier/binary.json) ·
[Independent replay](../results/frontier-check.json) ·
[Costs](../results/frontier-time/binary.json)

## Decision interface

Each free binary move chooses between neighboring integer coefficients
in the same conditional rounding schedule as the
[correction study](correction.md). A path of length $h$ determines one
complete integer formula. At each level keep the two lowest scores,
breaking ties by the lexicographic binary path. At the final level,
test in this order until the first success or two failures. The
$2h-1$ expansions include the root and two parents for each
remaining decision. No additional expansion is needed for a retry.

The [earlier public forecasts](../algofoundry/two_attempts.py)
give eighteen estimates of the excess cost and thirty raw readings
for each child. They use the unfinished response, pending fractional
displacements and measures of their scale. The formulas are supplied
to every checkpoint. Round a value to seven decimal places and clip
it below at zero, giving $u$. Convert $10^{10}u/(1+u)$ to an integer
with nearest-even rounding. The score is an integer dot product.
The initial directions use only the next-step forecast. The learned
directions can use signed coefficients. Raw forecast beams are
separate controls because the transform can introduce additional ties.

## Pairwise learning from discarded branches

On admission, run the current policy once to determine the candidates
that compete. Greedily complete every contestant, taking the locally
lower score among its children. For every unordered pair in one
competition, use the difference of the 48 measurements and the
difference of the two final failure indicators. The primary proposal
uses only these bits as targets. The numerical outcomes are recorded
for audit. In particular they remain available for a separate variant
that uses the excess price as a regression signal.

**Exactly $2h$ distinct paths suffice to witness every comparison.**
For $h\ge2$ take the two discarded subtrees of each four-way internal
competition and the four final leaves. They partition the terminal
paths. A greedy completion stays in the retained tree until it enters
one discarded subtree or reaches the final layer. In the former case
the rest of its completion agrees with the completion from that
discarded root. In the latter case the leaf was included directly.
The witnesses from disjoint subtrees are distinct, giving
$2(h-2)+4=2h$. For $h=1$ use both available leaves.
This accounting assumes binary paths are distinct regardless of
possible ties in their prices.

Write $x$ for the feature difference divided by $10^{10}$,
$\delta$ for the signed difference of target costs and $y=[\delta>0]$.
Separately for each score minimize the smooth surrogate

$$
 \sum |\delta|\left[\log(1+\exp(x^\top w))-y x^\top w\right]
       +0.005\|w\|_2^2 .
$$

Zero differences contribute nothing. Use at most twelve Newton
updates starting from zero, stopping when a step has infinity norm
below $10^{-7}$. Clip logits to $[-32,32]$ when evaluating the
sigmoid. Normalize a nonzero vector to absolute sum one million,
round to the nearest integers, then remove common factors.
This numerical step proposes directions. Exact optimality is asserted
only for the discrete interpolation problem below.

## Certifying one weight update

Let $Q=65535$. Interpolate the old and proposed **unit absolute-sum**
scores, independently with integer indices $x,y\in[0,Q]$ for retention
and final ordering. Clear denominators. For a contender $i$ its
first score is of the form $Q A_i +t(B_i-A_i)$ with integer
endpoints $A_i,B_i$ and $t=x$ or $y$. Write $i<j$ if $i$ wins
a score tie against $j$.

For an unordered pair of survivors to stay unchanged, each survivor
must precede each discarded contender. Only at the final step must
the first survivor also precede the second. In each case the condition
for $i$ to precede $j$ is

$$
 Q(A_i-A_j)+t\big((B_i-A_i)-(B_j-A_j)\big)\le -[i>j].
$$

The intersection of these conditions on all earlier layers is an
integer interval. Every condition holds at its starting index.
Only positive slopes can limit the right end. Induction on depth
shows that the contestants used to make the next comparison stay
fixed on this interval. Advance to one past its end and repeat.
At each such interval the final candidate set is fixed. The
ordered winners partition the independent $y$ coordinate by the
same argument. Together the rectangles cover all $2^{32}$
update pairs, with no overlap. The odd grid limit prevents
complete cancellation between opposite normalized directions.

Price only paths selected for submission on those rectangles.
A successful first path makes the charge zero. Otherwise add one
plus the failure bit of the second. The sum of the charges across
all admitted cases is minimized by the [rectangle sweep](grid-min.md).
Use the lexicographically first minimizing point. Keeping the
previous weights is feasible. The minimum cannot be worse than
the incumbent on the current training set. This gives no guarantee
on new problems, and the training set changes after each admission.

If there are $R$ rectangles across the admitted tasks, construction
uses at most $O(Rh)$ constant-width layer operations per update, with
$h$ the largest depth. The joint sweep takes $O(R\log(2+R))$ time
and $O(R)$ storage in the arithmetic model, beyond work for computing
and caching the physical measurements. Scores can grow in bit length
over successive updates. The number of rectangles can be large.
The implementation places no claim of polynomial complexity in
unbounded path depth or model magnitude.

## Measured cost and the limits of this evidence

| Last admitted batch | Cumulative tasks | Distinct submissions | Expanded prefixes | Training failures |
|---|---:|---:|---:|---:|
| Derivative | 189 | 1,453 | 2,536 | 28 |
| Block and forecast | 249 | 2,056 | 3,838 | 48 |
| Change and missing | 459 | 4,165 | 8,684 | 92 |
| Cycle | 549 | 5,071 | 10,760 | 113 |
| Surface | 639 | 5,976 | 12,838 | 127 |
| Heat | 855 | 8,352 | 19,035 | 171 |
| Aperture | 1,071 | 10,740 | 25,247 | 219 |

Admission accounts for 10,698 of the 10,740 prices. The remaining
42 support exact interpolation. Only admission outcomes enter the
next logistic direction. The seven stages selected four distinct
models. Stages one and two coincide, as do four through six.
The [independent solver](../verification/frontier.py) reconstructs
the geometry from the physical certificates, enumerates intersections
of *all* pairs of score lines, and minimizes on compressed coordinates.
It checks the ordered submissions, their costs, proposed directions,
selected weights, optimal costs and tie counts. The original training
run took 34.40 CPU seconds, apart from calibration, development and
independent replay.

All 1,071 development tasks have been exposed. This includes every
task previously used for the 41-controller trial. The exploratory
work examined the complete trees on all these problems before
selecting the binary target and the two-score architecture. The
subsequent cold training run was physically separated from those
outcomes and used specifications and precisions alone. Thus the
training history is a valid cost of running the selected algorithm
from scratch. It excludes the cost of **designing** that algorithm.
These training losses cannot establish transfer.

The context for this design includes [Negrinho, Gormley and Gordon](https://arxiv.org/abs/1811.00512)
on learning beam search policies and [Chang and colleagues](https://proceedings.mlr.press/v37/changb15.html)
on learning from rollouts. The claims here concern the witnesses
and exact update for this particular decision interface. They do
not claim the invention of learned beam search.

Run `sh tools/check-frontier.sh` to train in an isolated directory
and replay through the independent implementation. To use the final
weights on a problem at a given bit depth, supply a fresh `Task`.

```python
from algofoundry.frontier import Ranker, propose
from algofoundry.scan_search import read
from algofoundry.train_correction import prepare

controller = Ranker.load(read("model/frontier.json"))
task = prepare(read("results/correction-inputs.json")[0])
for trial in propose(task, controller):
    print(trial.row, trial.success)
```
