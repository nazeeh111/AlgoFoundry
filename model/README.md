---
license: mit
tags:
- algorithm-discovery
- program-synthesis
- graph-neural-network
- numpy
- combinatorial-optimization
- safetensors
---

# AlgoFoundry AF3

A small open-weight graph policy for synthesizing exact addition circuits.
It ranks shared subexpressions in one-dimensional filters, sparse matrices
and translated arrays. Its output is a score for a legal reuse operation.
The supplied compiler builds a complete program, then a separate checker
expands the program to input coefficients.

[Source and training records](https://github.com/nazeeh111/AlgoFoundry) ·
[Run the interactive experiments](https://nazeeh111.github.io/research/algofoundry/) ·
[Transfer paper](https://github.com/nazeeh111/AlgoFoundry/blob/main/paper/transition/transition.pdf) ·
[AF3 study](https://github.com/nazeeh111/AlgoFoundry/blob/main/paper/paper.pdf)

## What transferred between experiments?

The additional controllers below are separate fitted programs.
A coefficient is interpreted by its named algorithm. No model
accesses a network service or language model when invoked. A
geometric policy constructs a filter. An experiment-order policy
chooses which proposal to evaluate while learning such a program.

[Exact integer weights and training references](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/config.json)
are checked against the selected updates by
[the deployment reader](https://github.com/nazeeh111/AlgoFoundry/blob/main/tools/discovery_weights.py).
It also verifies the earlier correction, intervention, beam,
remaining-depth, acquisition, mixture, screening and measurement
order models. The JSON representations are the actual deployed
numbers, including exact integer priorities.

| File under `model/` | What the decisions use | Scope of the evidence |
|---|---|---|
| `read-order.json` | One conditional choice of which forecasts to buy. | The [proof-menu study](https://github.com/nazeeh111/AlgoFoundry/blob/main/paper/transfer/transfer.pdf) identifies two valid optional rules whose combination forces a worse learned first measurement across all ties. |
| `centering.json` | A threshold on the largest scaled spread selects one of two rounding geometries and an integer offset. | Four updates on 816 exposed tasks used 5,292 disclosures. All 24 family orders ended at the same coefficients with different training costs. |
| [`cancellation.json`](cancellation.md) | Four nonzero integer coefficients reconstruct adjacent response ratios. | [Training](../docs/cancellation.md) took 133 observations, or 36 under a compact active prior. On a [locked panel](../docs/reduction-results.md) rescaling the first checkpoint recovered every later choice. |
| [`cancellation-net.json`](cancellation-net.json) | 36 signed weights for a log-ratio network with 12 hidden units. | [Trained on 73 pulse pairs](../bench/cancellation_net.py). It found seven of 64 sparse layouts directly and 22 after rational projection. |
| `committee.json` | Seven signed weights on single fields and products, including how often a test appears among optimal or nearly optimal programs. | [Seven cumulative updates](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/committee.md) used 164 historical groups. The final rule cost 3,785 purchases on these same groups. All 319,140 training prices were checked. On the [new layout families](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/tiles-results.md) it used 7,225 judgments versus 6,875 for near support. The test failed. |
| `trial-order.json` | A 16-component integer dot product on anonymous schedules, with four nonzero final coefficients. | In [the registered transfer test](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/air-results.md) this ordering paid 1,858 trials against 1,918 for a shuffle and 1,791 for an adaptive agent. The cumulative-transfer criterion failed. |

The `trial-order.json` policy was trained on 16,699 numerical outcomes, including
additional historical audit labels. The 778 air-series measurements
came from a later-month partition of the Beijing multi-site dataset.
Every study actor had to recover the same exact policy, so the order
alone cannot improve its final coding rate. The adaptive competitor
spent 10,601 additional simulated fits. A post-study sensitivity
analysis shows it saved 65–74 actual queries under every shared tie
order. Treat ties between intermediate checkpoints as consequential.
The [shared-order analysis](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/shared-ties.md)
includes orderings reversing their ranking. None of these comparisons
establishes broad self-improvement.

From the repository root, after installing the verification
requirements, run

    python3 -I tools/discovery_weights.py
    sh tools/check-trial-training.sh train
    sh tools/check-order.sh study
    sh tools/check-air-certificates.sh
    sh tools/check-air-ties.sh
    python3 -I tools/air_summary.py

The numerical and coding panels use Python 3.12, NumPy and a
C++17 compiler. Independent readers check both the full
trajectories and the counterfactual lower bounds. Runtime on a
heavily shared processor can differ substantially from the released
CPU clocks. For dataset provenance, preprocessing and reuse see
[the CC BY 4.0 attribution](https://github.com/nazeeh111/AlgoFoundry/blob/main/data/air/README.md).

## Learn a decision, then certify the result

The [precision study](https://github.com/nazeeh111/AlgoFoundry/blob/main/paper/precision/precision.pdf)
asks whether a fitted decision can transfer to new filters under
a fixed experiment budget. The following are separate seed-101
policies trained from their own source cases. They do not share
weights with AF3. All six binary files have matching JSON exports,
training histories, comparison actors and an independent scalar
[reader](https://github.com/nazeeh111/AlgoFoundry/blob/main/tools/signal_weights.py). The [configuration](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/config.json)
specifies the dimensions and file digests. The smaller discrete
rules are `model/scan.json`, `model/scan-expanded.json` and
`model/round-short.json`.

| Model in `model/` | Parameters | Updates | Supervision and test |
|---|---:|---:|---|
| [guard.safetensors](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/guard.safetensors) | 468 | 1,536 | Learn from failed graph constructions. All seeds regressed on derivative filters. |
| [period.safetensors](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/period.safetensors) | 252 | 384 | Choose edits in a product construction. All eight test primes succeeded, as did fixed controls. A change of representation defeated every trajectory. |
| [section.safetensors](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/section.safetensors) | 338 | 768 | Predict work after choosing an integer section. The final fit improved over initialization in both families. Last-stage-only training won on sums for every seed. |
| [round.safetensors](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/round.safetensors) | 414 | 288 | Use the expected cost over all orders. One-proposal successes at 0, 96, 192 and 288 updates were 55, 132, 132 and 126 out of 210. |
| [round-joint.safetensors](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/round-joint.safetensors) | 414 | 288 | Refit with a cue about a pair of rounding errors. The joint rule solved 130 of 210. |
| [marginal.safetensors](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/marginal.safetensors) | 32 | 288 | Learn eight signed perturbation distributions from binary choice trees. It solved 57 of 90 cycles and 75 of 90 surfaces. A linear fit solved 67 and 74. |

### Run the weights

From this repository's root with Python 3.12, run

    python3 -m pip install -r requirements-verify.txt
    python3 -I tools/signal_weights.py
    python3 -m algofoundry.predict examples/prediction/surface.json --proof build/surface.json
    python3 -I verification/prediction.py build/surface.json
    python3 -m algofoundry.predict examples/prediction/cycle.json --budget 8 --proof build/cycle.json
    python3 -I verification/prediction.py build/cycle.json

The inputs are deliberately selected examples. The first prediction
is 111. The second is 104 and takes five attempts to find, with
all eight charged. A miss returns status 3. The trained policy
chooses integers given the depth and real optimum. The separate
solver finds and certifies the depth unless supplied with `--bits`.
The model cannot take credit for the reference solver's search.
See [inputs and checkpoint interventions](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/predict.md),
[training and tests](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/reproduction.md) and the
[interactive section solver](https://nazeeh111.github.io/research/algofoundry/precision/#search).

### Scope of the evidence

The 32-weight study used all 210 older rounding tests as source
data. New tests changed the signal space to cyclic sequences and
bivariate polynomials. Stages of 96 updates each processed earlier
derivative, forecast or sum, and change or gap problems. At inference
the model estimates the absolute residual cost of alternative integers.
It receives no stored solution. Even with unrestricted mixture size,
one [necessary decision is impossible](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/marginal-results.md).
This explains one of the 34 reachable misses. None of the seven
registered joint criteria passed. Use these policies to experiment
with fixed, exactly checked mathematical objectives. High-degree
formulas can greatly amplify noise and are unsuitable for deployment
without a separate error analysis of the signal and hardware.

## An exact counterexample to sharing weights

The separate [scheduled policy](https://github.com/nazeeh111/AlgoFoundry/blob/main/model/remaining.json)
is a small rational model. The trainer priced all 176 paths across
three selected examples. It learned two distributions and one
cutoff, switching at three remaining coordinates. A fixed distribution
can solve at most one of these examples. The fit uses exact arithmetic
on rounded inputs. It requires no task lookup at inference. The case
selection and candidate clocks are retrospective. Prior cases were
replayed during training. This specialized repair solves all three
training cases but only 98 of the 180 exposed grids. Use
`python3 -m algofoundry.predict examples/prediction/remaining-cycle.json --remaining`
to run it. The file has SHA-256
`0e92f57b7976c27718cae903de3239c1f92201d22038f8cee797b9cb8467f6dc`.
See the [method, proofs and limitations](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/remaining.md).

## Learning to replace a measurement

The release also contains three separate fits for exact tree programs.
They were trained on scalar measurements and are independent of the
AF3 network. [Try both the success and the counterexample](https://nazeeh111.github.io/research/algofoundry/probes/#learn)
or read the [study](https://github.com/nazeeh111/AlgoFoundry/blob/main/paper/experiments/experiments.pdf).

| File | Function | SHA-256 |
|---|---|---|
| `model/law.json` | 77 integer coefficients of a rational map, six nonzero | `c0e7ac80f95bf939dca6a775922ce39cb536688ebf438cee219d82ecd84a2dfa` |
| `model/query-order.json` | Seven logistic weights at update 1,024, seed 101 | `5450063d23d13dd9843a5c09dfc3a3f4840a729f938f71e9fce7a18455aa09b5` |
| `model/interaction.json` | Gluing and extension arrays fitted from five labels | `186cc7f880790b1a4d08d0abd90786326eef6ddae39aff97ce6d80b5c4e31609` |

Each of 160 training profiles for the expression consists of ordinary
tree scores from a two-mode family generated by enumerating connected
edge sets. The two rates in each coordinate are distinct. A separate
1,024 tasks train the probe policy. The full training records are in
`results/laws/`. Inference reads the weights and a current measurement
map. Use integers or strings containing exact fractions.

    python3 -m algofoundry.complete --input examples/measurements.json --multiplier
    python3 -m algofoundry.complete --input examples/beyond.json
    python3 -m algofoundry.effects --input examples/interactions.json

The first command asserts a marked rank bound of four and commutation
of the edge operator with residual multiplication. It needs no more
than eight ordinary measurements under those promises. Without the
commutation assumption, use the second form, which takes up to ten.
The algorithm cannot test either promise from the queried labels.
A training example refines the space of exact rational maps. The first
unique fit occurred after 76 profiles. It succeeded on 96 held-out
cases at the cap of eight, tying the known recurrence. It was wrong
on 17 of 18 stress cases. The policy got no probe right on 256 reversed
cues. A restricted hindsight search recovered the same recurrence in
five profiles. These fits do not support general-purpose prediction,
noisy labels, or broad claims of growing algorithmic ingenuity.

## Files and scope

The main weights are the final seed-101 checkpoint, fixed before scoring.
They are supplied in **Safetensors** (18 float64 arrays, 473 values) and
the compiler's line-oriented AF3 format. The SHA-256 digests are

| File in source tree | SHA-256 |
|---|---|
| model/model.safetensors | `993097fded4add6f3b799c3bb80a205a2facbb3d32d08e6f4b03a6c2482cb45c` |
| checkpoints/research/101/echo.af | `5576172b17d01bf88946c0534937ab521f53a96f4d51e140877416cc51de2958` |

Each hidden vector has eight components. Two rounds alternate mean
messages from matching proposals to input entries and back, with tanh
activations. Inputs are log proposal size and log incidence degree.
The proposal grammar and candidate shortlist come from the compiler.
The network cannot generate arbitrary source code. It uses no language
model, retrieval, task names or test-time updates.

A **separate model** in `model/priority.json` has four integer weights and
a selected cycle observation. It is trained on 225 constructed scalar
filters using exact counterfactual supervision. Inference checks a finite
certificate before using the priority on eligible cactus conflicts.
A later two-filter fit with unconstrained coefficient magnitudes is in
`results/pair/priority.json`. Its input grammar was designed following
the neural model's failures. Neither fit is an update to AF3.

The later `model/boundary.json` joins a synthesized observation to four
integer weights. The learner searched 433 short programs and 625
weight settings using the same 225 filters and a pool of nine queries.
A guarantee emerged after two additional queries. The second changed
only the stopping instruction. All 90 remaining settings were certified
by the separate mathematical test. The compiled executor supports the
selected expression on checked cactus conflicts. This experiment used
a hand-designed search language. Trying the largest first used fewer
labels than the disagreement method. See the
[paper supplement](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/boundary.md).

## Experiment selectors

These three JSON files are fully trained categorical models. The standalone
compiler and test commands select them separately from the AF3 network.

| File | Logits | Function |
|---|---:|---|
| `model/selector.json` | 20 | Learn the link messages from three global answers with a supplied OR reduction |
| `model/fold.json` | 26 | Learn the link messages and the reduction from two designed examples |
| `model/parity-control.json` | 26 | Failed transfer control, exact on the earlier two examples and every individual tree query |

The [training plan](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/selector-plan.md)
specifies the first study. The last two models are a follow-up after review.
A message travels in each direction on the remaining tree after removing
marked vertices of odd terminal cycles. The logits select the discrete
operations. Exact marginalization on the training set and Adam updates are
reproducible. At inference, the decoder takes a maximum from each group
without search. The model sees the proposed moves and the graph structure.
The student committee by itself has less information. An analytical
matching baseline performs as well on the registered selection trials.

The fold model predicts whether **some** individually proposed degree-two
choice is unsafe on an ordinary tree, or a subquartic tree with optional
odd cycles attached at leaves. It assumes the learned terminal detector
and correct input validation. The result says nothing about compatibility
of multiple simultaneous moves. The two filters are purposely constructed.
The later tests on the original trial inputs are retrospective. See the
[protocol](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/aggregate-plan.md)
and [proof and controls](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/fold.md).

    python3 -m algofoundry.advise --graph examples/five.json --moves 1 3
    python3 -m algofoundry.advise --student --rows examples/query-2.json

## Learning the cost of simultaneous changes

A follow-up studies exact addition counts under simultaneous restrictions
on reusable sums. The target operator sums closed neighborhoods in a
forest. All five transferred fits learned an exact procedure after a
single cost observation on three sites. A scratch fit on the same path
succeeded in two seeds. Allowing scratch to query branching inputs
also succeeded in all five. The matching recurrence is classical.

| File | Logits | Purpose |
|---|---:|---|
| `model/edits.json` | 14 | Ten logits from the two-answer model and four new charge logits |
| `model/contrast.json` | 26 | First comparison model, a failed transfer control |
| `model/second.json` | 26 | Fresh model trained on pairs with the same first-stage hidden histogram |
| `model/second-edits.json` | 14 | Second transition adapted to count savings from one scalar observation |

The compact fit `results/mini/selected.json` is a further 14-logit
counter. Run `python3 -m algofoundry.mini --out build/mini` to regenerate
the full two-stage trajectory on 32 inputs. A separate
[Lean check](https://github.com/nazeeh111/AlgoFoundry/blob/main/formal/README.md)
tests the decoded fields and the exact implication for two junctions.
The general [Boolean compiler](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/binary.md)
replays incorrect candidates too. It is human-designed.

The two contrast stages use no source optimization labels. The graph
construction, finite program class and prior structural detector are
supplied. Conditional training is a repair after observing failure on
this corpus. Transferring the second recurrence can succeed even if its
original output labels are wrong. Selecting the second distinct score
in the original scan also worked. Use the charge models for counting,
not the intermediate comparison classifiers.

    python3 -m algofoundry.restrict --disable 0-1 1-2
    python3 -m algofoundry.restrict --weights model/second-edits.json --disable 0-1 1-2
    python3 -m algofoundry.mini --out build/mini
    python3 -I verification/mini.py build/mini

[Proof, actual outputs and controls](https://github.com/nazeeh111/AlgoFoundry/blob/main/docs/edits.md) ·
[Interactive example](https://nazeeh111.github.io/research/algofoundry/#edits)

## Run the released weights

From the source checkout or the complete model snapshot, use a Python
3.12 environment, Make and a C++17 compiler. The full Hub bundle also
places the Safetensors file and configuration at its root.

```sh
python3 -m pip install -r requirements-verify.txt
make
python3 -m algofoundry.weights --verify-only
python3 -m algofoundry --weights model/model.safetensors --taps 0 1 3 5 6 8 10 11 13
python3 -m algofoundry --mask examples/patch.txt
python3 -m algofoundry --certified --matrix examples/obstruction.json
python3 -m algofoundry --boundary --matrix examples/obstruction.json
```

The verification command uses the official Safetensors loader, checks
every tensor, regenerates the native AF3 file, compares all 70 rounded
priority entries, tests 65,536 ordered neighborhoods and runs a checked
filter program. Use `--out model.safetensors --verify-only` on that module
to check the top-level copy in the Hub bundle. This custom architecture
requires no downloaded executable model code or pickle deserialization.

## Training data and compute

For each of five seeds the actor sees 256 dense, 864 sparse and 384
patterned scalar filters with no more than 32 taps. Tasks are generated
from scratch. At a decision the entering policy tries up to twelve
legal contractions and completes each by greedy scoring. The next
action mixes the current policy, a lowest-cost completion and uniform
exploration. The training target is a softmax over negative costs.
Eight epochs of Adam fit each accumulated prefix. Losses, shuffled-label
controls, repeated-data controls and the collected decision graphs are
in `checkpoints/research`. Seed 101 made 360 main updates on 2,209
informative decisions. Five seeds including controls took 1,543 seconds
elapsed on one heavily shared ARM64 host. No GPU was used.

## What the evaluation supports

The public [evaluation lock](https://github.com/nazeeh111/AlgoFoundry/tree/484f4ed9072cc0932c3338b0661a4136b4edd4cd)
predates scoring. Across 128 held-out grid tasks, direct evaluation cost
14,184 additions, and a matching/cover certificate established 10,648 as
optimal. The released checkpoint used 10,675, attaining 106 exact optima.
The earlier dense checkpoint used 10,658 and a hand rule 10,657.
Averaged over five seeds, normalized regret fell from 18.666% to 0.233%
after dense training and rose to 1.008% by the end. The same-seed
shuffled control beat the release for two of five seeds. Simultaneous
bounded-mean intervals include zero. A causal population advantage
and progressive cross-family gains have not been established.

The separate certified ranker and tree counters have proofs on their respective input classes. All trained neural checkpoints have an explicit
cyclic counterexample. The demonstration lets users test the obstruction,
change labels through input edits, and see the teaching calculation.

## Intended use and limitations

Research, teaching, and offline optimization of integer reduction schedules.
For supported inputs the algebraic verifier checks exactness. General minimum
cost is not promised. The grammar excludes negative terms, cancellation,
arithmetic bit shifts, continuous weights and recursive programs. Floating
point reassociation, real array boundaries, overflow policies and memory
traffic require new checks. Do not deploy generated programs in a high-stakes
system on the strength of these experiments. Runtime gains were sensitive to
the reduction operator, implementation, machine load and input changes.
Source and weights use the MIT license. Natural Earth supplies public-domain
test geometry, and the included Geist fonts retain their SIL Open Font License.
