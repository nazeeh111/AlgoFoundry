# How much can one bad suggestion cost?

After training, the [one-vote solver](quiet-balance.md) has a better
worst case than uniform greedy search. Yet it can spend six calls
on an instrument its predecessor solves in two. Can we keep the
optimal worst case and bound the harm **on each instrument**?

**Yes. One extra call is necessary and sufficient.** We can also
save four calls. Both extremes occur on physical instances of this
mathematical model with four labeled events. The result is about
paid proposals. Extra computation and four stored decisions are
part of the cost of this new search procedure.

[Run it](../algofoundry/quiet_guard.py) ·
[Rebuild the correction](../bench/guard_fit.py) ·
[Verify the theorem](../verification/quiet_guard.py) ·
[Replay the examples](../bench/guard_eval.py)

## What is guaranteed?

Use the [private-symbol problem](quiet-game.md) with at least four
events. An unknown instrument routes the events to sites and reports
a symbol at each site. All nonempty subsets have a private nonquiet
symbol. A shared symbol can have more than one possible cause.
Locating the marked event must always be possible.

A proposed program gives a linear score on six yes-or-no flags.
These say whether a symbol could come from a marked or unmarked
subset of each size from one through three. A verifier tests every
comparison between a marked site and a nonquiet rival involving at
most four events in total. It accepts if every required inequality is
strict, otherwise it returns one failed difference. A feasible
instrument has at least one solution in the fixed library of 14,896
primitive vectors. An infeasible one can still admit another decoder.

Choose a reference $B$ before solving an instance. Use uniform
greedy search or the greedy solver trained on the last block only.
The ties are fixed by program order. The corresponding guarded
solver $G_B$ has two guarantees.

* For arbitrary truthful replies on one instrument, $G_B$ finds an
  accepted program or proves infeasibility within seven submissions.
* On a feasible instrument with a common fixed priority order on the
  required differences, each verifier returns the first one that
  fails. Counting acceptance in the cost $C$, we have

$$
 -1 \le C(B)-C(G_B) \le 4.
$$

Both endpoints are attained for each choice of $B$. This compares
against the selected reference. Choosing the cheaper reference
after seeing an instance would be a different benchmark.

The [original lower bound](quiet-game.md) makes seven optimal.
Among all deterministic solvers with this guarantee, **none can
avoid every loss** relative to $B$. Consider two four-event instruments
in [the original certificate](../results/routed/game-witnesses.zlib),
using zero-based indices. Book 1 has only solution 14512. Since $B$
finds it in one call, a solver that never loses must open with 14512.
Book 13 permits rejection 280 and has only solution 11312, which
$B$ proposes next. The solver is therefore also forced to propose
11312 here. Now the [eight-call obstruction](quiet-balance.md#why-uniform-greed-costs-eight)
applies. After replies 280 and 579 there are five more possible
forced rejections on feasible books, even with unrestricted
continuation. This gives a single fixed order for each resulting
witness. The lower bound uses no knowledge of a particular
implementation of the guard.

## The algorithm

An envelope is a set of differences that might be present if a
particular program were correct. The 75 maximal envelopes cover
all feasible instruments. Start with all of them. After a rejection
$r$, intersect the surviving set with $V_r$, the envelopes containing
$r$. An empty intersection proves infeasibility. With one survivor
left, the program representing it either succeeds or proves
infeasibility in one call. See [the definitions of the three kinds
of integer identifiers](quiet-balance.md#the-problem-and-the-algorithm).

Follow $B$ unless the first failure is **280**. This is the only
first reply from which the reference can take seven more calls.
Ask the [trained greedy solver](../model/quiet-balance.md) for
one proposal on the remaining 20 envelopes. It gives 8444. Pay for
this second proposal. Acceptance finishes the search. If rejected,
save the answer $e$ and proceed as follows.

1. **For $e\ne576$, resume the reference.** Keep its state separately
   from the actual set. Update both on further paid rejections.
   When the reference asks for 8444, advance its state with the saved
   rejection, for free. A different proposal already contradicted by
   $e$ can still reveal another, earlier failure and costs a call.
   After six paid rejections, use the actual singleton's representative.
2. **For $e=576$, skip proposal 11312.** Run the reference's greedy
   rule directly on the actual set, with the four changes below.

In both cases stop immediately if the actual set becomes empty.
The branch-specific changes are the same for both references.

| Surviving envelope indices | Greedy proposal | Corrected proposal |
|:---|---:|---:|
| 5, 40 | 5192 | 11345 |
| 5, 19, 40 | 5192 | 11345 |
| 58, 69 | 13558 | 14514 |
| 40, 58, 69 | 14514 | 11345 |

### Why replay works and where it breaks

Before a last-call override, replay simulates the exact reference
sequence on a common order. The extra proposal costs at most one.
If 8444 itself solves at call two, every possible rejection of
11312 on this book leads the reference directly to 8444, so the
reference costs at most three.

The [independent check](../verification/quiet_guard.py) expands
every possible reference failure retaining a nonempty actual set,
without imposing an order. Outside the exceptional branch, all
8,359 surviving prefixes of six paid rejections leave one envelope.
In 8,005 cases the reference has failed five times, in 354 it has
failed six times including the cached reply. Thus its cost on a
common feasible instance is at least six. The guarded solver finishes
by seven and the reference by eight. Whenever a nonempty branch
would become empty the last paid rejection already proves infeasibility.

For reply 576, the naive simulation can leave two envelopes after six
calls. This is a real obstruction. Books 65 and 96 both permit the
priority prefix $280,576,256,294,318$. Naive insertion and replay
produce the following identical history.

| Paid call | 1 | 2 | 3 | 4 | 5 | 6 |
|:---|---:|---:|---:|---:|---:|---:|
| Program | 14512 | 8444 | 11312 | 11313 | 5174 | 5192 |
| Reply | 280 | 576 | 576 | 256 | 294 | 318 |

The sole solutions are 11345 and 8449 respectively. No seventh
proposal can work on both.

### How the four decisions were discovered

We specified an insertion, a cache and a deadline, then used
[finite search](../bench/guard_fit.py) to find the exceptional
reply and synthesize its continuation. This step uses the known
grammar. It has no access to a test book. Consider each reference
path of cost $k\le5$ as a promise to finish by $k+1$ whenever it
could be running on the same input. For $k\ge6$ the absolute
seven-call bound already suffices.

Rejection 576 fails 11312 too. If the reference instead receives
an earlier failure, it must pass 8444 and overlap the actual
surviving envelopes. The only possibilities are 255, 256, 257 and
579. For each, the next reference proposal is 8444 and receives
576. Completing these starts gives 1, 16 and 137 possible reference
paths of costs three, four and five, respectively.

The planner tracks the remaining budget, surviving envelopes,
programs consistent with observed comparisons and a set of active
promises. It retains a promise only if its winning proposal passes
the new rejection, its support overlaps the rejection and a proposal
used on both paths received the same reply. These tests can leave
extra promises. For each candidate, every possible rejection with
nonempty support must admit continuation before any active deadline.
Prefer the reference when possible, then minimize the largest
surviving count and break ties by program order.

The selected policy visits 368 combinations of these variables
and departs from the reference at 44 of them. At each affected
envelope set the nondefault choices agree. Applying those changes
even where the default was originally selected produces a smaller
policy. The planner verifies this merged policy again. Four changes
suffice. No minimality of this representation is claimed.

### A second proof without the planner's promises

The checker rebuilds the envelopes and greedy choices in a different
program order with independent code. It expands the entire corrected
branch, including all 542 nodes where a feasible search might stop,
and finds a maximum of seven calls. For comparison it expands the
reference from reply 280, considering acceptance at every node.

Match paths whose costs would violate either endpoint. Their sets
must overlap and both final programs must pass every rejection on
either path. For a proposal $w$ receiving $r$, put $r$ before every
other observed difference that $w$ fails. All such constraints must
admit a common total order. Each remaining candidate violation
contains a cycle. This test only needs necessary conditions for a
common instance. It never assumes that abstract transcripts can all
be realized.

## Real examples and limits

The [complete records](../results/routed/guard-use.json) identify
the source certificate, priority prefix and every paid call.
Finish each prefix by increasing code. The following costs apply
to both references.

| Certificate and book | Priority prefix | Reference | Guard |
|:---|:---|---:|---:|
| Original 13 | 280, 317, 316, 279, 352 | 2 | 3 |
| [Balance](../results/routed/balance-proof.zlib) 16 | 280, 255, 576, 353, 294, 288 | 7 | 3 |
| Original 65 | 280, 255, 576, 256, 294, 318 | 4 | 5 |
| Original 65 | 280, 579, 576, 256, 294, 318 | 8 | 5 |
| Original 96 | 280, 576, 256, 294, 318 | 6 | 6 |

On the third row, skipping 11312 without the four changes costs
seven. On the last book we can also break the relative guarantee
with a common deterministic but proposal-dependent verifier.
Give 11312 reply 292 and 8444 reply 576. Both proposals fail
both replies, so these choices conflict in a single priority order.
The full example gives four calls against six. The seven-call
guarantee still holds.

On 212 deliberately adverse paths from the balance certificate,
each reference spent 1,211 calls, each guard 1,070, and the
unguarded learned solver 1,016. The guarded method ties the
reference 87 times, saves one call 117 times and saves three
calls eight times. The original 42 exposed primary tasks still
cost **64** for every one of these methods. Neither evaluation
estimates the benefit on a fresh population.

The 152-byte learned prior supplies one move. The 142-byte
[compiled configuration](../model/quiet-guard.json) stores the
two branch labels, four changes and the late reference's shift.
The same recommendation could be hardcoded. The proof isolates
the value of a correction to search, independently of how the
proposal arose. It does not establish a general advantage of
learned weights over hand design.

## Run locally

From the root with Python 3.12, the following example uses the
real priority order for book 65.

```python
from algofoundry.quiet_guard import load
from bench.balance_eval import path_order, submit
from verification.quiet_game import read

book = read()[1]["books"][65]
order = path_order([280, 255, 576, 256, 294, 318], book)
guard = load("uniform")
for solver in (guard.reference, guard):
    decision, calls = submit(solver, order)
    print(calls)
```

Run `sh tools/check-quiet-guard.sh` to regenerate the weights
and corrections in memory, verify the bounds, replay deployments
and run the regression tests. The runtime API takes a callback
that returns one failed six-entry difference or `None` for acceptance.
The model and proof files are read-only inputs to these checks.
