# Can an arbitrary tie order reverse the comparison?

Two learners are choosing tests on the **same** episode. Each ranks
the currently pending experiments. A tie is resolved by consulting a
fixed total order of test IDs. The same order applies to both
learners and remains in effect when their scores change. What is
the largest cost gap that any such order can support?

The [coding study](air-results.md) fixed the order in advance.
This retrospective question permits an adversary to choose it with
full knowledge of the outcomes. Giving each policy its own order
would answer a different question.

[Optimizer](../algofoundry/shared_ties.py) ·
[Every extremal witness](../results/experiment-order/ties.json) ·
[Independent query tree](../verification/air_ties.py) ·
[Complete sets of attainable differences](../results/experiment-order/ties-check.json)

## Failure traces

Assume each unanswered proposal has a binary outcome. For a fixed
set of disclosed failures the optimistic algorithm, potential offers
and numerical priorities are fixed. The pending offers
must be exactly the potential offers at that failure set minus
the already purchased successes. A success removes only itself.
It cannot suppress another unpaid offer, unlock another offer or
alter a score. This holds
for both a fixed linear ranking and a ranking that simulates the
effect of adding each candidate to the failure set. All stopping
conditions and inner ties stay fixed.

To enumerate histories offline ignore the order of successes.
At a given failure set, let $f$ be a potential next failure of largest
priority among the offered true failures. It can occur only if it
precedes all other failures tied with it. Record these directed
precedence edges and branch on $f$. The greedy priority need not
be constant over the whole path.

Each successful test $s$ offered with priority strictly higher than
$f$ must have been bought by that point. So must every remaining
offered success at a terminal step. Call these the forced successes.
For any other success, record as its trigger set $T_s$ the chosen
failures tied with it at a step where it was offered, ignoring prior
successful disclosures. A test is bought exactly when it precedes
**at least one** trigger. Indeed, on the first such step it must
already have been bought or be chosen before the next failure.
A tied success following every trigger and never forced cannot be
bought. If a success disappears from the offer set when the fit
changes, only the steps where it was offered are relevant.

The constraints on failures suffice to realize their path under
any extending total order. Between failures the offers can only
shrink by removal of successes. The next selected failure is
therefore the prescribed one. Charging each distinct success once
and each selected failure once gives the exact cost.

## Combine two paths

Fix one failure trace from each policy. To maximize the first cost
minus the second, start with the difference in numbers of failures
and forced successes. Take the union of the hard precedence edges
on failures. If this graph contains a cycle the paths cannot
coexist. Otherwise each success can be placed independently,
conditional on the order of failures. Successes have no mutual
constraints in this calculation.

* If the success has a nonempty conditional trigger set only in
  the first trace, place it early. Add one to the objective.
* If conditional only in the second, place it late.
* If conditional in both, it can earn an extra unit by following
  **all** second triggers and preceding **some** first trigger.
  Placing it last always attains zero. Thus impose the former
  condition as hard edges and reward the latter condition by one.
* Each unconditional payment has already been counted. A success
  with no triggers and no compulsory payment costs zero.

The remaining problem consists of directed hard edges and at most
one soft condition per vertex. Each soft condition asks that its
vertex precede at least one member of a specified set.

**Backward elimination.** Construct the order from the end. A hard
sink of the remaining graph can go last. If it has no soft condition,
or if its condition is already satisfied by the suffix, take it
immediately. Moving it to the end preserves all hard edges and its
own reward. Other conditions can only gain a later witness. If
every available sink would sacrifice a reward, branch over the sinks,
taking the best continuation. If there is no sink, reject the cycle.
Memoize on the remaining set, since its complement decides which
conditions already have a later witness. This proves exactness by
induction on the number of remaining vertices. The worst case is
exponential in the number of relevant tests. No polynomial-time
guarantee is asserted.

Maximize over compatible trace pairs and repeat in the other
direction. The emitted witness lists every test ID exactly once.
An ordinary step-by-step run of **both** policies under that order
must realize the claimed gap.

## Independent calculation and results

The second implementation follows actual purchases. When the top
priority group contains only successes, buy the whole group. If
it contains failures, enumerate the first purchased failure and
each subset of tied successes bought before it. Record the implied
strict inequalities and maintain transitive closure, rejecting
cycles. Carry the surviving order constraints from the first policy
into the second. Every partial order can be extended, so the leaves
give exactly the attainable costs. This calculation uses a separate
minimizer and never invokes the trace optimizer.

Across 84 episodes the first implementation reported 139 compatible
failure trace pairs. The second reached 252 leaves after branching
on purchases. In only six episodes could the gap vary. Summing sets
of attainable differences across episodes gives the following
**exact** intervals, including every integer in between.

| Trials for direct 4 minus trials for impact | Least | Registered | Greatest |
|---|---:|---:|---:|
| PM2.5 | 51 | 52 | 59 |
| Dew point | 14 | 15 | 15 |
| Both | 65 | 67 | 74 |

Episodes have disjoint IDs. Thus orders can be chosen independently
and concatenated into one global order. No statistical assumption
is needed for the table. The one-sided monthly sign-flip tail
favoring impact is also largest at the coordinatewise minimum.
For an observed vector $d$, a random sign flip reaches or exceeds
its sum exactly when the sum on the flipped subset is nonpositive.
Increasing any coordinate can only shrink that event. The adverse
tails for the two signals at the minimum are 0.000149 and 0.04632.
These reverse-direction diagnostics are exploratory. Combining
months in threes already raises the corresponding dew point tail
at the registered order to 0.06824.

For the comparison with checkpoint three, reuse both orders and
also put either true successes or true failures first within ties,
preserving the published order within each group. Choose among
these four orders separately in each episode, sharing the selected
order between the two policies. The resulting explicit costs for
direct 4 minus direct 3 include $-16$ and $20$, versus $-4$ in the
registered comparison. This is a demonstration of reversibility.
No exact endpoints are claimed for the checkpoint comparison.

Run `sh tools/check-air-ties.sh train` for both methods and the
[small permutation tests](../tests/test_shared_ties.py). The
retrospective optimization has access to the true failure sets.
These witnesses are unsuitable as inference policies.
