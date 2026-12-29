# Prospective test of a learned calibration policy

This plan freezes the [trained policy](../model/response.md), all
control methods, generators, checks and decisions before generating
the scored matrices. The question is whether the weights enable a
new discovery with fewer paid observations. Every method receives the
same input, observation API and compiler. Two methods can eventually
produce the same program yet pay different amounts to find it.

[Training checkpoint](https://github.com/nazeeh111/AlgoFoundry/commit/9587099ae411497550946f9781941c83469c2f3d) ·
[Input manifest](../results/response-test/inputs.txt) ·
[Evaluation](../bench/response_panel.py) ·
[Independent reconstruction](../verification/response_panel.py) ·
[Decision code](../tools/response_report.py)

## What is new

A unit lower triangular matrix $B$ has rows $B_t$ for times $0$ through
$n$. An instrument gives its exact terminal row $B_n$. For a chosen
$t<n$, a purchase returns $B_t$. The physical inputs $Z_i$ to future
programs remain hidden during design. Each $Y_t=\sum_i B_{ti} Z_i$ has
one active channel and an integer amplitude in $\{-2,-1,1,2\}$.
The program must identify the final active channel on **every** such
input. A site read means an entire $Z_i$ during execution. A row
purchase during design includes its full coefficient vector. The two
units are reported separately.

The rule for combining two responses and the feature representation
are supplied. The trained policy chooses an observation, the compiler
discovers an actual executable filter and the certificate covers all
legal inputs. This is a controlled search within a fixed class. It
does not test whether the learner invents the observation interface.

We used orders 7 through 44 for training and pilot searches. A
reflected boundary evolution was also analyzed at larger orders,
including the 13 illustrative cases. All are exposed. The scored
instruments have different generating mechanisms from the fitting
blocks. Some share recurrences or motifs with them. In particular
the nodes change a linear diagonal to a quadratic one, the layers
use a periodic medium, and the mixture combines several translations.
This tests structural changes and extrapolation within triangular
systems. It cannot establish independence from the underlying algebra.
The design was informed by pilots, including a rejected scratch
calculation with an incorrect suffix count. The corrected pilot
checked winning programs directly. No scored outcomes were used to
fit policies or choose these families.

## Draw and contamination controls

Use the first non-shallow main-branch commit introducing this plan
as the seed, verified against the original remote. Its parent must
be the training checkpoint. All paths in the manifest, and the
manifest itself, must occur at that revision and remain byte-identical.
Record the seed and digest receipt in the next public commit before
one recorded draw. The seed is author-controlled. It cannot rule
out undisclosed experimentation or establish independent randomness.

For each of four families, use indices 00 through 63 and
$n=45+\lfloor i/2\rfloor$. Draw integers by reducing the full SHA-256
digest of `seed/family/dd/nonce/slot` modulo the range. The nonce
and slot begin at zero. Use the first nonce through 999 for which
the exact terminal vector is absent from prior scored cases and
the reflected wall rows at orders 45 through 76. These are the only
rejections. The fitting inputs and the other development inputs
have smaller dimension. Rejecting identical terminal vectors does
not remove all possible equivalent representations.

* **Series.** Draw $a,b,c$ in 1 through 11. Column $j$ has generating
  function $x^j (1+a x)^j / ((1-bx)^j (1-cx))$. It represents a
  coefficient change by substitution and multiplication.
* **Nodes.** Draw $a$ in 1 through 19 and $b$ in 1 through 17.
  Use the divided differences of $x^t$ on the distinct nodes
  $j(j+a)+b$, from zero through the column index. The producer uses
  the Newton recurrence and the verifier uses explicit divided differences.
* **Layers.** In a half-line walk a unit moves to the next higher
  state with weight one, stays with weight $a$ or $b$ depending on
  even or odd current index, and moves down with weight $c$ or $d$
  according to the same parity. No down move from zero. Start at zero.
  Choose $a,c,d$ from 1 through 7 and $b$ by a cyclic
  nonzero offset from $a$ in that range. Positions at each time give
  the coefficients.
* **Mixture.** Draw distinct $a,b,c$ without replacement in increasing
  list order from 1 through 13. Row $t$ is the coefficient vector
  of $(x+a)^t+(x+b)^t-(x+c)^t$.

Group all 256 cases with period cap 59 as the primary comparison.
Report 128 cases of orders 45 through 60 and 128 of orders 61 through
76 separately. Also rerun the latter **same** 128 cases with cap 97
to isolate the effect of extra candidate periods. Do not count them
as independent new instruments. The only generator software fixtures
before the draw are of order five with a public test key. They are
compared algebraically without reporting a search result.

An exclusive journal records the seed, a digest of each input
specification including its full matrix digest, a digest of each
result and a final completion record. No second recorded attempt,
early stopping, replacement of failures or selection by outcome.
An incomplete journal fails acceptance. Normal replay first checks a complete journal, archive and timing record
before generating any cases. The stored data permit
independent reconstruction with exact integer decisions. Clock times
are observations and are kept separate.

## Candidate space and accounting

The common starting program is the shortest exact terminal row
reduced modulo four or an odd prime within the cap. We also supply
$B_0=(1)$ for free, since it follows from the monic convention.
The zero-row option is considered by every method. This differs
from charging every potentially useful calibration during fitting.

A program may instead combine $uB_n+B_t$ modulo an odd prime $p$
within the cap. It needs one read for every nonzero coefficient.
Require both $u$ and $2u$ to have distance greater than two to a
multiple of $p$. The [model card](../model/response.md) proves
necessity and sufficiency for identifying the final channel from
that mixed vector alone. After a purchase, check every legal period
with potential to improve and choose the scale maximizing cancellations.
Resolve equal prices by smaller period then smaller scale. Keep the
first program at an equal incumbent cost.

An action is a period and a proposed time. Its lower bound is the
nonzero suffix strictly after that time plus the contribution of a
unit diagonal that no legal scale can cancel. Discard actions that
cannot beat the free starting cost. The score of a time is its best
remaining action score, with ties preferring smaller period then
larger time. The same row cannot be bought twice within a search.
Every row with a surviving action is separately priced in a hidden
simulator so we can also verify unvisited alternatives. Ranking gets
only the terminal row. At run time each controller sees only its own
purchased outcomes. No test information carries between searches.

1. **Discovery.** Compare read counts after the first actual purchase
   and after at most four. Skip a time whose lower bound cannot improve
   the incumbent. If no further purchase is possible carry the
   incumbent forward. Report actual purchases as well.
2. **Equal quality.** Start fresh, prioritizing the smallest time
   lower bound, then using the policy within a tie. Continue until no
   unobserved row can beat the best program. All procedures must reach
   the global optimum in the declared class. A procedure that knows
   the family formula might bypass purchases. Certification here must
   cover arbitrary monic completions of all unobserved rows. Improving
   programs require the row they use to have been opened or known.

For a certificate at optimum cost $C$, every time whose minimum lower
bound is below $C$ must be inspected. Otherwise one can complete that
row to attain its lower bound independently, contradicting certification.
One more purchase is necessary if neither the free prior nor any such
mandatory row attains $C$. This is an attainable instance-wise floor
for a lucky ordering. It is not a policy with access to hidden answers.
Record all three candidates, the first four purchases and the complete
certification trajectory of every controller.

## Frozen comparison

The [implementation](../bench/response_methods.py) fixes all scores
and tie rules. The 22 methods are the zero prior, three chronological
checkpoints, three individual block fits, pooled and reversed fitting,
permuted labels, two feature ablations, a 392-parameter tanh network,
a weighted bound and support score, a literal lower-bound-first rule,
a period-lag rule, a shift-matching rule, their
hybrid, explicit surrogate evaluation on a terminal suffix, nearest
training retrieval, deterministic shuffling, and adaptive feedback
using the four most recent forecast errors. Every learned control is
loaded from the same pre-existing training record. The fixed rules
include heuristics suggested by successful pilots. The learned
selector uses those supplied features too. The literal bound rule
uses support as a tie breaker. The weighted score may trade a worse
bound for a smaller support. The ablations and permutation fit share
the pooled schedule, which differs from the chronological schedule.
Use pooled comparisons when interpreting the removed features.

The neural comparator was trained with floating point. For exact
replay, its frozen deployment approximates tanh with integer operations.
Clip the magnitude at 16. Evaluate the degree-12 Taylor polynomial
for the exponential of the magnitude divided by 64 and square seven
times. Each step uses fixed point in units of one part in $10^{18}$,
rounding down. Convert to the signed hyperbolic tangent in billionths,
rounding halves away from zero. The procedure is part of the frozen
comparison, without a claim of exact transcendental evaluation.

Measure per-method process time for ranking and following both schedules,
and report shared setup and total measurement process cost separately.
Timing excludes precomputation of the simulator from each method and
includes it in the total. The primary budget counts information purchases. Processor times may differ. There is no general-purpose language agent
in this comparison.

## Decision rules fixed before testing

Report total reads, exact hits, actual purchases, oracle cost and paired
wins, ties and losses for each condition. Include tasks with no possible
improvement. Count one result per independent terminal input at a given
cap. The comparison is a finite paired census. No independence assumption
or population significance claim is made.

* **Primary.** The final policy wins the first-purchase comparison only
  if its total reads over the 256 fixed-cap cases are strictly lower
  than every other policy. Ties fail.
* **Attribution.** Separately check for a strict first-purchase win
  over the zero prior, permuted labels and all nine nonparametric
  controls together. Check for strict decreases at every chronological
  checkpoint including the zero prior. Check for a strict win over
  pooled, reversed and every single-block retraining.
* **Cost and shift.** Test for strict wins over every comparator on
  reads after four purchases and on purchases to certify, separately
  on the primary 256 cases. For first-purchase reads test strict wins
  in each fixed-cap family and separately on both versions of the
  higher-order half.
* **Strong cumulative result.** Require every preceding condition.
  Report every failed condition even if the primary comparison passes.
  A negative result does not invalidate a separately verified program.
