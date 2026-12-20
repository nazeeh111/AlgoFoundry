# AlgoFoundry

**Can learning on one problem remove experiments on another?**

AlgoFoundry is an open-weight research project on discovering algorithms
from executable tests. Its neural search policy learned useful choices
early and regressed with further training. A follow-up identified one
transferable rule exactly, including what makes it fail.

[Run the experiment](https://nazeeh111.github.io/research/algofoundry/probes/#learn) ·
[Paper](paper/experiments/experiments.pdf) · [LaTeX and offline checks](paper/experiments/source.zip) ·
[Model card](model/README.md) · [Reproduce](docs/reproduction.md) ·
[Downloads](https://github.com/nazeeh111/AlgoFoundry/releases)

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
[SIL Open Font License](demo/fonts/OFL.txt). All three papers are unbranded
research drafts with internal reproducibility checks.
