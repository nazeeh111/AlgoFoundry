# AlgoFoundry

**Can an algorithm designer get better at deciding what to try?**

AlgoFoundry trains open-weight programs on the measured outcomes
of their own searches. An algorithm can change when a proposed
experiment fails. An outer learner changes how the next experiment
is chosen. The implementation keeps the weights, trial records,
candidate algorithms and independent checks separate.

[Open the 22-bit lab](https://nazeeh111.github.io/research/algofoundry/rice/) ·
[Change the learned geometry](https://nazeeh111.github.io/research/algofoundry/geometry/) ·
[Inspect the proof reversal](https://nazeeh111.github.io/research/algofoundry/reversal/#repair) ·
[Model card](model/README.md) · [Reproduce](docs/reproduction.md) ·
[Downloads](https://github.com/nazeeh111/AlgoFoundry/releases)

**[How one vote changes the cost of program discovery](paper/vote/vote.pdf)** ·
[LaTeX and figures](paper/vote/arxiv.zip) ·
[Offline experiments and weights](paper/vote/source.zip) ·
[Reproduction guide](paper/vote/)

## Learn every correct program in at most 16 calls

A single verifier answer can determine the training labels for many
programs at once. On the [private-symbol problem](docs/quiet-game.md)
with at least four events, the [acquisition algorithm](docs/acquire.md) needs
at most **16 paid proposals** to recover all 644 eligible labels.
A ten-instrument construction proves that some inputs require at
least nine. The exact minimum is open.

[Download the interactive label lab](https://raw.githubusercontent.com/nazeeh111/AlgoFoundry/main/demo/labels/index.html)
and open the saved file in a browser. Change one of the shared
signals, choose which failure to return and step through each of
the 644 training labels. [How the lab works](demo/labels/)

The [446-byte checkpoint](model/quiet-active.md) recovers the same
weights in 325 calls as a complete 22,540-call sweep. A simple
uncapped strategy took 238. Both results use previously exposed
examples. [Reproduce the bound and the fit](tools/check-acquire.sh).

## Transfer test on four new measurement families

The [registered experiment](docs/field-trial.md) **failed its main
criterion**. Among 34 methods on 177 previously unseen feasible tasks,
a planner with learned priorities used 260 calls, down from 379 with
the same untrained planner. Simpler pooled counts won with 257.
An intermediate checkpoint got worse. Reversing verifier priorities
preserved the ranking of these three methods.

[Read the findings](docs/field-evidence.md) ·
[Use the 1,728-byte model](model/quiet-field.md) ·
[Inspect all 54,787 calls](results/field/observations.zlib) ·
[Reproduce the trial](tools/check-field.sh)

A [follow-up proof of the ranking](docs/priority.md) checks every
shared failure order. On the same 177 problems, adding one training
family first saves at least 25 calls. Adding it last costs at least
four. The analysis reports all 24 orders of the training families
and identifies where the effect fails on a stricter subset.

## A single vote changes the worst case

On the hidden signal problem, giving equal weight to every
possibility costs **eight proposals** in the worst case for a
greedy solver. A [152-byte model](model/quiet-balance.md) trained
on small signed sums shifts one vote out of 150 and reaches
**seven**, the best possible bound even with unrestricted planning.
No smaller change to the weight distribution suffices.

One early example can teach the solver which rival to discount.
The effect fits in a single bit. It also has a downside. The fit
can save or lose up to four calls on the same instrument and ties
the controls on the original panel. This is an exact follow-up
analysis of a known problem class.

[Run the model](model/quiet-balance.md) ·
[See which weights work](docs/quiet-balance.md) ·
[Find the four decisive ratios](docs/quiet-sources.md) ·
[Verify the result](tools/check-quiet-balance.sh)

### One extra call is the smallest possible penalty

A [guarded version](docs/quiet-guard.md) keeps the worst case at
seven while limiting the cost of a bad prediction to **one extra
call** on each feasible instrument, relative to the chosen greedy
reference under the same fixed order. It can still save four calls.
A proof shows why zero losses are impossible. The correction uses
four stored decisions in addition to the trained recommendation.

## Seven adaptive proposals or 75 fixed ones

**[Read the paper](paper/seven/seven.pdf)** ·
[LaTeX and figures](paper/seven/arxiv.zip) ·
[Offline experiments and weights](paper/seven/source.zip) ·
[Reproduction instructions](paper/seven/)

**[Download the interactive lab](https://github.com/nazeeh111/AlgoFoundry/raw/refs/heads/main/demo/seven/index.html)** ·
[How to play](demo/seven/)

Open the downloaded file in a browser. Pick a mistake to reveal,
switch the model's priorities or follow the full seven-step example.
All 2,812 histories are checked locally.

How much is one counterexample worth? A program tries to locate
a marked signal when several signals arrive at the same site.
Each failed proposal reveals just one comparison it got wrong.
For [this library and class of instruments](docs/quiet-game.md),
**seven proposals are necessary and sufficient** in the worst
case. Choosing the programs in advance requires **75**.

The learned priorities influence which safe program to try.
The worst-case guarantee also holds without learning. In the
[registered trial](docs/quiet-results.md) a simple frequency
model beat the proposed training objective. Checking every
possible order of feedback preserves that conclusion.

How much room was left? On the 42 exposed tasks, a designer
allowed to study the full panel in advance could reach **53**
proposals with feedback, **57** with a fixed list, or **58**
when forced to start with the learned choice. These are
[exact hindsight bounds](paper/seven/). The registered model
used 64.

[Run the solver](model/quiet-game.md) ·
[Proof and instruments](docs/quiet-game.md) ·
[Try all reply orders](docs/quiet-orders.md) ·
[Independent checker](verification/quiet_game.py)

## One earlier example changes the answer

**[Read the paper](paper/routed/routed.pdf)** ·
[LaTeX and figures](paper/routed/arxiv.zip) ·
[Offline experiments](paper/routed/source.zip) ·
[Reproduction instructions](paper/routed/)

Three signals collide. Which site received the marked one? A trained
96-byte model finds it whenever any decoder can, under the
[three-event assumptions](docs/routed.md). The proof checks all
752 possible comparisons across arbitrary alphabets.

The key example is **3 − 1 − 1 = 1**. Without it the model can rank
that unit below silence. Replaying it fixes all four failures.
Training on the pooled examples from scratch gives the same final
weights. This isolates the value of a remembered comparison and
limits the claim about learning from the order of experience.

[![One lesson changes the score of silence](demo/routed/preview.svg)](demo/routed/)

[Download the offline lab](https://github.com/nazeeh111/AlgoFoundry/raw/refs/heads/main/demo/routed/index.html) ·
[How to use it](demo/routed/) · [Run the model](model/routed.md) · [Weights](model/routed.json) ·
[Proof and counterexample](docs/routed.md) ·
[Training history](results/routed/training.zlib) ·
[Remove individual lessons](results/routed/interventions.json)

[Can the weights replace the example?](docs/routed-transfer.md)
One preference from an earlier checkpoint restores the same program
in a fresh fit. A simple rule that puts silence last does it too.

[Can the teacher discard its own examples?](docs/routed-stream.md)
With equally strong nuisance signals, it can match full replay
after every task by keeping its weights whenever they still work.
With unequal strengths, two histories can leave identical weights
yet require different decisions on the very next task.

### How much memory is missing?

Fix the five selected features and replay every earlier comparison
when an example arrives. Ten different histories leave the same
weights. Two independent probes distinguish all ten. **Four extra bits**
alongside the five weights are necessary and sufficient for exact
replay on any stream of solvable signed triples. A shared 117-state
program can also encode the weights and memory together in seven
bits per stream. Its static tables are separate.

[Model and usage](model/routed-replay.md) ·
[Memory proof](docs/routed-replay.md) ·
[Identify the state in four trials](docs/routed-probes.md) ·
[Ten witnesses](results/routed/replay-witnesses.json)

### Does experience reduce the work on the next task?

With the published replay rule, the minimum worst-case number of
comparisons falls on 1,101 of 2,925 transitions and stays level on
the rest. A single change to how training breaks ties can reverse
the result. In one case the number of possible successors drops
from 18 to 12 while the comparisons needed rise from six to seven.
The bound applies to comparisons of signed partial sums.

[Try the decision trees](docs/routed-signs.md) ·
[Compiled model](model/routed-signs.json) ·
[Run the checks](tools/check-routed-signs.sh)

### More than three signals

With **four signals**, even a perfect local score can fail. For
additive readings, [one table of subset sums](docs/routed-sum.md)
handles any number of signals of fixed magnitudes with independent
signs. The 64-event example uses 64 entries in place of 8,192 pairs.
This extension came from analyzing the failure of local scoring.

### How much do we need to know about silence?

An empty site reads as quiet. A collision can look quiet too.
A [48-byte model](model/routed-quiet.md) trained on small signed
sums lets a decoder ignore many possible causes of silence, even
with arbitrary symbol emissions and more events than it trained on.
For example, with 64 events and 62 nonquiet sites, it needs **no
queries about silence**. With 61 nonquiet sites, asking only about
individual events suffices. Both cutoffs are optimal under the
[instrument assumptions](docs/routed-quiet.md).

[Why the cutoff is exact](docs/routed-quiet.md) ·
[Weights](model/routed-quiet.json) ·
[Training trace](results/routed/quiet-fit.zlib) ·
[Run the checks](tools/check-routed-quiet.sh)

Can a particular instrument admit a stronger rule? A
[trained selector](model/quiet-rank.md) ranks 14,896 short programs.
It gets one counterexample per failed proposal. The
[prospective comparison](docs/quiet-trial.md) gave 15 policies up to
eight proposals per instrument. On 42 distinct eligible problems,
checkpoint costs fell from 291 to 277 to 95 to **64**. Frequency
and retrieval each scored **62**. The final model solved all 42
and missed the registered superiority criterion.

[Read the result](docs/quiet-results.md) ·
[Replay all 1,920 paths](tools/check-quiet-panel.sh) ·
[Inspect the original journal](results/quiet/attempt.jsonl)

### An 86-step prediction from two sites

The earlier search policy picked step 43 and produced a program
that reads three initial sites. The learned scoring rule certifies
that the program can drop site zero. Reading sites 84 and 86 is
optimal for this evolution. Every two-site rule that ranks a single
linear measurement by distance to a multiple of 43 can fail.

A different 58-step example pinpoints why the replayed observation
matters. Both examples are follow-ups to the original transfer test.

[Proof and measurements](docs/weighted-edge.md) ·
[Run both models](algofoundry/weighted_edge.py) ·
[All 41 checks](results/routed/physical.json)

## Two sites predict a boundary signal 20 steps later

A 47-weight policy chooses an earlier measurement. Its compiler turns
that observation into a short program. On an integer diffusion problem
the policy asked about step 7, then selected just **sites 18 and 20**
from the initial state. That is the smallest possible number of reads.

The first checkpoint found this program too. A separate proof explains
why the two-site rule works, extends it to an infinite family, and
gives an example where the guarantee fails.

[![Two selected initial sites and the resulting channel scores](demo/boundary/preview.svg)](demo/boundary/)

[Try the offline experiment](demo/boundary/) ·
[Run the example](docs/boundary-signal.md) · [Model card](model/response.md) ·
[Weights](model/response.json) · [Training and search history](results/response/training.zlib)

### Did the later training help?

On 256 fresh instruments, the final model used **2,924 site reads**
after one calibration. The untrained rule needed 3,034. The preceding
checkpoint needed 2,893 and a fit using paths alone needed 2,890.
The final model failed the registered test of cumulative improvement.
Only 51 instruments had a shorter program available.

[What went wrong](docs/response-results.md) · [Protocol](docs/response-plan.md) ·
[22 policies](results/response-test/comparison.csv) · [All searches](results/response-test/panel.zlib)

### How often should the model be overruled?

Changing one hidden row can make **one** site enough while leaving
every measurement the model sees unchanged. An exact algorithm finds
the smallest change to the model’s choices that meets a limit on
worst-case expected loss. In the 20-step example, choosing step 7
two-thirds of the time and step 19 the rest of the time matches the
best deterministic limit.

[Try the counterexample](demo/boundary/) ·
[Exact cost intervals](docs/response-regret.md) ·
[Closest policy and post hoc comparison](docs/response-projection.md) ·
[Certificate archive](results/response/projection.zlib)

## A rule learned from two opposing signals

A program trained with yes-or-no experiments chose which physical
measurements to make. On 64 constructed arrays where most signals
cancel, it recovered every optimal layout. The first checkpoint
recovered four. A 36-parameter neural network recovered seven.
The first and final checkpoints tied on all 64 arrays with diffuse signals.

**What changed?** The later program learned a familiar binomial rule.
Rescaling the first checkpoint's inputs gives exactly the same choices.
So does a model trained from scratch on just the last block. The
experiment shows how much a change in representation can explain.

[![Two measurements on the first sparse array](demo/sensors/preview.svg)](demo/sensors/)

[Try the offline experiment](demo/sensors/) · [Why a single edit can fail](docs/reduction-repairs.md) ·
[Learned rule](docs/cancellation.md) · [Weights](model/cancellation.json) ·
[Protocol](docs/reduction-plan.md) · [Full results](docs/reduction-results.md) ·
[How one measurement breaks a search lower bound](docs/probe-layouts.md)

### What happens if you correct just one ratio?

A silent sensor can outscore the true one by **2.58 to 1** after a
single exact correction. Even the best order for installing all eight
corrections passes through a state where a wrong decision is possible.
A mathematical follow-up to the trial gives sharp safety limits and
an algorithm for choosing which positions to keep exact.

[Read the paper](paper/ratios/ratios.pdf) ·
[Reproduce the failure](docs/ratio-study.md) ·
[Offline kit](paper/ratios/source.zip) · [LaTeX](paper/ratios/arxiv.zip)

For bounded **integer** responses there is another option.
[Two reads can identify the sensor](docs/endpoint.md) even when a
full sum uses 636 positions and the best exact linear residue
calculation needs six. The proof gives an infinite family and a
counterexample at the boundary. This analytical follow-up needs a
precomputed table of differences.

## One family won, one family lost

A seven-term policy trained on filters and compression decided which
array layouts to try. Across 512 new tasks it needed **7,225** judgments
to certify the same designs as the other 20 methods. A fixed shuffle
needed 9,680. A single structural feature needed 6,875. The trained rule
ranked first on one family and missed the registered transfer criterion
on the other. All 128 subsets of the learned terms were then tested
to locate the reversal.

[Results and failure analysis](docs/tiles-results.md) ·
[Pre-test protocol](docs/tiles-plan.md) · [Weights](model/committee.json) ·
[Every comparison](results/tiles/comparisons.csv)

## What does restricting every side to a power of two cost?

A staircase of 243 cells fits in **three** square tiles under a budget
of 256 slots. With power-of-two sides it needs **126** entries at that
budget. Keeping just three entries requires **768 slots**.

The [paper](paper/space/space.pdf) gives the sharp space factor in every
dimension, with an algorithm and examples attaining it. Two independent
integer computations check the finite part through dimension 29,999.
A separate argument covers all larger dimensions. On 512 previously
exposed tasks, only one needed more than twice the original budget.
This mathematics grew out of investigating the transfer failure.

[Run the construction](paper/space/) · [LaTeX and figures](paper/space/arxiv.zip) ·
[Small offline kit](paper/space/source.zip) · [Exact slot thresholds](docs/slot-frontier.md) ·
[Proof review](reviews/space.md)

## Exact search over all integer tile sizes

Two previously fixed paths missed the global minimum on 109 tasks.
Allowing all integer sides beat both those paths and exhaustive
power-of-two tiling on **95 of 512**. The independent enumeration
found 2,137,073 feasible layouts and agreed on every selected shape.
This follow-up is a mathematical search algorithm, separate from the
learned selector.

[Method and example](docs/integer-tiles.md) ·
[Standalone C++](src/mixed_tiles.hpp) · [All solutions](results/tiles/integer.csv)

## A packing rule that can cost a factor of 64

An exact calculation of which tile to double next can give the wrong
layout. With room for 32,768 slots, a staircase needs 256 dictionary
entries under the best layout. Greedy can use 16,384. The worst ratio
on these shapes grows as the square root of the capacity. There is
an exact search with at most 31 probes at this budget.

[![Two ways to pack 111 cells into 128 slots](demo/tiles/preview.svg)](demo/tiles/)

Open `demo/tiles/index.html` locally. Change the budget, step through
each doubling, and inspect or export every size pair.

[Offline lab](demo/tiles/) · [Paper](paper/tiles/tiles.pdf) · [Reproduce](paper/tiles/) ·
[Sharp bounds and examples](docs/dyadic-tiles.md) ·
[Arithmetic in Lean](formal/Tiles.lean) ·
[Run the search](algofoundry/dyadic_tiles.py)

This theorem arose while checking a development comparison. The
mathematical derivation is separate from the learned policies.

## Why first place was insufficient

On 960 unseen filter tasks the trained geometry achieved the lowest
pooled loss among 54 local methods, 164 versus 166. It lost on each
family to different competitors. The original transfer test failed.
Only two of its 83 second attempts succeeded.

The complete set of optimal training ties gives just **38 patterns of
loss on 960 tasks**. Even with perfect foresight, freely reordering
their final proposals leaves 75 tasks unsolved. Passing the original
test requires new successful formulas on at least eight of those
tasks.

[Which errors need a new formula?](docs/instrument-reach.md) ·
[Study and diagnosis](docs/instrument-results.md) ·
[Before testing](docs/instrument-plan.md) ·
[All 981 comparison rows](results/instruments/comparisons.csv)

## What transferred

A model trained on numerical filter searches then chose which lossless
compression programs to test. Its only input was the arrangement of
anonymous proposals in two search schedules. It needed **1,858 trials**
on 778 held-out monthly series, compared with 1,918 for a deterministic
shuffle and 1,927 for a predictor fitted to every historical response.
The adaptive search agent paid 1,791. One fixed feature paid 1,857.
**The preregistered test failed.** The measurements support a narrower
statement about which information matters.

| Result | What can be checked |
|---|---|
| [Seven cumulative updates](docs/committee.md) | [Seven learned terms](model/committee.json) saved 94 purchases over one feature on 164 exposed groups. An [independent replay](results/committee/growing-check.json) checked 319,140 prices. |
| [Ordering experiments](docs/air-results.md) | [Four updates](results/experiment-order/train.json), [16 trained integer coefficients](model/trial-order.json), all [45 competing policies](results/experiment-order/comparisons.csv) and [24,896 verified frames](results/experiment-order/study-proof.json). |
| [Every shared tie order](docs/shared-ties.md) | The adaptive agent saves 65–74 trials regardless of how the two actors break their score ties together. The final checkpoint's small gain over the preceding one can reverse. |
| [Minimum evidence](docs/trial-certificates.md) | In hindsight 1,550 binary observations are necessary and sufficient on the source groups. The [coding study](results/experiment-order/certificates-check.json) requires 1,601. |
| [An exact intervention](paper/transfer/transfer.pdf) | Two additional valid proofs force a worse learned experiment order. An exact [30-example repair](docs/teaching-order.md) handles all training ties in the specified class. |

The pricing experiments require each learner to certify the same
empirical optimum. An ordering changes the work and trajectory. It
cannot improve the final rate. These experiments have yet to establish
broad, cumulative algorithmic ingenuity.

## A zero that costs a bit

During work on the coding experiment, we asked how many bits a
streaming program needs just to select the least optimal Rice parameter
and report its length. For 64 unsigned 16-bit symbols with public
position the exact answer is **22**. Insist that the stored ID never
change when a zero arrives and the answer becomes **23**. Allow a
single scheduled rewrite on a zero and exactly six timings recover
22 bits, samples **34 through 39**.

[Read the unbranded paper](paper/rice/rice.pdf) ·
[LaTeX and figures](paper/rice/arxiv.zip) ·
[Offline checks](paper/rice/source.zip) ·
[Formal equivalence proof](formal/Rice.lean) ·
[Three-byte C++ implementation](src/rice_tile.hpp) ·
[Native timings](docs/rice-speed.md)

The [interactive counterexample](https://nazeeh111.github.io/research/algofoundry/rice/)
constructs two prefixes that collide if one bit is discarded, then
finds a continuation that forces different answers. The [general
theorem](docs/rice-stationary.md) shows that one extra bit always
suffices for associative, position-independent merging for any
announced block length of at least two. The reasoning and the
[table search](docs/rice-layout.md) are analytic work by the project.
The trained model did not derive these theorems.

Run these three standalone computations with Python 3.12.

```sh
python3 -m algofoundry.rice_summary 64 16
python3 -m algofoundry.rice_clock 64 16
python3 -m algofoundry.rice_stationary 64 16
```

To train the experiment selector and reproduce its most important
test, install the verification requirements in a fresh environment
with a C++17 compiler available. Use the public checkout's root.

```sh
python3 -m pip install -r requirements-verify.txt
python3 -I tools/discovery_weights.py
sh tools/check-trial-training.sh train
sh tools/check-order.sh study
sh tools/check-air-ties.sh train
```

The controller is small enough to audit every candidate weight update.
The [air protocol](docs/air-plan.md) was published before the later
months were priced. The post-study tie search sees the true answers.
It quantifies sensitivity and supplies no advice to the deployed actor.

## Earlier filters and trained models

[Open the bit lab](https://nazeeh111.github.io/research/algofoundry/width/) ·
[Run a trained policy](https://nazeeh111.github.io/research/algofoundry/precision/#search) ·
[Research paper](paper/precision/precision.pdf) · [LaTeX](paper/precision/arxiv.zip) ·
[Offline proof kit](paper/precision/source.zip) · [Model card](model/README.md) ·
[Reproduce](docs/reproduction.md) · [Downloads](https://github.com/nazeeh111/AlgoFoundry/releases)

## A missing reading and a 19-bit jump

Suppose a polynomial reading is missing at site 1. Recover it exactly
from the others, while allowing at most 1% more worst-case input
noise than the best real-valued formula. How many binary fractional
bits must the coefficients have?

At one fixed width, tightening the allowed excess from **1% to
0.9996%** raises the minimum from **102 to 121 bits**. That multiplies
the denominator by **524,288**. The [interactive proof](https://nazeeh111.github.io/research/algofoundry/width/#tolerance)
checks the [756-byte certificate](results/staircase.json) locally.
Only [eleven depths](docs/staircase.md) are ever minimal in this
interval. Try entering `0.99995102`.

Changing the width can produce a jump too. With N observations at
sites 0 and 2 through N, we require exactness through degree N − 3.
Adding a reading raises the degree by one.

[![A dip from 27 to 20 bits at width 1,537, and a growing separation between the central widths and their neighbors.](docs/precision-jumps.png)](https://nazeeh111.github.io/research/algofoundry/width/)

The [period-nine theorem](docs/window-law.md) explains the repeated
dips. An [independent calculation](docs/compressed-results.md)
confirms two adjacent widths needing 134 and 161 bits. The
[polynomial algorithm](docs/compressed-objective.md) can design a
compressed formula without visiting all the sites. It proves an
explicit tolerance guarantee at every width. A second inequality
determines whether the result is an exact minimum. These are analytic
results from investigating failures. The neural policies did not
derive the theorems. The filters at extreme degrees amplify noise
exponentially, and applying one still requires reading the data.

### Check the result locally

From the project root with Python 3.12, these commands need only the
standard library.

```sh
python3 -I verification/staircase.py
python3 -m algofoundry.compressed 1099511628427 --out build/width.json
python3 -I verification/compressed.py build/width.json
python3 -I verification/marginal_limit.py
```

The second command gives an **84-bit** minimum. The last checks a
15-reading problem with exactly one valid path among 128. No mixture
in the released model's score class can take the necessary fifth
action, regardless of how many components are added.

### Watch a weight update change a filter

Install the verification dependencies in a virtual environment.
These two cases are selected illustrations from the completed study.

```sh
python3 -m pip install -r requirements-verify.txt
python3 -m algofoundry.predict examples/prediction/surface.json --proof build/surface.json
python3 -I verification/prediction.py build/surface.json
python3 -m algofoundry.predict examples/prediction/cycle.json --budget 8 --proof build/cycle.json
python3 -I verification/prediction.py build/cycle.json
```

On the surface, the [trained weights](model/marginal.safetensors)
produce the predicted value **111**. The initial weights miss the
budget on the same input. On the cycle the first four attempts fail
and the fifth returns a valid filter predicting **104**. The command
reports both the reference work used to find the bit depth and the
individual model attempts. [Try a different checkpoint](docs/predict.md)
or [design a small differentiator and export C](docs/use-filter.md).

| Frozen comparison | What changed | What survived a stronger control |
|---|---|---|
| [338 weights, 60 problems](docs/section-results.md) | Training reduced the work of choosing integer sections on forecasts and sums. | Last-stage-only training won on sums at all five seeds. |
| [414 weights, 210 problems](docs/rounding-results.md) | At seed 101 one-shot success rose from 55 to 132, then fell to 126. | Every ordering fails on 44 grids. A fixed portfolio won with eight calls. |
| [32 weights, 180 problems](docs/marginal-results.md) | The final policy solved 57 cycles and 75 surfaces. | A linear fit solved 67 and 74. None of seven overall criteria passed. |
| [Deterministic guarantee, 290 exposed problems](docs/precision-envelope-results.md) | A cubic planner changed how rounding errors propagate. | With the same translation rule and joint check, it lowered the guaranteed depth in 200 cases, tied in 87 and lost in three. |

The one-shot tests give all actors the true minimum depth. They
measure the cost of finding a formula **at that depth**. The
[prior-art review](docs/research.md) and [protocols](docs/reproduction.md)
explain the remaining limits, including the absence of a matched
general-purpose language-model agent in those earlier studies. The original [AF3 policy](#what-happened-to-the-neural-model)
and its negative result remain available.

## How much can one experience change?

A generator gets two attempts. If its first filter fails, it can
reverse one decision and try again. Two 16-bit weights select the
first path and the decision to reverse. [Learning from a partial log](docs/trace-fit.md)
can certify the best settings across **4,294,967,296** weight pairs,
including every tie. The same log can expose where removing one
training example might change the answer.

An [exact evidence bound](docs/minimum-log.md) on 639 tasks
identifies **1,272 observations** as the smallest log that can certify
all the winners and replays for every single omission, given the
fixed policy class and geometry. The search tested 4,211 paths.
With a particular starting log of 1,683 tests already fixed,
[exactly five more](docs/five.md) suffice. A learned planner and a
fixed forecast [chose the same five tests](docs/design.md).

The [46-weight generator](model/correction.json) trains on 639 distinct
historical inputs. It used 2,160 filter tests to select seven updates.
Two stages left the weights unchanged. [Train and audit it](docs/correction.md)
or see [why ties matter](docs/deletion.md). Removing one example
changed the coefficients in [328 of 639 complete retrainings](docs/omissions.md).
A test limited to the final step detected three changes. We are
[testing whether those cases identify useful interventions](docs/contacts-plan.md).

This question led to a [general algorithm for rectangle queries](docs/grid-min.md).
After adding signed weights to rectangles on a grid, ask where the sum
is smallest inside any new rectangle and how many positions tie.
With m updates, construction takes O(m log m) time and space and each
query takes O(log m) time under the stated word model. This derivation
came from analyzing the training problem. The model did not derive
the algorithm. [Independent checks](reviews/grid-disposition.md) ·
[C++ API and 522,240 query results](docs/grid-results.md)

## Three predictions that cannot share a rule

Each of [three signals](examples/remaining.json) has exactly one
successful path. Each can be solved by a fixed mixture of predicted
rounding errors. No single mixture, however large, solves two of
them. The [exact proof](docs/remaining.md) identifies the conflicting
choices and gives a finite test for shared weights, including ties.

Starting from just the signals and allowed gains, the trainer searched
176 complete paths. It learned to switch laws when the number of
coordinates remaining after a choice drops from four to three.
Counting from the start cannot resolve the conflict. See the
[training history](results/remaining/stages.json) and
[349-byte model](model/remaining.json).

```sh
python3 -m algofoundry.predict examples/prediction/remaining-cycle.json --remaining --proof build/remaining-cycle.json
python3 -I verification/prediction.py build/remaining-cycle.json
sh tools/reproduce.sh remaining
```

This selected training example returns **32**. The three examples
were identified after the earlier evaluation. The switch repaired
all three but succeeded on only 98 of 180 exposed cases, versus 132
for the original policy. Keep the original as the default.
[Independent review and correction](reviews/sharing-laws-disposition.md)

## How the problem changed

A [learned counting rule](docs/scan-report.md) can be read in
reverse to generate pairs of graphs that are difficult to distinguish.
The same cancellation later led to [numerical filters](docs/guard-report.md)
and [compact determinant products](docs/period-results.md). A change
of representation eliminated every success in one transfer test.
That failure motivated measuring the cost of exact coefficients.
The following earlier studies separate reusable rules from the
information needed to identify them.

[Measurement paper](paper/experiments/experiments.pdf) ·
[Measurement source](paper/experiments/source.zip) ·
[Train a formula](https://nazeeh111.github.io/research/algofoundry/probes/#learn)

## When a large test is unavoidable

Give two graphs the same tree. Count the ways to map each vertex of
the tree into a graph while keeping adjacent vertices adjacent. How big
must the tree be before the counts differ?

[![Two connected 28-vertex graphs. The four final edges are paired differently.](docs/tree-wiring.png)](https://nazeeh111.github.io/research/algofoundry/probes/)

These graphs first disagree on **33 vertices**. Extend the construction
to two 88-vertex graphs and the smallest test has **1,273 vertices**.
The search finds it in 102 independent states. It receives neither the
target order nor an example tree. Change the graph size in the
[interactive lab](https://nazeeh111.github.io/research/algofoundry/probes/)
and inspect the exact integer counts.

The [proof for simple graphs](docs/hosts.md) and the
[sharp rank bound](docs/radius.md) are mathematical constructions.
The [search](algofoundry/distinguish.py) synthesizes a smallest separating
input. An [independent checker](verification/witnesses.py) tests both
the lower bound and the witness. The learned component addresses a
different question.

## Can a model skip a measurement?

The learner sees scalar scores on small trees. A training profile
eliminates incompatible weight directions from a dictionary of 77
coefficients. The surviving six terms form a classical two-mode
recurrence. The same rule handles a change of tree shape, repeated
roots and complex rates with real observations.

| Method on 96 held-out targets | Exact within eight labels | Labels with cap lifted |
|---|---:|---:|
| Checkpoint 75 | 0 | 888 |
| Checkpoint 76 | 96 | 768 |
| Final fit, 160 profiles | 96 | 768 |
| Analytic recurrence | 96 | 768 |
| Raw-score fit | 48 | 816 |
| Raw fit with supplied coordinate change | 96 | 768 |

Both checkpoints observed the **same eight values on every target**.
Swapping in another coefficient vector that fits all 75 profiles
changes all 114 first predictions, including the stress tests.
Restoring the released weights recovers every trace.

Three limits matter. The eight-label guarantee needs a structural
assumption in addition to rank. The shortcut is wrong on **17 of 18**
stress cases. A hindsight constraint on coefficient signs and support
identifies the rule in **five** profiles. The trained ordering policy
scores zero on a reversed panel. Broad cumulative improvement remains
unproven.

[Weights](model/law.json) · [Training plan](docs/law-plan.md) ·
[Frozen test](docs/law-freeze.md) · [Results and theorem](docs/laws.md) ·
[Input traces](results/law-output) · [Weight intervention](results/law-intervention.json)

### Try the fitted rule

From the checkout root with Python 3.12, use a fresh output filename.

```sh
python3 -m algofoundry.complete --input examples/measurements.json --multiplier --export fitted.json
python3 -m algofoundry.effects --input examples/interactions.json --model fitted.json
python3 -m algofoundry.complete --input examples/beyond.json
```

The first example infers a score of 469 on two adjacent centers with
two leaves each. The second evaluates a joint change in the fitted
program. The last example uses all ten measurements to avoid a wrong
extrapolation. With only part of the data the learner asks for the
next tree. See the [input guide](paper/experiments/README.md).
A [separate fitted program](docs/interactions.md) computes the product
of an entire pair-interaction matrix with a vector in two tree sweeps.

## Can a failed algorithm teach a better one what to try next?

[Try the lake experiment](https://nazeeh111.github.io/research/algofoundry/#edits) ·
[Transfer study](paper/transition/transition.pdf) · [LaTeX and checks](paper/transition/source.zip)

We rewarded the first model for giving different answers on two filters
of the same size. Without an answer key, it found a shortcut.
Its internal rule failed the new counting task in all five runs.

We trained a fresh model on pairs the first model could not distinguish
internally. In this program class, **even one new distinction** forces
one of two equivalent rules. Transfer the rule, give it the cost of a
three-site path, and the result counts optimal savings in any finite
forest. The two-junction example has a [Lean proof](formal/README.md).

On Lake Athabasca, blocking either of two sums still costs six additions.
Block both and the cost rises to seven. You can [change the restrictions
and download a checked circuit](https://nazeeh111.github.io/research/algofoundry/#edits).

| Prior experience | Exact fits after one new count |
|---|---:|
| First comparison | 0 of 5 |
| Unresolved pairs from the first model | 5 of 5 |
| No transfer, same three-site path | 2 of 5 |
| No transfer, free choice of branching examples | 5 of 5 |

The task language and second objective were designed after observing
failures. Classical matching already solves the target. Simpler controls
also found the same winners. The result identifies what information can
force the rule in a restricted setting. The original test of cumulative
neural discovery was negative.

[First weights](model/contrast.json) · [Second weights](model/second.json) ·
[Transferred counter](model/second-edits.json) · [Training and controls](docs/edits.md) ·
[Compiler for all 96 counters](docs/binary.md)

## The wrong algorithm can pass every individual test

On the path `0 — 1 — 2 — 3 — 4`, choosing move 1 or move 3 first
loses one saving. An early selector flags each mistake individually.
Ask about both and the warnings cancel. It learned XOR.

| Training pair | Errors on 3,136 individual choices | Errors on 128 whole-tree questions |
|---|---:|---:|
| Earlier pair, negative first | 0 | 65 |
| New pair, either order | 0 | 0 |

A search over **58,140 matched pairs** found teaching examples that
also determine how to combine the warnings. The learner must infer
both hidden link messages and the final operation. Two yes-or-no
answers suffice in this language. One cannot. Both orders recovered
the rule in all five runs. These deliberately designed examples came
after the original experiment. Reusing its test inputs here is a
retrospective diagnostic.

[Try both models on the path](https://nazeeh111.github.io/research/algofoundry/#selector) ·
[Proof and search](docs/fold.md) · [26 trained logits](model/fold.json) ·
[Counterexample weights](model/parity-control.json)

## Can experience teach a model which experiment to run?

In the earlier [registered study](docs/selector-plan.md), a selector
trained on three small stars picked the decisive test in all 24
structured pools. Each pool contained four unseen matrices with the
same size and identical votes from all 822 student programs, up to
relabeling. Earlier checkpoints and vote disagreement scored 25%
in expectation. The selector sees graph connections omitted by the
votes. Classical matching also scored 100% and used less CPU time.
A second panel shuffled lengths without requiring a decisive option.
Random choice scored 84.4%, a simple structural count 97.9% and the
learned and matching rules 100%.

[Learned rule](docs/selector.md) · [All 192 matrices](results/selector-matrices.json.gz) ·
[The two connected review tests](docs/twins.md)

## Two filters can teach a rule for every size

Imagine computing four sums. Sharing the middle pair saves one addition.
Sharing the two outer pairs saves two. Choose the middle first and the
better program becomes unreachable.

The diagram shows two larger examples. Each circle can save an addition.
A line means two savings conflict. A filled circle can start an optimal
program. An open circle cannot.

[![Two exact teaching instances, with the safe first choices filled](docs/teachers.png)](docs/two-filters.md)

For a model with four real coefficients and nine possible observations,
**two first-move tests suffice, and one cannot**.
Every rule passing both makes optimal choices on all finite cactus
conflicts of degree at most four. One complete test cannot force this
guarantee. The circuit result requires linear four-entry witnesses with
each entry in at most two witnesses. These deliberately constructed
filters provide 66 counterfactual labels. Both orders of a joint
perceptron fit passed. Neither single-filter fit did.

[See the proof](docs/two-filters.md) ·
[Inspect the 77- and 80-addition programs](results/pair/circuits.json) ·
[Try three smaller lessons](https://nazeeh111.github.io/research/algofoundry/#lessons)

## Can the learner invent the observation?

A follow-up removed the named cycle feature. The learner combined
degree tests, expansion and boundary counts in a small language.
After 225 filters, its simplest fit could still lose a saving. It
chose two additional examples. The first changed its weights and
the second replaced eight rounds by a loop that runs until stable.

[Explore the stopping decision](https://nazeeh111.github.io/research/algofoundry/#growth) ·
[Experiment](docs/boundary.md) · [Teaching-size theorem](docs/horizon.md) ·
[Program](model/boundary.json)

Random ordering needed five extra examples on average. Largest first
needed only one. Without the 225 initial examples, even all nine new
examples together selected a rule that can fail on a three-vertex path.
On seven larger four-arm problems the final program was exact under
every tie. Reversing the tie order let the eight-round fit reach the
same costs. This study used a designed query pool and a language
chosen after seeing the neural model fail.

## Try a discovery

The certified compiler and its independent proof checks work on a CPU.
Use Python 3.12, a C++17 compiler and Make. Install dependencies in a
virtual environment from the repository root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-verify.txt
make
python3 -m algofoundry --weights model/model.safetensors --taps 0 1 3 5 6 8 10 11 13
python3 -m algofoundry --mask examples/patch.txt
python3 -m algofoundry --certified --matrix examples/obstruction.json
python3 -m algofoundry --boundary --matrix examples/obstruction.json
```

These produce 4, 42, 23 and 23 additions, respectively. The commands print
checked programs as JSON. Add `--out build/result.json` to save to a fresh
file. Load the two-filter fit with `--priority results/pair/priority.json`
instead of `--certified`. Run the standalone checks with no installed
Python packages.

```sh
python3 -I verification/pair.py
python3 -I verification/basis.py
python3 -I verification/primary.py
python3 -I verification/horizon.py
python3 -I verification/four.py
```

Try the learned selector and the earlier control. Both return two
individual warnings. Only the first gives the correct group answer.

    python3 -m algofoundry.advise --graph examples/five.json --moves 1 3
    python3 -m algofoundry.advise --graph examples/five.json --moves 1 3 --weights model/parity-control.json

Train the compact version from scratch and apply its saved weights to a
lake. The middle command reconstructs all 32 inputs and checks the
optimizer using only the standard library.

    python3 -m algofoundry.mini --out build/mini
    python3 -I verification/mini.py build/mini
    python3 -m algofoundry.restrict --weights build/mini/selected.json --index 21 --disable 0-1 1-2

For interactive exploration open [demo/index.html](demo/index.html).
It runs without a server. Edit a coastline, compare the weights at four
training stages, inspect a matching proof or challenge a learned first
move by choosing another.

## What happened to the neural model?

[AF3 weights](model/model.safetensors) · [Original study](paper/paper.pdf) ·
[Source and standalone checks](paper/source.zip)

AF3 has **473 learned parameters**. Its two message-passing rounds score
which matching to contract. It learns from counterfactual rollouts on
one-dimensional filters. It makes one frozen pass on the primary targets
without a program archive. The [public lock](https://github.com/nazeeh111/AlgoFoundry/tree/484f4ed9072cc0932c3338b0661a4136b4edd4cd)
fixed the design, weights and test generators before scoring.

| Policy | Mean regret, five seeds | Additions, seed 101 | Exact masks, seed 101 |
|---|---:|---:|---:|
| Initial | 18.666% | 10,845 | 54 / 128 |
| First trained | 0.233% | 10,658 | 118 / 128 |
| After sparse filters | 0.904% | 10,682 | 102 / 128 |
| Released final | 1.008% | 10,675 | 106 / 128 |
| Shuffled feedback | 11.314% | 10,657 | 119 / 128 |
| Repeated first batch | 0.290% | 10,661 | 117 / 128 |
| Hand rule with neighbor tie-break | 0.211% | 10,657 | 119 / 128 |
| Certified optimum | 0% | 10,648 | 128 / 128 |

The direct cost was 14,184. Regret measures the fraction of possible
savings missed, averaged per mask. Early training helped. Further
training lost ground in every seed. The final policy reached 40 optima
in 48 matched searches, versus 35 for the early policy, but the early
policy used one fewer addition in total at the common CPU cutoff.
The simple hand rule is strong. Broad cumulative improvement and
superiority to general coding agents remain unestablished.

That failure led to the teaching experiment. Local scores can be trapped
even at arbitrary depth. A symbolic search found a sufficient observation
in a supplied vocabulary. The two-filter result relies on that change in
representation. The underlying end-block algorithm is classical. The
[prior-art review](docs/research.md) explains the narrower contributions.

## Find the evidence

| Question | Code, data and argument |
|---|---|
| How are schedules proposed and checked? | [Native engine](src/discover.cpp), [independent verifier](algofoundry/matrix.py), [circuit model](docs/witnesses.md) |
| What changed in the weights? | [Learner](algofoundry/graph.py), [training log and controls](checkpoints/research), [Safetensors export](algofoundry/weights.py) |
| Is this a clean transfer test? | [Protocol](docs/protocol.md), [sealed records](results/locked), [replay](results/reproduction), [structural bridge](docs/transfer.md) |
| Why do the anonymous scores fail? | [Obstruction](docs/cycles.md), [16-choice challenge](https://nazeeh111.github.io/research/algofoundry/#limit) |
| How can an unbounded policy be certified? | [Sharp 27-vertex cutoff](docs/cutoff.md), [191 witnesses](results/basis/cases.json), [three-filter teaching](docs/three-filters.md) |
| Is reuse faster? | [Benchmarks](bench/README.md), [changing-field comparison](results/stream/summary.json). Saving additions sometimes slowed execution. |

Source and weights use the [MIT license](LICENSE). The [land layer](data/README.md)
is public domain. The demo includes Geist fonts under the
[SIL Open Font License](demo/fonts/OFL.txt). All four papers are unbranded
research drafts with internal reproducibility checks.
