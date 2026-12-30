# Prospective experiment on learning which program to try

[Model card](../model/quiet-rank.md) ·
[Weights](../model/quiet-rank.zlib) ·
[Inputs](../results/quiet/inputs.txt) ·
[Controller code](../bench/quiet_agents.py) ·
[Independent reconstruction](../verification/quiet_panel.py)

## Question fixed before drawing the panel

A [learned local rule](routed-quiet.md) is universally safe for
comparisons that involve at most three events. For a new instrument,
can we find a stronger rule that handles **four**? A successful program
reduces by one the largest group that the decoder may have to ask
about, down to zero. It also removes the disjoint assignment search
when the number of nonquiet sites is two less than the number of events.

The hypothesis is that rewarding a correct program by the effort
it would save on a difficult source instance leads to fewer
experiments than rewarding every success equally. A second question
is whether earlier episodes help after the latest training block.
The previous negative trial on [calibration policies](response-results.md)
and the unrestricted three-term proof remain independent results.

This experiment tests a finite program selector under a specified
oracle. The representation, program library, verifier and rule
for eliminating contradicted programs are supplied. No comparison
with an unrestricted coding agent or with a large language model
is implied. A success would establish transfer inside this search
space. It would leave broader algorithmic invention unresolved.

## What has already been seen

The learner used the 254 solvable signed instruments with two, three
and four events from the [previous course](../model/routed-quiet.md).
There are 61 distinct sets of requirements after projection onto the
new grammar. The same first program tops the value and frequency
models after the last stage. Their later rankings differ. The
two-event model's first choice also matches the initial rule.
All training results, earlier examples, the four-event diagnostic
fixtures and theoretical constructions for larger inputs are exposed.
The controller fixtures include a common rival cycle and the signed
reversal. A separate generator smoke test uses nine events with a
public fixture seed. It never runs a controller on those instruments.

Before the freeze the last-only and cumulative policies used the
same total calls on the four-event development course. We constructed
an explicit five-event diagnostic case with eight solutions. Two
additional symbols come from masks $(2,6,7)$ and $(8,11)$. With
the first counterexample $(0,0,0,1,0,0)$ and the remaining comparisons
in lexicographic order, the cumulative policy takes three trials and
the last-only policy takes four. Both first propose the same program.
We included nested groups in the Drop generator to permit this type
of distinction. This example and its constraint set are excluded
from primary scoring. It gives no estimate of how common this is.

The scored test uses five to eight events. Its source alphabets are
created by four new procedures. These share the routing model and
feature grammar with the training tasks. The procedures are visible
to the designer and were chosen for this experiment. The individual
draws will be made only after the code and hypothesis are committed
and the seed is recorded. The seed is public and deterministic.
The procedure is reproducible but cannot prove what a designer has
privately seen.

## Instrument design

Every nonempty subset has its own private nonquiet symbol. The
empty subset emits quiet. Up to one nonempty group of nuisances
can also emit quiet. At each of four event counts use eight draws
per family, numbered from zero. The optional group has size given
by the draw number modulo four, with zero meaning absent. Each
family creates additional symbols with the following causes.

| Family | Mechanism |
|:---|:---|
| Drop | One marked subset shares a reading with one or two nested nonempty unmarked subgroups. |
| Exchange | A marked and an unmarked subset share a nuisance but include different other events. |
| Triangle | Three causes share a reading. In some proposals every marked cause intersects every unmarked one even though the three have no common event. |
| Bucket | Causes sharing a chosen nuisance and an integer load bin share a reading. Loads are sums of event-specific positive integers. |

Only causes of sizes one to three are proposed for these shared
symbols. The [generator](../bench/quiet_targets.py) requests one
through four extra symbols, each count twice per family and order.
It tries at most 96 proposals in total. It rejects duplicate groups,
groups without both marked and unmarked causes and groups that
would admit a collision between two histories with different
marked locations. Include underfilled books. Never filter by a
program's performance or by existence of a solution in the grammar.

Use all $4\times4\times8=128$ instruments in the journal. The
[checker](../verification/quiet_worlds.py) independently looks for
a conflicting pair of complete routings. It checks solvability
even for instruments for which this program library is insufficient.

## Paid observations

A program is a primitive, nonzero integer vector in $[-2,2]^6$.
The greatest common divisor is one. Each term tests whether a
symbol can be emitted by a subset of a given size with or without
the mark. The coordinates are marked then unmarked for sizes one,
two and three. There are 14,896 programs in the library.

The experiment presents no readings, instrument identifier, family,
event count, seed or hidden table to a controller. A trial submits
one program. The verifier considers every pair of disjoint nonempty
causes with one containing A and at most four events in their union.
For all possible nonquiet symbols at the two sites, subtract the
rival's six binary features from the winner's. Remove repeated
differences. Passing requires a strictly positive inner product
for each remaining difference. This is necessary for the specified
pair property because any such pair can be placed on two sites
with the remaining events elsewhere. It is sufficient for the
stronger fallback by the same counting argument as the original
[decoder](routed-quiet.md).

Each query returns success or the first failed six-entry difference
in a fixed hidden order. This is a separate seeded shuffle for
each book. It stays fixed for all methods and proposals on that
book. The complete set of differences is checked on every trial.
There is no cost-free final answer. Only a submitted, accepted
program counts as a discovery. Each method starts anew per book
with a hard budget of **eight** submissions. All feedback-aware
methods discard every candidate failing any returned difference.
They stop on acceptance, exhaustion of the candidate set or the
budget. A method may still be undecided when the budget expires.
No method trains on previous test instruments.

The scarce resource being matched is full verification calls.
Computation and memory can differ and must be reported separately.
The full table of feasible actions is used by the harness for scoring
only. Controllers operate in the same interpreter through a narrow
callback. The separation is auditable source code, with no claim of
an adversarial sandbox.

For storage accounting use one signed byte per coefficient,
one bit per candidate in each survivor or lookup mask, and a
two-byte index per stored comparison. A policy stores one full
mask per score bucket in order. Retrieval also stores one
solution mask, a two-byte length and the comparison indices for
each feasible source set. Report shared actions and the 729
reply masks separately. This is a fixed logical representation.
It excludes interpreter overhead, code, temporary workspaces
and inputs. It does not estimate peak resident memory.

## Fifteen policies

A common tie order minimizes the sum of absolute coefficients, then
uses lexicographic order after negating the marked coordinates.
The default strategy takes the highest ranked surviving program.

| Identifier | Choice |
|:---|:---|
| `initial` | Common tie order only. |
| `after2`, `after3`, `after4` | Cumulative value weights after each course block. The last is the primary method. |
| `frequency` | One vote per solved training instrument, using all blocks. |
| `last` | Value weights using only the last block. |
| `scrambled` | Look up the final value of a cyclically shifted coefficient vector. |
| `local` | Least absolute distance to the three-term universal score, padded with zeros. |
| `alternating` | Least absolute distance to alternating $+1,-1$ from the marked coordinate onward. |
| `random` | Single fixed permutation, with feedback and seed 192831. |
| `blind` | First eight programs in final value order, ignoring failures except to avoid resubmission. Stop on acceptance. |
| `minimax` | Minimize the worst number of survivors after any one failed ternary comparison. Break ties by the common order. |
| `minimax_vote` | Same one-step minimax objective, then frequency and common order. |
| `memory` | Look up a solvable source constraint set with maximum positive overlap with failures and some surviving solution. Prefer the more restrictive set and then the earliest consistent source program. Back off to frequency if no overlap qualifies. |
| `informed` | Start with the 644 programs obeying all six comparisons between private symbols, then use minimax with common tie order. This exploits a public property of the generator. |

For minimax a reply $d$ leaves the subset of the current candidates
satisfying $d$. A candidate can cap the largest reply set at $b$
exactly when it passes all replies leaving more than $b$ candidates.
The controller intersects level sets in decreasing order. The
checker uses binary search over $b$. All 729 ternary replies are
considered, including some that need never arise in this domain.
This gives a strong finite-game control with a one-step objective.

## Primary decision

Use the set of required differences to define an instance. In
family, event count and draw order keep the first occurrence of
each distinct set absent from the [exposure inventory](../results/quiet/exposed.json).
The [inventory builder](../bench/quiet_exposed.py) covers the signed
course, explicit controller and generator fixtures, finite lower-bound
examples and earlier arithmetic sweeps including ambiguous cases.
Its 521 distinct sets form an operational exclusion list. Membership
is by the entire set of differences and ignores feedback order.
This excludes a larger instrument that induces the same test as a
smaller fixture. It cannot detect every mathematical equivalence
or rule out all overlap with other literature.

For the primary comparison
use only those with a solution in the library, certified by complete
enumeration. This filter is independent of all proposals. Report
the infeasible cases separately. Also report all feasible books
including repetitions, each family's contribution to the primary
set and the stricter subset with at least one difference absent
from the entire inventory. The joint set can be new even if every
individual comparison has appeared.

For each eligible instrument the cost is the trial number of the
first accepted program, or **nine** if there is no acceptance
within eight trials. Nine is a penalty, not an executed trial.
Sum costs without weighting. A positive central result requires
every family to contribute an eligible instance, strictly decreasing
totals from `initial` through `after2`, `after3` and `after4`, and a
strictly lower total for `after4` than for every other policy,
including `last` and `frequency`. Ties fail the stated criterion.
No earlier conclusion will be revised by changing the primary
cohort, loss or controls after inspection.

For every cohort report first-try successes, total successes,
penalized cost, actual calls and refutations in that order. On the
primary cohort report how many proposal paths differ from `after4`,
how often `after4` costs less, and how often it costs more. An
identical path gives no opportunity to separate two policies.
Report total process time for all instruments by method separately
from shared setup. The harness rotates the starting method on each
book. No timing threshold is part of the decision. These are finite
comparisons for a designed panel. There is no population sampling
claim and no significance threshold.

## Chronology and replay

The [inventory](../results/quiet/inputs.txt) includes the model,
training trace, code, protocol and checks. Use the full SHA of
the commit that adds this protocol as the seed. A separate
registration commit must record the seed and all input digests
on the existing branch before any test run. The recording command
checks these conditions and appends each result once. An interrupted
run may continue only from a complete, verified prefix of the same
journal. A discrepancy or malformed prefix invalidates the attempt.
The first complete observation stands.

Run `sh tools/check-quiet-rank.sh` and `sh tools/check-quiet-trial.sh`
for training and development checks. After publication run
`sh tools/check-quiet-panel.sh` to reconstruct all cases, choices
and scores. The offline replay checks source digests. With the
original Git history, `python3 -IBu tools/quiet_lock.py` also
checks chronology. For new process measurements use
`python3 -IBu bench/quiet_panel.py --measure`. Use Python 3.12.
No network is used by replay.
