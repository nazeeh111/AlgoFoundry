# Evaluation lock

Design dated 19 December 2026, before execution of the scored cases.
The [actor, data and seed commitment](training-plan.md) is in
[772a730](https://github.com/nazeeh111/AlgoFoundry/commit/772a73019aa125a3a767e846d5d4c047e337aa19).
This document and the executable generators govern the test. No test scores
select checkpoints, epochs, families or examples for the aggregate results.

## Question and decision rule

Does experience with univariate delay-and-add filters change how efficiently
a frozen policy discovers exact addition programs for unseen families? The
primary pair of target populations comprises irregular two-dimensional
neighbor sums with a known optimum. Every legal contraction in these tasks
saves one addition immediately. Differences at a fixed number of completed
programs must come from which conflicts the policy resolves.

For each instance define regret as (cost minus optimum) divided by max(1,
direct cost minus optimum). Lower is better. Average over the five specified
training seeds within each instance, then average equally over instances in
each population and equally over the two populations. Report zero-regret
counts, raw costs and seed-wise effects as well. Exact matching is the
ceiling on quality and available to a specialist.

All six predeclared contrasts use comparator regret minus final regret.
They compare the final actor to its initial weights, first trained checkpoint,
shuffled feedback, equal-update repetition of dense data, frequency greedy,
and minimum conflict degree. Use 20,000 paired resamples of **instances**,
independently within each population and source parity with seed 52061. Report 95% percentile
intervals and nominal Bonferroni-adjusted percentile intervals
with total tail area .05/6. These are approximate descriptive intervals conditional on five runs.
Discrete differences can cause undercoverage. No seed-population inference
is intended. Show sign variation across seeds. Each paired mask difference
lies in [-1,1]. Under independent mask sampling also report simultaneous
Hoeffding bands with radius sqrt(2 log(2 times 6 / .05)/128).
The descriptive screen for learned feedback requires strictly positive
nominal adjusted lower endpoints against both initialization and shuffled
feedback. Cumulative gain additionally requires this against both the first
checkpoint and repeat control. Any guaranteed positive population statement
requires the corresponding bounded-mean lower endpoint to be positive. Report whether progress is monotone. A win over random weights
alone is insufficient. Additional comparisons are descriptive.

## Problems and separation

Training uses at most 32 distinct scalar taps. No grid, multi-input matrix, multi-channel,
shifted bank or bridge-encoded matrix enters the final training generator.
Exact scalar duplicates up to translation and reflection are removed.
Development included jagged masks, disks, arbitrary tiny cases, null-weight
unit tests and synthetic local signatures. The problem classes were known
to the designer. There was no secret third-party benchmark or hidden test
server. The two-dimensional test is a stringent channel and geometry change
but has a shared combinatorial core, as the reduction explicitly shows.

* Primary panels have 64 independent masks each. Vertex grid widths and
  heights range from 9 to 12. Delete random bonds in one family, random
  sites in the other. Alternate source color. Independently permute the
  input and output labels. Scored sizes exceed 32 entries. For sensitivity
  compare three further label permutations for the release seed and hand
  baselines. They are not independent replicates.
* Prespecified shifts are 24 larger grids with contiguous cracks and holes,
  eight coastline windows and the 180 by 90 Natural Earth ocean mask.
  External windows and pixel rules are in splits.py and coast.py. The
  unweighted operator is a half-sweep kernel. There is no physical accuracy
  claim about a continuum model.
* Three further families each have 40 cases. They use 3-D voxel adjacency,
  digital detector strips and two 3-D ellipsoidal bands. Accept the first
  unique problems with 33 to 260 entries, checking translated output sets.
  These measurements use cost relative to direct addition. No optimality
  claim is made. The family generators and seeds are in splits.py.
* Every generated program must have exactly the requested tagged
  coefficients. A failed check halts publication of the affected result.
  There is no filtering by performance. Any implementation correction
  after the lock must be identified and rerun on the same cases.

## Resources and controls

The primary experiment permits one deterministic program, no restarts or
lookahead. Every trial may finish a legal contraction sequence, each move
reducing residual entries by at least two. On grids all moves are considered.
A certified table executes the frozen network with no task library. The
two directions have the same consumed sets here. Ties follow the first
input pair. Verify every decision against native full neural inference for
the main and early release checkpoints and the corresponding frequency and
minimum-degree heuristics. Also run the frozen local AF2 network. A hand
tie-breaker prefers larger neighbor-degree sums among minimum-degree choices.
Restart and last-batch controls use the same collected decisions. Last-only
training may include states reached by earlier actors. This is a conditional
control for replay, not a fresh collection from scratch.

For the three non-grid families, use one program, a common 12-move shortlist
ordered by immediate gain and fixed tie-breaks, and no retrieval. Report
raw predictive calls, child-state visits, pair counts and CPU separately.
The residual AF2, two-step and surviving-pair scores explicitly construct
successors. They are more expensive one-program comparisons.

A separate matched-search panel uses the first 24 cases from each primary
and non-grid family. The common cap is 1+3E residual states, including
speculative children and the root, where E is input entries. All algorithms
can use a partial plan followed by direct completion. Log every improvement.
Compare at 1+E and 1+3E states. Also truncate the timestamped curves on
each case to the smallest CPU total among frequency, frozen-local, early and
final multistart, UCT and adaptive rollouts. Use process CPU time from root construction to the end of search,
excluding final compilation, file I/O and verification. Include compilation
in separately reported total CPU. Check a reconstruction of each credited
incumbent. The rollout baseline keeps the best legal partial and full plans
even on interruption. Beam starts with a charged greedy pass. A direct program is available at time zero. This
is a timing sensitivity check, not a deterministic replication target.
Beam and full greedy-tail lookahead are reported separately under the same
state cap. Compare first hitting time and success for the exact grid optimum,
counting misses explicitly. Search seeds and temperatures are fixed in
evaluation.py. Different methods can incur different feature and policy costs.

The last training checkpoint of seed 101 is the release regardless of score.
No closed-source service or externally trained general code model is part of
the comparisons. Strong frozen controls here are trained domain policies.
Results cannot establish superiority to frontier coding agents or to every
known algorithm. The proof, specialized solver and learned schedule have
separate provenance and must be reported separately.

## Diagnostics and falsification

* Reconstruct which 70 grid signatures have an exactly matching radius-two
  training computation. Count the decisions on unseen local neighborhoods.
  Do not infer zero local overlap from the absence of whole-task overlap.
* Use the first 32 sparse-phase tasks of seed 101 with a nonzero informative
  gradient at the dense checkpoint. Apply one normalized descent step of
  length 0.1 from that checkpoint independently per task and compare the
  opposite step on the first 16 cases in each primary family. Retain every
  lesson. Report changes to choices and costs. A selected example is not a
  mean effect.
* Expose a failure by searching for the smallest subgrid where the release
  table is suboptimal, subject to a finite census disclosed with its output.
  Independently reimplement the certificate and rerun the release checkout.
* Time direct, learned and exact schedules on real mask inputs, separating
  the one-time discovery cost from repeated evaluation. Wall-time ratios
  are machine-specific. Timings, individual witnesses, and diagnostic
  hypotheses beyond the contrasts above are exploratory.

## Integrity

Rebuild the primary training masks and the known development corpora and
check canonical fingerprints against the targets. Include the earlier
jagged and disk probes and the mixing phases. Independent scalar-only
probes are excluded by channel count. Tiny software checks do not provide
labels or weight updates. The check does not establish that all radius-two
contexts are unseen. Do not make such a claim. Bind receipts to sources,
checkpoint and control digests, the native executable and the actual input
sets in a per-run manifest. A changed executable requires a fresh output
directory even when a binary is semantically equivalent.
