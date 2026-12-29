# Model card · Finite memory for a replay learner

[Model](routed-replay.json) · [Compiler](../bench/routed_replay.py) ·
[Fit history](../results/routed/replay.zlib) ·
[Independent checker](../verification/routed_replay.py) ·
[Memory theorem](../docs/routed-replay.md) ·
[Diagnostic policy](replay-probes.json) · [License](../LICENSE)

## Intended use

Reproduce the exact behavior of a small learner as signed signals
arrive, including the effect of different task orders. The starting
weights are zero. At each step the reference learner uses every
comparison observed so far. The compiled program keeps only a state
number between calls. The same static table serves many streams.

A task gives three positive integer magnitudes. All three signals
choose signs and channels independently. Each channel reports its
sum. The first signal is marked. Every sign choice and placement
must identify its channel without ambiguity. Ambiguous tasks raise
an error. The five features have already been selected in
[the earlier study](routed.md). This is a fixed representation
throughout the stream.

```python
from algofoundry.routed_replay import load

model = load()
left = model.advance(0, (2, 4, 1))
right = model.advance(0, (2, 4, 3))
assert model.observe(left) == model.observe(right)
assert model.split(left) != model.split(right)

for state in (left, right):
    new = model.advance(state, (2, 3, 4))
    print(model.observe(new))
```

The two lines are `(-3, 2, -2, 1, 0)` and `(-2, 2, -1, 0, -1)`.
With just the initial weights, the input to this last step would
have been identical.

## Outputs and costs

The JSON contains the common input alphabet and three deterministic
machines. Initialize each stream with state 0. States are specific
to one machine and model version.

| Mode of `load` | Returned after each task | States | Bits per stream |
|---|---|---:|---:|
| `weights` | Five integer coefficients | 117 | 7 |
| `advice` | −1, 0 or +1 for the earlier preference | 25 | 5 |
| `success` | Whether that advice recovers the target student | 15 | 4 |

These are optimal fixed-width counts for persistent information.
Ordinary Python objects take more space. The three tables and
alphabet together use 15,053 bytes in canonical JSON. A single
program has additional code, working memory and input costs.
Students, tests, fit histories and original observations are not
needed at deployment.

`policy(state)` exports the five weights with zero padding for
the existing decoder. Its guarantees cover the observed tasks.
Certify a specific new book with `algofoundry.routed.checked`.
To save literal weights alongside a local state index use
`split(state)` and `join(weights, index)`. The index is below
ten and is required in the worst case. Do not use the bare
weight vector as a replay checkpoint.

## Training and evaluation

Run `sh tools/check-routed-replay.sh` with Python 3.12. The compiler
reads the selected feature mask from the prior model. It generates
125 tasks through magnitude five and evaluates 27,000 placements
with signs. The 54 solvable tasks collapse to 25 sets of feature
differences. A reachability search trains from every new combination
of prior weights and accumulated comparisons. It records 5,166
distinct fits and 29,290 integer updates. Partition refinement merges
states whose entire future outputs agree. Zero mistakes trigger
zero coefficient changes. The next state can still change if a
previously unknown comparison may matter later.

The independent verifier covers arbitrary positive magnitudes, checks
every update and every one of the 46,175 transitions before compression,
then proves each retained state can be distinguished from every other.
The released SHA-256 is
`d6dc27c57998f43247b0896f56770f5ddd6fce6166a7c4ca2ea7cc20a7886ed6`.

## Diagnosis

The separate 4,020-byte policy in `replay-probes.json` identifies
an unknown initial state from its five reported weights and at most
four task trials. A trial may first restore the complete initial
checkpoint, including all its replay information. The policy
operates on a diagnostic copy. It cannot reconstruct lost history
from bare weights. Only the initial replay state is identified,
not the particular past tasks or their order.

```sh
python3 -B -m algofoundry.replay_probes
sh tools/check-replay-probes.sh
```

Read the [diagnostic conditions and control](../docs/routed-probes.md)
before interpreting a successful identification. The table is
synthesized by exact search using the compiled learner as its
environment. It has no statistical training set or unseen test
performance estimate.

## Limits

The theorem concerns a deterministic update, a specified alphabet
and fixed tie rules. It does not bound memory for solving the
decoding problem itself. The earlier universal score could simply
be supplied in advance. The student success output is tied to
the exact [earlier student protocol](../docs/routed-transfer.md).
Changing the comparison rule, feature order, task semantics or
student may invalidate these tables. This is a follow-up to
the exposed decoder study. It supplies no evidence of autonomous
discovery of the proof or a gain over general-purpose agents.
