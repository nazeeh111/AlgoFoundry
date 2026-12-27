# The pooled winner failed the transfer test

We froze a learned rule for constructing integer filters, then tested
it on **320 new instrument layouts**. Each layout had three measurement
conditions. The final checkpoint earned 164 loss units across 960 cases,
two fewer than the next two methods. It did not pass the registered
family-by-family test. **All eight decision flags are false.**

[Protocol](instrument-plan.md) ·
[Original revision](https://github.com/nazeeh111/AlgoFoundry/tree/b253cb9d8e6f40dfba54fe252361d06abcbc130c) ·
[Weights](../model/centering.json) ·
[Every comparison](../results/instruments/comparisons.csv) ·
[Independent decisions](../results/instruments/frozen-confirmed.json)

## What was predicted

An instrument has raw channels and a few extra linear measurements.
Recover a specified measurement exactly for every noise-free input.
The challenge is to use the smallest feasible binary denominator while
keeping noise amplification close to the real optimum. An independent
reference calculation determines the number of bits. The agent receives
that number and the problem specification. It has to construct an integer
formula. It does not see the reference formula or the exclusion proof.

The model learned which of two rounding procedures to use, and how far
to move the starting point, conditional on a spread measurement.
The two families here involve interpolated line projections on images
and rounded polynomial moments of a binned signal. A shifted condition
changes the target to a signed contrast and tightens the error tolerance.
Each method gets two submissions per case. The score is **zero** for an
immediate success, **one** for a successful retry and **two** if both
attempts fail. Lower is better.

## Costs of the frozen policies

| Policy | Ray, 480 | Moment, 480 | Total | Ray shift, 160 | Moment shift, 160 |
|---|---:|---:|---:|---:|---:|
| After 216 training cases | 79 | 122 | 201 | 35 | 46 |
| After 432 | 64 | 103 | 167 | 22 | 48 |
| After 624 | 64 | 103 | 167 | 22 | 48 |
| Final, after 816 | **63** | **101** | **164** | 27 | 44 |
| Fitted constant | 79 | 122 | 201 | 35 | 50 |
| Incident centroid | 62 | 113 | 175 | 26 | 44 |
| Fixed beam 09 | 62 | 113 | 175 | 26 | 44 |
| Fixed beam 14 | 60 | 113 | 173 | 24 | 44 |
| Earlier learned ranker | 60 | 106 | 166 | 24 | 46 |
| Neighbor retrieval | 71 | 95 | 166 | 29 | 36 |
| Permuted descriptors | 71 | 109 | 180 | 29 | 38 |

The shift columns are subsets of the first two columns. Bold marks
the subject of the comparison. The complete panel has 54 local methods.
It includes several identical outcomes. Each comparison is paired by
case and groups the three conditions of one instrument before assigning
random signs. The [complete exact fractions](../results/instruments/scores.json)
depend on an exchangeability assumption stated in the protocol.

**Primary decision.** The learned geometry must save trials against
all four stipulated opponents at one-sided $p<0.05$ in **each** family.
On rays it lost to both fixed beams and the incident centroid. Against
the fitted constant the two $p$ values were 0.0925 and 0.0807. The
moment saving against the centroid gave $p=0.2266$. Pooling would
give $p=0.0210$ against the fitted constant. The test did not allow
this substitution. The immediate predecessor lost by only one and
two units respectively, with $p=0.5$ in each comparison. On shifted
rays the last update cost five extra failures.

## What happened on a retry

First choices succeeded on 877 cases. The second attempt recovered two
of the remaining 83, giving 879 total successes on 1,043 submissions.
The two formulas were distinct on every retry. The following breakdown
uses the recorded objective numerator. A more expensive retry cannot
rescue a failed first formula at an unchanged threshold.

| Family | Retries | Lower cost | Same | Higher | Rescued | Neither worked | No local method passed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ray | 32 | 3 | 2 | 27 | 1 | 31 | 13 |
| Moment | 51 | 3 | 1 | 47 | 1 | 50 | 16 |

On **74 of 83** retries the formula became more expensive. Among the
81 unresolved cases, 52 had an immediate success from another local
method. This is a post-study diagnostic. Picking the successful agent
after seeing the answers is unavailable to a deployed solver. All cases
have a verified solution at the announced bit count. The last column
therefore indicates a failure of the tested search procedures.

## What a different training tie could change

The [complete audit of the training ties](instrument-reach.md) found
38 loss patterns from 25,171,238,116 optimal parameter encodings.
Only 19 cases can change loss. All final source minimizers beat
every best constant in both families. All lose on rays to beam 14.
Even an oracle that selects and reorders any final proposal from
any of them needs new passing formulas on at least seven ray tasks
and one moment task before the primary decision is possible.
This last calculation is a post-study bound with perfect information.

The separate preregistered repair spent extra arithmetic on a weighted
median calculation for each free coordinate, falling back to the planned
second formula if nothing changed. It used the same submission limit.
The repaired policy rescued seven ray and three moment cases, while
losing both original rescues. Its loss was 57 plus 99, or **156**.
The protocol also applied repair to the centroid and fitted constant.
This comparison did not establish a reliable advantage in both families.
The primary score remains 164.

[Failure counts](../results/instruments/failure-counts.json) ·
[Trace reader](../verification/instrument_counts.py) ·
[Repair checks](../results/instruments/retry-check.json) ·
[Repair timings](../results/instruments/retry-time.json)

## Frozen language comparison

The locked subset used one preselected layout at every scale and channel
count, including all profiles. On these 120 cases the final checkpoint
cost 12 on rays and 24 on moments. The frozen Qwen3-0.6B Q4_K_M interface
cost 24 and 33 respectively. The exact paired $p$ values round to
0.0352 and 0.0693. The second family prevents a positive language
decision. On the very same subset the prior two checkpoints each cost
30 overall, better than the final 36. The 120 comparisons do not extend
to the other 840 cases or to unrestricted code agents.

The language actor issued 153 formula submissions and used 2,016
prompts, 76,972 actual input tokens and 78,558 after padding. Replay
of the supplied logs checks the prompts, score use, decisions and
formulas. Regenerating the logits needs the separate pinned language model.

## Resources and isolation

The reference verifier checked coefficients, extremal noise and the
preceding-denominator exclusions, with 5,329 proof nodes. It found no
repeated hardware among the 320 layouts or overlap with the exposed
hardware. The 51,840 local method-case pairs contained 60,026 proposals
and 507,003 prefix expansions. Each local program was recomputed from
the published registry. The local and language audits agree on the
digest of every reference and local result in order.

The [recorded clocks](../results/instruments/frozen-costs.json) include
48.99 CPU seconds of calibration solves, 5.91 of reference setup, 5.70 of
certificate verification and 6.72 of shared local setup across the 960
cases. Agent-specific CPU times were 12.37 seconds for the final policy,
8.53 for the constant, 18.03 for the centroid, 18.81 for the earlier
ranker and 24.77 for retrieval. On the 120 cases the frozen actor used
1,161.20 CPU seconds of inference, 16.72 of model preparation and
1.93 of setup. These figures cover different amounts of work.
The caps equalize submissions and bound search expansions. They do
not equalize arithmetic, architecture size, historical data or elapsed
time. The host was busy. Wall intervals overlap, and the timing sums
do not include every restart, failed attempt or independent audit.

The first public revision containing the protocol furnished the seed.
Inference used a positive list of 450 inputs including the statement
file. Work resumed from completed result/clock pairs. The first 571
local tasks were followed by another 216. The remaining ranges were
indices 787–863 and 864–959, starting at zero. The
[range helper](../tools/instrument_section.py) changes only the outer
loop, checks the original driver's digest and keeps the complete
ordered task list. Before using the helper two fixture outputs matched
the unsliced driver byte for byte. The last range had an additional
measured 0.144 CPU seconds of loading, outside the original 0.116-second
registry timer. The original driver checked all 960 pairs at closure.
The frozen archive includes both model loads. No cases were replaced
and no weights were changed during this test.

## Reproduction

[Local records](../results/instruments/cases.zip) ·
[Language records](../results/instruments/language.zip) ·
[Local audit](../results/instruments/check.json) ·
[Combined audit](../results/instruments/frozen-check.json) ·
[Training evidence](../results/centering/check.json)

Run the first command for an in-place archive and count check. It reads
the local results, reconstructs grouped sign tests and verifies both
sets of decision flags against their independent confirmations. The
second command unpacks a test copy and checks the underlying references,
actors and recorded prompts. Use `local` in place of `check` to repeat
calibration and local inference. The [driver](../tools/check-instruments.sh)
also offers `all` with the pinned GGUF supplied separately.

```sh
python3 -I verification/instrument_counts.py
sh tools/check-instruments.sh check
```
