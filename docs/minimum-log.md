# Exactly 1,272 observations

How little evidence can survive after training, if someone else must
reconstruct the answers even when any single source problem is removed?

For the [fixed combined section](five.md), **1,272 binary observations
are necessary and sufficient**. They settle the minimum, every tied
optimizer, and the omitted problem's result at each optimum for all
639 deletions and the full fit. Here the entire log may be replaced.
Keeping a particular training log and extending it required 1,688
observations. Changing which experiments we keep saves 416 more.

| Question | Distinct outcomes |
|---|---:|
| How large is the complete path tree over the 639 problems? | 25,468 |
| How many did the retrospective search price? | 4,211 |
| How many does a previous [online method](five.md) use? | 1,693 |
| How many does the smallest sufficient log keep? | **1,272** |
| How many does this proof of minimality check in total? | 1,423 |

[Retained observations](../results/minimum-log/retained.json) ·
[Extra evidence for the lower bound](../results/minimum-log/audit-labels.json) ·
[Independent reader](../verification/minimum_log.py) ·
[Certificate search](../algofoundry/evidence.py)

Off-line compression can require testing far more outcomes than its
answer contains. The lower-bound proof uses **151 further successes**
to exclude possible alternative logs. These are unnecessary for
recovering the fits. We make no claim that 151 is minimal.

## Information model

The input consists of 639 tasks, the continuous optima, selected bases and bit depths,
the fixed policy class, and a partial table of successful or unsuccessful
paths. Real geometry and prefix features are free in the label count.
Unobserved path outcomes can independently be either bit. A label has
a task identifier and a complete path. An identical path on another
task is a new observation. A label can be reused on both attempts
and in every fit. No advice about hidden labels, including the
identities of experiments a separate algorithm would have picked,
is inferred from which entries were retained.

The `inactive` list specifies which independent zero entries define
the coordinate system. This choice is part of the geometry. Twelve
cycles and ten surfaces have additional zero entries. On
`cycle-04-04-shift` the selected indices `[2,6,8,9]` and the valid
alternative `[1,2,4,5]` give different first paths (`111` and `000`)
at weights (32720, 0), with the same continuous optimum and gain.
The SHA-256 of the ordered task identifiers and geometry in the
reader's canonical encoding is
`b5ac62efd9c2561b5e92d50dd43bc87de70f41a98f21505bc8dd2250220c2a8c`.
The [full prefix comparison](../results/minimum-log/alignment.json)
checks all 24,829 prefixes, including unreachable ones. All relevant
floating-point contrasts agree with rational arithmetic after rounding.

Each task has a binary path of length at least one. A prefix has signed
noise and distance contrasts $a,d$ in millionths. The noise forecast
uses a three-quarter correction of the next coordinate. Each raw cost is
rounded to seven places, and each normalized contrast to millionths,
with ties to even. For $Q=65535$ and $x,y\in\{0,\dots,Q\}$, take action
one exactly when $(Q-x)a+x\,10^6>0$. On failure of path $p$, reverse
the earliest decision $j$ maximizing
$(1-2p_j)((Q-y)a_j+y d_j)$, following the branch rule thereafter.
The [trajectory construction](trace-fit.md) gives the rest of the
conventions. Both the initial path $p$ and the hypothetical retry $q$
are defined independently of the terminal labels. Each failure costs
one. A first success ends the run.

We require every completion consistent with a sufficient log to give
the same minima, sets of optimizers, and omitted losses. Each omitted
loss determines whether the first attempt, the retry, or neither
succeeded. This is a certificate problem in a query model. Inferring
labels via a physical theorem, storing arbitrary functions of the
complete data or allowing just one chosen optimizer changes the problem.
The continuous optima are checked by duality. A [separate procedure](correction.md)
checks the input precisions. The result is for the two fixed directions
in this section. Retraining a proposer after removing a task is a
different experiment.

## Upper bound and compulsory observations

Fill every unknown as success. All weights attaining the optimistic
minimum of each fit use only observed trajectories, including the
omitted trajectory. No completion can decrease a loss. No completion
changes the cost or replay of any of those optimizers. Therefore this
one optimistic calculation suffices.

The [direct check](../results/minimum-log/upper.json) uses a common
subdivision of 1,140 by 237 rectangles and scans the whole subdivision
after each deletion. The full set has minimum loss 215 at 23,439
weight pairs. Deletion minima are 213, 214 and 215 on 89, 40 and 510
tasks respectively. A total of 367,511 distinct pairs win at least
one of the 640 fits.

**Every path taken by any actual optimizer must appear in every
sufficient log.** Take an optimum and change only one absent label on
its actual trajectory. Changing the first outcome switches its loss
between zero and a positive integer. Changing a reached second outcome
changes it between one and two. For a retained task this changes
the optimum value or removes this weight from the set of winners.
For the omitted task the replay changes. The alternative completion
is permitted even when the modified label no longer represents a
physical filter. This proves necessity under the stated observation
model.

The union $M$ of winning trajectories contains **870 labels**.
Other labels may also be indispensable if they are needed to rule out
a rival. The 402 in the next calculation counts all requirements
beyond this union.
The checker derives the union by replaying a representative of each
winning cell. The paths are constant on a winning cell because the
partition contains the boundaries of every reached first path and
every reached retry. Only observed trajectories can win.

## A lower bound on every other log

Use the 34 rival policies, omissions and positive integer multipliers
$(\theta_r,i_r,\lambda_r)$ in the lower witness. Each rival is outside
the union of the winning sets. Write $m_i$ for the certified minimum
after deleting task $i$. The optimistic loss of a rival in **any**
sufficient log must reach $m_{i_r}+1$. Otherwise completing unknowns as
successes either lowers the minimum or introduces a new optimizer.
Consequently its total weighted optimistic loss over the 34 tests must
reach

$$
 B=\sum_r \lambda_r(m_{i_r}+1)=108696 .
$$

Consider one task $j$. Let $S$ be the additional labels of this task
in a competing log, beyond $M$. In the next expressions $z_p$ indicates
membership in $M\cup S$ on this task. Define $T_j$ as the successes
already verified in the 1,272 outcomes or the 151 audit successes.
These are facts about the true labels. A competing log need not contain
all of them. For a rival with paths $p,q$, use the following upper
bound on its optimistic contribution.

$$
 u_{jr}(S) =
 \boldsymbol{1}_{p\notin T_j}
 \left(z_p+\boldsymbol{1}_{q\notin T_j}z_p z_q\right).
$$

This grants every path of unknown outcome the full benefit of failing
if it is included. A known success can never add a failure, even when
it is left out. The product enforces the rule that a failed retry
counts only behind a disclosed first failure.

Charge 40 units per extra label. For each task independently calculate

$$
 H_j=\max_S\left[
 \sum_{r:i_r\ne j}\lambda_r u_{jr}(S)-40|S|\right].
$$

This maximum need only consider labels outside $M$ appearing in the
terms on that task. The largest such set has 12 elements. The
reader enumerates every subset using integer arithmetic and finds
$\sum_j H_j=92646$. For a log with $k$ extra labels, sum the upper
bounds over tasks and apply the necessary lower bound $B$.

$$
 108696\le 92646+40k,\qquad
 k\ge\left\lceil16050/40\right\rceil=402 .
$$

Thus even 1,271 labels fall short by ten weighted units. Adding 402
to 870 matches the sufficient log. Every inequality is checkable
without accepting a solver's status, objective or tolerance.

## How the certificate was found

The [search](../bench/minimum_log.py) independently starts from the
task specifications and fixed gains. It enumerates only reachable
paths and builds a 2,498 by 1,056 common subdivision with first and
retry outcomes on each task. It uses no scores from new test families.

Let $D$ be total loss, $d_i$ the loss on task $i$, $L$ the minimum
without deletion and $\Delta_i=L-m_i$. Including the undeleted fit,
the least excess over an optimum anywhere at a fixed weight is

$$
 D-L-\max(0,\max_i(d_i-\Delta_i)).
$$

The zero cells identify the paths of all winners. Exactly the same
expression with optimistic losses, keeping $L,\Delta_i$ fixed, finds
rivals that a proposed sublog has failed to rule out. This provides
a separation procedure without a constraint per weight and omission.

A success outside $M$ need never be kept. Its omission leaves the
optimistic loss unchanged and it is absent from every winning trajectory.
Relax one variable per failure outside $M$ to the interval $[0,1]$.
Bound a retry's product by both factors using a shared auxiliary variable.
The inequalities only need a lower bound on the resulting loss, so
each auxiliary can be set to the smaller factor. Solve the current
relaxation, add violated rivals from spatial tiles and repeat.
The numerical objective suggests a price of 40 when the dual multipliers
are converted to small integers. Only the checked inequalities above
matter to the proof.

A first unrestricted integer attempt reached its time limit without
an incumbent. Fixing the integral relaxed coordinates found a log of
1,273. Allowing any positive relaxed coordinate to change yielded
1,272. Both restricted problems were suggestions for finding witnesses.
The method has no general guarantee that its restricted search will
succeed. The final checker can also be used on a different log for
the same inputs. This dense, retrospective search has far larger
workspace and stronger information than the [static online index](grid-min.md).

### Check the two statements separately

With the packages in `requirements-verify.txt`, use these commands
from the project root.

```sh
python3 -I verification/minimum_log.py --upper-only
python3 -I verification/minimum_log.py
```

The first invocation reads only the retained file. The second uses
the separate lower witness after checking sufficiency. The counts refer
to one invocation each. The second invocation reads 1,423 path labels.
The trained model did not derive the lower bound. The proof comes from
examining which observations certify its search behavior.

## Which outcomes are indispensable?

The union of winning trajectories has size 870. **Exactly 18 more
outcomes** are individually necessary, for a total of 888. These
18 outcomes are used to rule out rivals. This is a separate question
from the minimum size. A minimal log must include all 888 plus a
further 384 outcomes. Dispensable here means that *some* sufficient
log omits the outcome. That other log need not have size 1,272.

The [erasure audit](../verification/indispensable.py) uses all
4,211 reachable labels, which it checks before classifying them.
It verifies that these labels cover the entire policy square.
A label is individually necessary precisely when deleting it from
that complete table leaves an insufficient log. This follows from
monotonicity of sufficiency upon disclosing more true labels.

A first failure that becomes unknown lowers optimistic loss by
the task's current cost. A reached retry failure that becomes
unknown lowers it by one. The loss on all other tasks stays fixed.
At a winning point any newly unresolved trajectory forces the
erased label. At any other point a new tie or better minimum is
possible exactly when the decrease reaches the least current
excess over an optimum, excluding the deletion of the affected
task itself. To exclude that deletion quickly, store the two
least excesses and the index of the first one. A loss can drop
by at most two through an omission and at most two through a
single erasure. Thus scanning only cells with $D\le L+4$ suffices.
The [classification](../results/minimum-log/indispensable.json)
retains a rival and an omission for each of the 18 additional
outcomes. The eligible set has 32,989 cells.

## A second lower witness

[Independent review](../reviews/minimum-review.md) suggested
removing two successes from the lower witness. This leaves 149
extra checks, a summed surplus of 92,653, and a three-unit deficit
at 1,271 observations. The number of outcomes needed to check this
shorter minimum proof is **1,421**. The independent reader reproduces
the result with the commands below. The first one uses only the
two explicitly specified evidence files. The second carries out the
separate full-table erasure classification.

```sh
python3 -I verification/minimum_log.py --retained results/minimum-log/retained.json \
  --lower results/minimum-log/shorter.json
python3 -I verification/indispensable.py
```

[Review dispositions](../reviews/minimum-disposition.md) ·
[Experiment histories](../results/minimum-log) ·
[Full discovery rerun](../tools/check-minimum.sh)
