# Prospective test on signed measurement operators

Use the **first public commit containing this plan and the complete
signed study drivers** as the 40-character seed. All decisions below
are made before generating any scored instrument. The earlier 639
training tasks and all 432 heat and aperture tasks have been used in
development. These 1,071 problems supply no prospective evidence for
this test. The new operators have signed channels, different governing
equations and changed targets. They share the integer filter chart,
the known real optimum and the proof format.

We test two predictions. The main prediction concerns transfer of a
learner that chooses what evidence to read. A separate test evaluates
whether learning which search candidates to keep improves the actual
integer formulas discovered with a two-submission budget. Success on
one question cannot establish the other.

## What has already been tried

The [program map](proof-map.md) and its [field comparison](stronger-results.md)
are exploratory. They suggested a strong form of negative transfer.
For the search controller the 1,071 exposed problems motivated using
two different scores, learning on discarded candidates and fitting
to binary success labels. The [trained model](../model/frontier.json)
was published at
[d911ac2](https://github.com/nazeeh111/AlgoFoundry/commit/d911ac2cb9c077adb4a2e9f872d55f3eba213c10).
It remains the primary controller. No test result can be used to
substitute a different checkpoint.

The independent generator and readers were exercised on
[24 pilot cases](../results/signed-pilot) with the separate seed
`signed-fixture` and channel counts 3, 6, 7 and 9. They cover
four instruments per family with three profiles. The pilot includes
the frozen language model, 45 local controllers and 2,136 terminal
paths. The readers verified 1,305 submissions, 376 prompts and 25,632
scalars. None of the five search criteria passed in this pilot.
Only the deterministic separation of tied reading policies passed
the pilot's reading criteria. The pilot exposed the mechanisms,
instrument definitions and some of their behavior. No pilot item
is a training or scored input. The full study includes six additional
prespecified ablations. Their training protocol was published
before this plan and their execution is still in progress. Each is
trained solely from the same source specifications and bit depths.

## Physical questions

Given a signal $x$, observe noisy versions of its components and of
$s$ linear functions $Cx$. For an integer target $t$, every exact
linear formula for $t^\top x$ at binary gain $g$ has integer
numerators $(gt-C^\top z,z)$ with integral $z$. The maximum
error from independent bounded additive errors equals the
weighted absolute sum of the numerators divided by $g$.
The reference search certifies the minimum bit count meeting
the relative tolerance from the best real price. Verify its
real and dual witnesses, the integer response, opposite extremal
errors and a proof excluding the preceding gain. Precision search
is capped at 50,000 continuous subproblems and depth 80. A missing
certificate makes the experiment incomplete. No case may be replaced.

* **Wave.** The two free slices on a periodic string are displacements
  at times $-1$ and 0. The discrete equation is
  $u_{j+1}=2u_j-u_{j-1}+\Delta u_j/4$ with the unscaled second
  difference on the ring. Each additional measurement gives
  $4^\tau u_\tau$ at one position and time $\tau\in\{1,2,3\}$.
  The uncertainty scales with the gain. The target sums initial
  velocities over half the ring. Sizes are 10, 12, 14 and 16.
* **Fringe.** The signal is a spectrum at 19, 23, 29 or 31 bins.
  A channel with spatial frequency $k$ and phase $b$ uses the
  nearest integer to $3-12\,\mathrm{dist}((ki+b)/n,\mathbb Z)$
  on bin $i$. Frequencies are distinct. The target is a signed
  difference between the two contiguous frequency bands.

For each size take $s=6,7,8,9$ and four layouts. Each of the 64
instruments per family has a uniform-noise and an unequal-noise
profile with 1% tolerance. On a third profile reuse the unequal
noise, change to a contrast of the two half-ring velocities or
alternating frequency bins, and tighten tolerance to 0.2%.
The [generator](../algofoundry/signed_fields.py) specifies the
integer distributions. A [separate reader](../verification/signed_fields.py)
evolves rational displacements and uses distance to the nearest whole
period to rebuild the spectrum. In total there are 384 scored tasks
and 46,080 terminal paths. Report all generated cases.

## Primary question about learned orders

Let $a$ be the selected historical policy under the original 108
proofs. Let $b$ be the result of training on the same records with
all 161 proofs. The earlier source-only certificate fixes the first
two measurement choices of **every** optimum when the optional rules
$U$ and $L$ are both present. Each reads 11, then 2 or 3 when needed.

For every path at the certified depth, generate the existing twelve
readings once. Each order starts with a fresh opaque address space.
It sees only values it has purchased, its own parameters and the
precomputed proof thresholds. It has no geometry features, path
identifier, previous verdict or feedback from other actors. End at
the first proof, or request a direct price after all readings. Library
membership determines which tests are available to all orders. Check
agreement at a common library and validate every implied verdict by
integer reconstruction. The independently calculated rational curve
must be within **ten ticks** at $10^7$ ticks per unit on all twelve
scalars. No observation repair or path exclusion is allowed.

The primary statement on each new family is the following strict
inequality between total weighted read costs.

1. Give any switched optimum the enlarged verifier and choose a
   perfectly informed continuation separately on each path, subject
   only to the first action 11 and second action 2 or 3. Compute the
   [compulsory support bound](stronger-results.md). This is a lower
   bound across all $2^{51}$ optional menus containing $U,L$.
2. Give each optimal original program only its original verification
   rules. Compute the **maximum** across all source-optimal cutoffs
   and suffix orders. This is a common program on the family. For
   each tied source gap, enumerate every placement between different
   target readings and optimize over the whole graph of source-optimal
   suffixes. The independent calculation uses the weighted set
   recurrence from the prior sensitivity analysis.
3. Require the lower bound in step 1 to exceed the maximum in step
   2 in **both** families. This is a finite deterministic separation
   with no independence assumption. If either inequality fails,
   report the criterion as failed even if an individual order loses.
   A failure of this sufficient certificate alone need not supply
   a counterexample to the inequality between all actual orders.

The [additional contrasts](../bench/signed_reads.py) compare $b$ with
$a$ at the enlarged verifier and with $a$ using the original rules.
For these comparisons a positive number means *more* reads by $b$.
Also test whether $a$ saves reads over a hindsight fixed permutation
fitted anew to each task, separately under the original and enlarged
libraries. Each must have a positive total difference in the specified
direction and a one-sided block sign-flip tail below 0.05 in both
families. Report the balanced and analytic controls as well, with
no selection after scoring. Weight each path $256/2^{s-1}$.
Also report raw totals, unresolved cases and clock costs. These
questions compare use of an already computed store. They make
no inference about the time to produce better filters.

## Separate question about discovery

Every controller starts from an independently certified depth and the
same real geometry. It can expand at most $2h-1$ distinct prefixes at
$h=s-1$ decisions and submit at most two complete formulas, ending
at first success. The exact integer proposal and its computed cost
are recorded. A duplicate consumes a trial. There is no borrowing
between tasks. Agents are isolated and ordered by a digest of the
seed, case and agent name. Training and inference arithmetic, elapsed
time and actual resource counts can differ. In particular the
width-two agents always use all prefix expansions.

The [search program](frontier.md) based on seven cumulative stages
and pass/fail supervision is the primary model. Use its published
weights, no external memory or test-time learning. The full
[roster](../bench/signed_study.py) comprises 52 policies.

* The primary, its transformed but untrained initial score and the
  first six checkpoints. Several earlier stages coincide.
* Two models using one trained score each, then eight alternative
  training procedures. These use a mixed target, direct updates
  without exact interpolation, pooled batches, continuous labels,
  reversed batch order, opposite labels, one shared score, and
  training on the last batch alone.
* Eighteen fixed width-two beams, one per raw forecast column.
* The original forecast and learned correction policy, a selected
  retraining, the retry-only ablation, five-neighbor retrieval,
  a portfolio and a random pair. Also use the prior two-visit PUCT
  and discrepancy agents, each with four different priors.
* The same frozen [Qwen3-0.6B controller](field-plan.md) with both
  prompt orders, the same 12-item batch size and the same pinned
  Q4_K_M file. Its quantization and constrained numerical prompt
  interface limit what the comparison can establish. In particular,
  this is not an evaluation of large coding agents.

The loss on each task is the number of failed submissions,
$2-S_1-S_2$, where $S_j$ denotes success by attempt $j$. Report
both success counts, proposals, distinct proposals and expansions.
For every opponent take the opponent's loss minus the primary loss.
A comparison passes with positive total savings and a one-sided
instrument sign-flip tail below 0.05. Use these five rules.

1. Transfer requires a win on both families against the transformed
   initialization and the next and damped forecast beams, indices
   9 and 14 respectively.
2. Cumulative improvement also requires wins over each earlier
   checkpoint on each family.
3. Shift robustness requires the three transfer comparisons to pass
   separately on both shift subsets.
4. Search superiority requires beating all eighteen fixed beams,
   all fifteen earlier local controllers and the language model,
   separately on both families.
5. Overall superiority requires beating every other controller on
   each family.

For all statistical comparisons sum differences over the three
profiles of each instrument before independently flipping signs of
nonzero block sums. For shifts use just one profile per instrument.
Compute the exact one-sided probability under equal independent
signs. These tests depend on that exchangeability assumption.
Individual contrasts outside the prespecified intersections are
descriptive. No pooling can compensate for a failed family.

## Execution and integrity

Run from the pinned code and verify the [model](../model/frontier.json)
against its training history. Supplemental fits can finish after
registration from the pinned source-only training code. The two
studies may run concurrently. Scores must be independently checked
within their own study before being reported. The reading study
does not inspect controller outcomes. Close the local and language
logs before scoring controllers. Retain the original seed across
any technical repair, with a description of the failure and a
recheck of the affected records. Never change the primary, tolerance,
protocol, budget or task distribution in response to a score.
No failed job authorizes drawing a replacement task.

Language inference can use up to two workers, sharing a read-only
copy of the fixed projections. They operate on different batches
with private counters. Verify completed receipts before resuming.
Keep setup and per-batch times separate. Incomplete work lost to
interruptions is outside these clock totals. The comparison
measures the cost of the recorded executions. These are lower
bounds on the overall research cost.
