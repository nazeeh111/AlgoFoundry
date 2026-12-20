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
