# Search transfer on waves and signed spectra

**None of the five registered discovery criteria passed.**
The final checkpoint found a correct minimum-precision formula on
329 of 384 tasks. Its initialization found 326 and an earlier
checkpoint found 329 with one fewer failed attempt. The final
policy made better use of the search budget than a constrained
frozen language model on both families. Strong fixed search
rules remained competitive.

The separate [experiment on measuring candidates](signed-reading.md)
reached all five of its objectives. Those results concern the cost
of verifying an existing candidate. Only the experiment on this
page measures the discovery of the candidates themselves.

[Protocol and exclusions](signed-plan.md) ·
[Public seed](https://github.com/nazeeh111/AlgoFoundry/commit/54dc7d42fd8fb83e364edb9a18610c03c7adedd6) ·
[All 52 controllers](../results/signed/summary.json) ·
[Independent audit](../results/signed/audit.json) ·
[Decision check](../results/signed-check.json) ·
[Failure traces](../results/signed-failures.json) ·
[Timing data](../results/signed-time/report.json)

## Matched effort

Each agent received the same continuous optimum, problem geometry
and certified minimum bit depth. Each could expand at most $2h-1$
distinct prefixes and submit two integer formulas. Every submission
had to be exact on clean signals and meet the worst-case absolute
error tolerance to succeed. A first success ended the trial.
The loss is the total number of failed submissions, including
both failures on a task never solved.

The [trained policy](frontier.md) uses 96 integer coefficients
and a beam of width two. Together the 384 tasks allowed 4,608
prefix expansions per agent. All the beams spent that allowance.
Other agents stopped early or followed narrower paths. The frozen
Qwen3-0.6B controller used 2,761 expansions. It had the same
caps and a different interface, arithmetic cost and actual workload.
Comparisons here cannot characterize large coding agents.

| Controller | Wave failures | Fringe failures | Shift failures, wave / fringe | First successes | Success by second | Submissions |
|---|---:|---:|---:|---:|---:|---:|
| Final checkpoint | 42 | 69 | 22 / 26 | 328 | 329 | 440 |
| Transformed initialization | 40 | 77 | 20 / 30 | 325 | 326 | 443 |
| After stages 1 and 2 | 43 | 75 | 23 / 29 | 324 | 326 | 444 |
| After stage 3 | 44 | 72 | 22 / 28 | 326 | 326 | 442 |
| After stages 4, 5 and 6 | 42 | 68 | 22 / 26 | 329 | 329 | 439 |
| Learned retention only | 42 | 69 | 22 / 26 | 328 | 329 | 440 |
| Learned final ranking only | 40 | 77 | 20 / 30 | 325 | 326 | 443 |
| One shared score | 49 | 72 | 25 / 28 | 318 | 329 | 450 |
| Opposite labels | 44 | 77 | 22 / 30 | 323 | 324 | 445 |
| Fixed next forecast | 40 | 77 | 20 / 30 | 325 | 326 | 443 |
| Fixed damped forecast | 40 | 75 | 20 / 29 | 325 | 328 | 443 |
| Older learned correction | 45 | 107 | 24 / 46 | 296 | 320 | 472 |
| Discrepancy with evolved prior | 47 | 106 | 25 / 43 | 299 | 316 | 469 |
| Five-neighbor retrieval | 46 | 116 | 24 / 47 | 293 | 313 | 475 |
| Frozen language model | 77 | 142 | 31 / 56 | 256 | 293 | 512 |
| Random pair | 332 | 333 | 104 / 103 | 36 | 67 | 732 |

Each full family has 192 tasks and its shift subset contains 64 of
those tasks. Identical checkpoint rows were grouped by weight
identity. Equality of aggregate scores for other methods need not
imply equality of decisions. The primary model stayed fixed after
registration. For instance, the mixed training target has two fewer
wave failures and two more fringe failures, making it inappropriate
to choose the better one separately on each family.

## The paired evidence

Each comparison below sums failure differences within an instrument.
A positive number means the primary uses fewer failed submissions.
The tail probabilities use independent fair signs for the nonzero
block differences. They need that exchangeability assumption. The
protocol requires a strictly positive saving and a one-sided tail
below 0.05 on every specified comparison.

| Opponent | Wave saving | Wave tail | Fringe saving | Fringe tail |
|---|---:|---:|---:|---:|
| Initialization | −2 | 1 | 8 | 73/512 |
| Fixed next forecast | −2 | 1 | 8 | 73/512 |
| Fixed damped forecast | −2 | 1 | 6 | 1873/8192 |
| Stage 6 | 0 | 1 | −1 | 3/4 |
| Frozen language model | 35 | 1/524288 | 73 | 225/4398046511104 |

Only one wave task changed its failure count between the final
policy and initialization. The learned policy lost twice on that
task. On fringe eight tasks improved and four regressed. Against
the same initialization on the shift subsets, savings were −2
and 4 with tails 1 and 5/16. Thus transfer, cumulative improvement
and shift robustness fail. The two fixed beams also rule out
search and overall superiority. Nine comparisons passed on both
families, including Qwen, four particularly weak forecast beams,
the random pair, the earlier intervention and both uniform-prior
search agents. Selecting those comparisons from the full roster
would exaggerate the evidence.

## Where the failures occur

After closing both studies, we joined all submitted paths with
the separately verified table of **46,080** terminal paths.
[This diagnostic](../verification/signed_failures.py) reprices
the five unresolved paths and confirms that all five pass. It
replays the trained beam on each reachable miss and finds the
first layer where every successful continuation disappeared.
This is an exploratory explanation of the scores.

| Finite search language | Wave | Fringe |
|---|---:|---:|
| Paths | 23,040 | 23,040 |
| Passing formulas | 2,104 | 1,077 |
| Tasks with at least one passing path | 173 | 174 |
| Tasks with exactly one passing path | 35 | 59 |
| Solved by at least one controller | 173 | 173 |
| Solved by the primary | 171 | 158 |
| Primary misses after early pruning | 2 | 16 |
| Primary misses at the final ranking | 0 | 0 |

Of 111 failed submissions, **74** came from the 37 tasks without
a passing path in this binary chart. Exact reference formulas still
exist for all of them. Another **36** came from 18 cases where the
learned retention policy discarded every winning prefix. The
remaining failure was followed by a successful retry. On the
same retained sets, a perfect final ranking could save at most
that one failure. Replacing the final score with its initialization
changed the submitted sequence on 25 tasks but changed the number
of failures on only two. This isolates a limitation of the
representation and a second limitation of the retention score.

For example, at depth six of [one wave case](../results/signed/local/wave-2-9-2-shift.json)
the controller kept `000010` and `000000` while the unique
successful path began with `000011`. Initialization and both strong
fixed beams solved it. On [a fringe case](../results/signed/local/fringe-3-8-1-unequal.json)
all 52 controllers missed the sole solution. At depth five the
primary kept `00000` and `01000` instead of `01001`. The failure
file records every lost prefix, the retained alternatives, the
number of passing paths and the agents that found one.

## Work and integrity

Independent readers checked 2,267 lower-depth proof nodes, 24,674
submissions, 7,212 language prompts and 278,428 unpadded suffix
tokens. The token count with padding was 281,232. Identical task
and path pairs across agents were checked through a shared
physical reconstruction, giving 2,605 distinct records. The
controllers themselves shared no task feedback. The scoring
reader recomputed all matched comparisons and their joint decisions.

The primary used 4.94 CPU seconds for inference, the next-forecast
beam 4.23 and the 51 local methods together 210.21. Preparing their
tasks took another 5.49. The frozen model used 3,179.51 for inference
and 5.38 for per-batch setup. Its two workers shared read-only
projections. Their wall times overlap. The complete inference
phase took 11,195.92 elapsed seconds on the shared host. Calibration
took 1.42 CPU seconds for continuous geometry, 13.56 for precision
search and 7.76 for checking the precision witnesses. The sum of the
recorded components before model loads is 3,423.33 CPU seconds.
This excludes training, exploratory algorithm design, the separate
measurement study, independent rescoring and any interrupted work.

The original language run survived a session interruption. After
two complete batches were visible and checked, a second invocation
began with batch 002. The same batch had meanwhile been completed
by the first invocation. Its prediction bytes matched. Its different
timing record triggered the existing write-once check and the second
invocation was interrupted during shutdown. Setup for the original
and second model loads used 11.73 and 11.53 CPU seconds, respectively.
The discarded duplicate inference has no complete timing record.
All 32 scored batches and the completion clock belong to the original
invocation. No case, prediction or timing receipt was replaced.

## Replay

Use `sh tools/check-signed.sh` to check the committed responses and
the counts above. The ordinary check rebuilds every prompt and
choice from the logged logits. Use `sh tools/check-signed.sh local`
to rerun calibration and all local agents. To regenerate the
logits as well, pass `all` and the path to the [pinned GGUF](field-plan.md)
as the second argument. `frozen` replays just that model.
A third argument can supply a projection cache. A single worker
is the default on replay. Set `WORKERS=2` to reproduce the original
concurrency. The [measurement audit](signed-reading.md) is separate.


## Replica at a different worker count

A later one-worker run from the original public seed regenerated
**all 32 language batches byte for byte**, including the two digit
scores in each orientation. The run used the same weight digest and
read-only projections. The host restarted after three batches.
We compared those files with the release, checked their receipts,
then resumed with the remaining 29. No interrupted batch contributes
a time to the result. The 7,212 prompts, 278,428 unpadded suffix
tokens and 281,232 padded tokens match. Recorded per-thread inference
time on the replica sums to 1,188.77 seconds. CPU load, host restarts
and contention limit comparisons of speed between the runs.

Run `python3 -I verification/signed_reproduction.py` to compare the
[replica receipts](../results/signed-reproduction.json) with the
original prediction bytes and token totals. The separately pinned model
is required to repeat inference. A second clean checkout at
[b90bc84c](https://github.com/nazeeh111/AlgoFoundry/commit/b90bc84c0c6afead7ca8e6ca227691fbd5ec2044)
also reconstructed the 384 calibrations, all 51 local actors, scores
and failure analysis. The five search criteria still fail.
