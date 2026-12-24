# Five more tests, exactly

Take a generator with **4,294,967,296** possible weight pairs. It gets
two attempts to make a low-noise integer filter. After observing 1,683
distinct outcomes on 639 problems, we can prove the best training loss
and identify every tied optimizer. Which outcomes would also settle what
happens after removing any one problem?

**Five more outcomes are sufficient, and four cannot suffice** for the
specified log and policies. The active procedure obtained a certificate
with ten extra tests. We subsequently searched for shorter certificates
using additional evaluations. Five counts what the proof needs to
retain. Just **one** of the five is required in every sufficient
extension. The work of finding a minimum certificate was much larger.

[Data](../results/influence) · [Independent reader](../verification/five.py) ·
[Search procedure](../algofoundry/ledger.py) · [Underlying algorithm](trace-fit.md) ·
[Deletion identities](deletion.md)

## Exactly what is being counted

Use the 639 distinct [historical measurements](../results/correction-inputs.json).
The fixed pair of directions in the combined study are the initial
signed forecast and the constant preference for the alternative integer.
The corresponding repair priorities use the signed forecast contrast
and the distance contrast. Each weight is a 16-bit unsigned integer.
This is a separate fixed-direction experiment. The [46-weight learner](correction.md)
repeatedly changes the directions.

A query reveals the binary outcome of one complete path on one task.
Known features, the task and the log are available at no label cost.
Unseen outcomes are free binary variables in this **oracle model**.
All decisions in this particular experiment use features available
before an outcome, except for the decision to retry on failure.
A log must determine the minimum total number of failed attempts,
the set of **all** optimizing weights and the omitted-case outcome at
each optimum. This must hold after any single deletion and on the
undeleted set. Reusing a path within its task costs no further query.
A learner able to deduce labels by another physical argument has
more information than this oracle.

The [standalone starting file](../results/influence/starting.json)
contains only geometry, gain, task identifiers and binary observations.
Its observations consist of the first `first[i]` entries of
`traces[i]` in [the capped fit](../results/influence/short/combined.json)
for each task i, in [this order](../results/influence/full/combined.json).
Its ordered byte representation is pinned. The 1,683 outcomes settle
the undeleted minimum of 215 at 23,439
weight pairs. It costs an additional ten online queries to settle all
the removals with the [early rejection rule](../algofoundry/close_deletions.py).
The following proof optimizes the extension of **that fixed starting
log**. It does not minimize the starting log.

## A sufficient extension

Add these five failures to the starting log. Path digits encode the
nearest choice as zero and the alternative as one. The table reports
the exact weighted noise numerator before division by the gain.

| Task | Decisions | Price |
|---|---|---:|
| 1-017 | `01000` | 15,903 |
| missing-07-05-standard | `1110` | 2,786 |
| missing-07-05-standard | `1111` | 2,798 |
| missing-20-08-unequal | `0101010` | 172,674,348 |
| surface-04-08-shift | `0000100` | 498 |

[Verification](../verification/five.py) rebuilds the charts, conditional
means, decision scores and integer prices from the original response
equations. The bit depths are inputs to this check. A [separate
audit](../verification/correction.py) certifies them. Here the verifier
recomputes the two required forecast and distance contrasts in rational
arithmetic with ties to even at seven decimal places and in millionths.
It prices only the 1,688 authorized paths and then seals the price
function. It assumes every untested path succeeds.
It then subdivides the entire weight square by the observed decision
and repair boundaries. For each of the 640 fits the optimum in this
optimistic completion is attained only on fully observed trajectories,
including the omitted trial. Hence the optimum set and predictions
are identical for every completion. The reader deliberately performs
a direct scan of the common subdivision. The faster learner uses
a [static rectangle index](grid-min.md) and avoids building this table.

## Why four cannot suffice, before seeing any new answer

The lower bound holds for **every** assignment of the missing labels.
The argument uses neither the five extra answers above nor any other
new prices. It applies even to an adaptive procedure, on each completed
branch of its query history. The five rivals in the proof were found
during exploratory analysis.

Fix a deletion and let $D$ be its optimistic loss function at the
starting log. Let $U$ count the unresolved tasks at a weight, including
the omitted one. For a budget of $b$ extra outcomes define

$$
 L_b=\min_{\theta: U(\theta)\le b}D(\theta).
$$

Every optimizer must be fully settled in a sufficient extension.
Each unresolved task needs an observation of its own. Thus at least one
weight with $U\le b$ must attain the new minimum, which is therefore
at least $L_b$. A resolved full-data optimum guarantees a nonempty
set in this calculation.

Write $z_q=1$ if a proposed extension reveals the label of path q,
and zero otherwise. Include the task identifier in q. Set $z_q=1$
for starting observations. At a fixed weight pair the first path p
and the hypothetical retry q can both be computed before pricing p.
This last property holds for the directions studied here. The full
46-weight generator can depend on terminal feedback.

Consider the optimistic completion of a proposed extension, where
every remaining unknown succeeds. A known first success costs zero.
In every other case the contribution of a first failure is bounded
above by $z_p$. A known successful retry contributes zero. In all
other cases bound the second contribution by

$$
 z_p z_q \le z_r,\qquad r\in\{p,q\}.
$$

A zero or one is fixed in this calculation only when it follows from
the **starting** labels. Unseen labels can contribute at most as
much as failures. When just one factor is unknown use it for r.
If both are unknown use p in rows 1, 4, 5 and q in rows 2, 3.

For a particular challenger let $u$ be the number of unresolved
**retained** tasks at the starting log. Subtract the known contribution
$D$ from the linear upper bound above, leaving a nonnegative weighted
sum $A(z)$ over new observations only.

* If the challenger is excluded from the optimum, its optimistic
  loss given the extension must be at least $L_b+1$. Otherwise the
  all-success completion changes the minimum or the set of winners.
  Hence $A(z)\ge L_b+1-D$.
* If it is a winner, each of its $u$ retained tasks must have its first
  missing outcome revealed. Each such outcome has a coefficient of at
  least one in $A$. This includes cases where the revealed outcome
  is a success. Hence $A(z)\ge u$.

The necessary demand is $\min(u,L_b+1-D)$. Take $b=4$ and evaluate
the following five inequalities on the starting partition of
1,355 by 385 cells. In the second and third rows the lowest
optimistic value of 214 occurs only at weights requiring at least
45 and 297 new outcomes respectively. Thus both floors rise to 215.

| Weights | Omitted case | $u$ | $L_4$ | $D$ | Required | Multiplier |
|---|---|---:|---:|---:|---:|---:|
| (0, 11542) | 1-017 | 8 | 215 | 215 | 1 | 4 |
| (2285, 25538) | block-17-24-even | 46 | 215 | 214 | 2 | 2 |
| (10308, 55878) | 1-022 | 297 | 215 | 214 | 2 | 2 |
| (30302, 42363) | cycle-06-07-unequal | 524 | 214 | 214 | 1 | 1 |
| (46, 11542) | surface-04-07-standard | 1 | 215 | 215 | 1 | 4 |

Add the five necessary covering inequalities with the listed
multipliers. The demand is $4+4+4+1+4=17$. The coefficient of an
additional label is at most four. The reader finds 43 labels with
coefficient one, 900 with two, three with three and 61 with four.
Every other coefficient is zero. Four labels can supply at most 16.
This proves the lower bound with no additional challenger prices.

## Which test is unavoidable?

In the last row the unrestricted optimistic minimum already equals
215, so the required increase stays one at every budget. The last
inequality has a single possible contributor, `1-017 / 01000`.
Every sufficient extension must include it, even if allowed more
than five tests. An independent review found another sufficient
extension with just this one test in common with the first table.

| Task | Decisions | Price |
|---|---|---:|
| 0-031 | `111` | 8,125 |
| 1-017 | `01000` | 15,903 |
| 2-004 | `10001` | 22,140 |
| cycle-06-05-unequal | `0010` | 10,016 |
| cycle-10-04-unequal | `101` | 34,497 |

[Verification](../results/influence/five-review.json) checks this
extension on its own, on a subdivision with 1,358 by 387 cells.
Thus every other additional label is dispensable, even among minimum
extensions. Checking different witnesses uses separate sets of labels.
The 1,688 count applies to one run.

## A general way to find shorter logs

Start with a log settling the full fit and with the actual optimum
values for each deletion already known from a larger experiment.
Propose a set of extra labels, starting with none. Fit all deletions
on the optimistic completion and pick any unresolved minimizing
weight for each deletion. For each challenger, obtain its actual
outcomes and compare to the known optimum.

* A true optimizer must have all of its outcomes resolved. Require
  every missing label on its run.
* A nonoptimizer must be dislodged. Bound each product above by one
  of its factors, choosing the smaller at the current proposal.
  When the two are equal either one suffices. This gives a necessary
  linear covering inequality that the proposal violates.

Find a minimum-cardinality cover of the accumulated requirements.
Repeat until there is no challenger. Each round rules out the current
proposal. There are finitely many sets. At termination the necessary
lower bound matches a sufficient set. Cover search can be exponential.
This procedure has access to an archive of past evaluations and can
ask for new ones. It is a retrospective computation.

The [released solver](../results/influence/ledger.json) considered
four proposed extensions and inspected 3,082 distinct outcomes,
including the starting log. It made 7,376 calls counting repeated
requests. It found another five-element extension. Replace the fourth
row in the sufficient table by `cycle-10-04-unequal`, path `101`,
price 34,497. It also failed. The independent reader checks this set too.
The solver used known deletion minima and favored already tested labels
when choosing among equal contributions. Its work is additional to
the work of the first fit, and its count of distinct outcomes overlaps
that of the first fit.

## Other directions

These were selected retrospectively and use different score directions.
They measure the sensitivity of a fit to each observation. A single
active run retains the actual outcome log. A forward control sweeps
all reachable first and retry intervals, reserving the full path tree
as a separate comparison.

| Directions | Cases | Full path tree | Reachable | Fit only | Fit plus all deletions | Extra |
|---|---:|---:|---:|---:|---:|---:|
| Bias | 459 | 16,540 | 2,961 | 1,213 | 1,227 | 14 |
| Shape | 459 | 16,540 | 1,084 | 883 | 897 | 14 |
| Calibration | 180 | 8,928 | 268 | 267 | 267 | 0 |
| Retuning | 180 | 8,928 | 1,247 | 497 | 508 | 11 |
| Combined | 639 | 25,468 | 4,211 | 1,683 | 1,693 | 10 |

Bias uses the combined directions on the first five signal families.
Shape uses a square-plus-peak comparison as the other branch rule.
Calibration interpolates the initial policy and third checkpoint on
the two remaining families. Retuning uses the third checkpoint and
the constant challenger. All five fits match the forward control,
including counts for all tied minimizers. A fresh training run with a
new set of available directions can give a different result.

The extra tests column includes the retrospective improvement to
deletion search. The first version asked every unresolved task at a
challenging weight. Its combined total was 3,093. The newer version
takes any settled full-data optimizer as an upper bound for each
omission and abandons a challenged weight when its known retained
failures strictly exceed that bound for every relevant deletion.
Equality always keeps the candidate alive. The extra query cost
of this refinement ranges from zero to 14 across the five rows.
The code and raw CPU and elapsed times retain both runs. On
calibration, even checking every reachable outcome takes only one
more measurement than the active fit. Query savings can be small.

```sh
python3 -I verification/influence.py --root results/influence/full --short results/influence/short
python3 -I verification/five.py --lower-only
python3 -I verification/five.py
python3 -I verification/five.py --alternate
python3 -I verification/five.py --review
```

Use Python 3.12 and `requirements-verify.txt` installed in the active
environment. These commands are independent of the training package.

To regenerate every trial log, run `sh tools/reproduce.sh influence`.
This also replays the searches and checks all three extensions in
separate processes. [Review](../reviews/five-review.md) ·
[Changes and adversarial tests](../reviews/five-disposition.md)
