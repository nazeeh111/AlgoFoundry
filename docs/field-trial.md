# Does learning across instruments improve program discovery?

## Precommitted measurement study

Can a designer learn which certified proposal to make by protecting its
weakest training family? We will ask for an actual six-coefficient program
on a hidden instrument. A success is an accepted proposal, charged like
any other. The [previous panel](quiet-trial.md) is now development data.
No test instrument updates any weights, ranking or training archive.

This experiment follows the [one-vote proof](quiet-balance.md) and the
[one-call loss bound](quiet-guard.md). Those results concern maxima.
Here we test **total cost on unseen systems of measurements**. The four
measurement procedures are new to this study. The vocabulary of programs,
the routing problem and its certification algorithm remain shared. This
cannot establish general algorithmic invention or superiority to language
agents. It can distinguish what is transferred by weights, planning and
access to examples within this class.

[Model](../model/quiet-field.md) · [Training](../bench/field_fit.py) ·
[Controller interface](../bench/field_solvers.py) ·
[Generator](../bench/field_sensors.py) · [Audit](../verification/field.py)

## What the designer and learner have seen

The signed course has 254 tasks. We next use the 42 distinct, feasible,
previously unseen primary tasks from the earlier trial, in its original
order. The four families are Drop, Exchange, Triangle and Bucket, with
5, 11, 7 and 19 examples. The designers also know the earlier results,
proof examples and diagnostics.

Development experiments included counts of solved tasks, counts of
errors on individual inequalities, elimination of implied inequalities,
emphasis on rare successes, sequential coverage, pooled and worst-family
rankings, short decision trees, direct rankings and approximate additive
fits to the rankings. The short-tree restriction helped the simple
success counts in leave-one-family-out development. The additive fits
were weak. We chose a criterion that can preserve a smaller family's
evidence and use exact integer updates.

Holding out one of the four symbolic families in turn, fitting on the
other three and using the same minimum-depth planner gave these costs
on the held-out development tasks. All columns are subject to selection
bias. The [development file](../results/routed/field-dev.json) and
training command regenerate this comparison. The no-signed control here
also uses the three remaining symbolic families.

| Training priority | Drop | Exchange | Triangle | Bucket | Total |
|:---|---:|---:|---:|---:|---:|
| No training | 12 | 23 | 21 | 37 | 93 |
| Signed only | 8 | 13 | 16 | 25 | 62 |
| Worst family, then counts and signed | 7 | 12 | 11 | 27 | 57 |
| Worst family without signed | 7 | 12 | 11 | 27 | 57 |
| Total hits, then signed | 7 | 12 | 11 | 36 | 66 |
| Total hits without signed | 7 | 12 | 11 | 27 | 57 |

The last four rows are closely matched. Signed experience can hurt.
There is no established gain from the proposed training rule over
the strongest competing priorities.

## Proposed mechanism and alternatives

For the [hidden comparison game](quiet-game.md), let $S$ be the surviving
set of envelopes and $V_d$ the envelopes that contain a failed
comparison $d$. A program is safe with $b$ calls available if each
of its possible failures leaves an empty set $S\cap V_d$ or a state
solvable in $b-1$ calls. A nonempty state is unsolvable at budget zero.
Choose the least feasible $b$, then the highest ranked safe program.
A nonempty successor has a strictly smaller depth. The original
worst-case proof gives seven calls at the initial state.

Training credits all 644 private-compatible proposals on each task.
The learned priority compares the following quantities in order,
preferring larger values.

1. Minimum empirical success fraction across the symbolic families seen.
2. Total hits on the symbolic tasks.
3. Total hits on the earlier signed course.

Remaining ties use the [common program order](quiet-balance.md#the-problem-and-the-algorithm).
An entire training family can change one choice at a future state without
being retrievable at test time. This is a group robustness criterion on
training hits. It does not minimize the true discovery cost on arbitrary
distributions.

The 34 controllers are fixed before the draw. They receive a verifier
callback only. No identifiers, sensor parameters, number of events,
truth tables or program labels are passed. They share a Python process
with the harness. Source inspection and independent replay are the
isolation measures. There is no hostile-code sandbox.

| Controller | Definition |
|:---|:---|
| `plain` | Minimum-depth planner with the common order. |
| `signed` | Same planner, with the 644 signed counts only. |
| `pair` | Add Drop and Exchange in the specified ranking. |
| `field` | Add Triangle and Bucket. This is the primary trained model. |
| `latest` | Bucket hits only, with the same planner. |
| `symbolic` | All four symbolic families, removing the signed counts. |
| `pooled` | Remove the minimum fraction, retaining total and signed hits. |
| `clean_pool` | Total symbolic hits alone. |
| `permuted` | Use the next candidate's fitted counts cyclically in common order. |
| `fixed_open` | Use the trained opening, then the common order alone on safe proposals. |
| `unplanned` | Use the same trained priorities among all 644 proposals still consistent with failures, with no depth planning. |
| `archive` | At each minimum-depth choice, retrieve a source task with maximum positive overlap with failures and at least one safe solution. Prefer fewer private-compatible solutions, then the earliest safe hit. Fall back to the full ranking. |
| `uniform`, `late`, `learned` | The frozen [greedy methods](quiet-balance.md) with uniform, final signed block and cumulative signed weights. The pooled signed vote has the same weights as `late`. |
| `guard_uniform`, `guard_late` | [Guarded methods](quiet-guard.md) for those two references. |
| `depth_trained`, `depth_frequency` | Previous frozen minimum-depth models with value and frequency priorities trained on the signed course. |
| 15 historical policies | The original [registered definitions](quiet-trial.md#fifteen-policies), including earlier checkpoints, retrieval, minimax, random order, hand scores and the feedback-blind policy. |

Performance ties, including any policies that happen to agree, count
against a strict superiority claim.

## Four unseen measurement procedures

Use 6, 8 and 10 labeled events. Bit zero designates the marked event.
Every nonempty subset can emit a separate private nonquiet symbol.
An empty site emits quiet. There are at least as many sites as events.
These are simulated channels with integer readings. They have no field
measurements or direct evidence of an advantage in physical hardware.

Each instrument draws three distinct **triggers** uniformly without
replacement from the nonmarked events. For each trigger draw independent
parameters for every event, with the distributions below. Whenever a
subset contains the trigger and has size at most three, the site can also
report the channel identifier and its quantized readout on that subset.
A reading of zero on a tagged channel is distinct from quiet. Each
channel uses one joint set of parameters for all subsets. Omit readouts
with just one possible cause since the corresponding private symbol
already supplies its profile.

All integer ranges below are inclusive and uniform. Division before
taking a floor always rounds down, including negative responses.

* **Pulse.** Choose a time from 0 through 5 and an amplitude from
  $-3,-2,-1,1,2,3$. Convolve the signed impulses with the causal filter
  $(1,2,3,2,1)$. Read output times 4 and 5. Divide each by 3 and floor.
* **Ring.** Choose one of seven nodes and a positive mass from 1 to 4.
  Apply two synchronous updates, replacing each node by twice its
  value plus both neighbors. Read nodes 0 and 2, dividing each by 4
  and flooring.
* **Packet.** Each event has a size from 1 to 12 and a repetition count
  from 1 to 3. Read total repeated size divided by 5 and total packet
  count divided by 2, both floored.
* **Tree.** Choose one of eight leaves and an integer load from 1 to 9.
  Form sibling pairs starting with leaves 0 and 1. Read total load
  divided by 4 and maximum sibling-pair load divided by 3, both floored.

Process triggers in draw order. Enable a whole channel only if it leaves
the mark identifiable. Keep every instrument including those with
disabled or uninformative channels. The generator never looks for
a program before making this decision.

**Why the collision test is exact.** Compare two routings with identical
outputs. If the marked locations differ, two sites exchange marked and
unmarked roles. Every site with unequal causes uses one of the three
trigger events in both routings. No event can be consumed twice on the
same side, leaving room for at most one more unequal pair. Equal pairs
can be deferred and all unused events assigned identically at the end.
For the third site the exclusive events on each side must be precisely
the other side's current excess, and its common events must still be
unused. The generator indexes pairs by those excesses. The independent
checker searches complete paired histories with no three-site shortcut.

## Sampling and scoring

Generate 24 draws at each size in the order Pulse, Ring, Packet, Tree,
then increasing event count, then draw numbers 0 through 23. There are
288 instruments. Use the published plan commit as the seed and separate
streams for parameters and priority. The [generator](../bench/field_sensors.py)
specifies the Python 3.12 draws, using SHA-256 of canonical JSON encoded
as UTF-8 with a final newline. The stream keys include the study label,
seed, instrument key and channel name. The only generator fixtures used
for development have four events and a separate fixed seed.

On each instrument use all required differences defined by the
[original trial](quiet-trial.md#paid-observations). Each trial submits a
primitive integer vector in $[-2,2]^6$ and tests all differences. Accept
if every dot product is positive, otherwise return the first failed
difference in a fixed hidden shuffle. Repeat all evaluations from scratch
under the reverse order. A method has **eight paid submissions** per
instrument and order, including acceptance and deliberately redundant
submissions. Unused calls do not transfer. Use loss equal to the first
acceptance time or nine if absent. A proof of infeasibility has no
acceptance. Report actual calls and refutations separately. No stopping
on promising totals, new draw or private test adaptation is allowed.

Match verifier calls. Record process nanoseconds by
method including verification, rotate execution order and report shared
initialization separately. The shared caches contain deterministic
grammar calculations such as the solution mask for a single direction
or the safe actions at a state. They contain no trial outcomes or learned
decisions from the test. Timings can benefit from a warm cache.
Report model file sizes, table dimensions and memory of the retrieval
archive separately. This is a finite agent comparison under matched
oracle access, with unequal computation and storage.

### What counts as new?

The [exposure inventory](../results/field/exposed.zlib) contains 1,609
distinct sets before normalization. It covers the 521 earlier exclusions,
the complete earlier panel, the two-, three- and four-event signed
censuses, game and balance proof examples, and explicit fixtures.
Give historical examples the six mandatory private comparisons before
testing membership. Use the first occurrence of each new complete
set, irrespective of reply order. The primary cohort consists of these
new systems having at least one solution by exhaustive enumeration.

For the stricter cohort, additionally require that the full set of
accepted programs is absent among normalized exposures, and retain
only its first occurrence. Also report cases with an individually
new difference, new infeasible systems, the four family contributions,
all feasible draws with repetitions and all draws. These exclusions
cannot address all possible theoretical equivalences. The generator
procedures and the shared language are public to the designer.

### Decision before testing

A positive central result requires **all four conditions in both
verifier orders**, with the same included cases in each.

1. Each family contributes at least one primary case.
2. Primary summed losses strictly decrease from `plain` to `signed` to
   `pair` to `field`.
3. The final model strictly beats every other controller by that total.
4. The stricter cohort is nonempty and the final model beats `plain`,
   `signed`, `pair` and `latest` on that cohort.

This conjunction is a reproducible descriptive decision on the finite
panel. The reversed order tests sensitivity to priority on the
same cases. Report the full matrix even if the criterion fails.
There is no population significance claim or post hoc redefinition.

## Reproduction and history

The [lock](../tools/field_lock.py) requires a plan revision immediately
following the guard study, a second revision containing only the
registration and a third for observations. The input list includes this
plan, weights, training, generator, code, verifier and exposure inventory.
The recording path appends each complete instrument with a flush and
filesystem sync to a local recovery journal. Resumption first verifies
its prefix. The public compressed record contains the same header and
rows. The digest covers the trigger identities, all event parameters
including disabled channels, the enable decisions and retained alias groups.

Before publication of the observations, run `sh tools/check-field-plan.sh`
for the four-event checks. After their publication use
`sh tools/check-field.sh` to retrain, replay the entire panel and
independently check the results. `python3 -IBu tools/field_lock.py`
checks the Git history from a full project checkout. No recording
command is needed to reproduce the study.
