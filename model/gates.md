# A learned library for exact 16-bit function tables

[Weights](gates.json) · [Training](../bench/gate_fit.py) ·
[Program compiler](../algofoundry/gate.py) · [Protocol](../docs/gate-plan.md)

The model learns which small integer programs should be available
to a new lossless compressor. It is trained on the change in actual
storage after fitting a line and a nonlinear correction. A curve
that makes one tile cheaper can have zero value after another
curve has already solved it.

Each checkpoint contains 32 pairs of unsigned 16-bit instructions.
At deployment, the final dictionary needs 128 bytes. A program sums
the two instruction outputs. Each instruction describes a signed
quadratic, cubic or hinge term on the 64 positions of a block. The
model chooses the operands. The grammar and fitting method are
human designs. See the [instruction definitions](../algofoundry/gatecodec.py).

The training set comprises 3,267 distinct tiles of other mathematical
tables. The [journal](../results/gates/learning.json) records the
course, the measured counterfactual costs by digest and every
dictionary change. Run `sh tools/check-gate-plan.sh` to regenerate
the observations, refit the weights and compare all bytes.
A [separate model](gate-risk.json) learns to predict cost from
nine sampled values using additive regression trees. Its small
development gain did not warrant using it for the primary method.

## Use the compiler

From the repository root use Python 3.12. This example exercises
the actual compiler on a simple known function, the positive part.

```python
from algofoundry.gate import discover, load

p = 7
infinity = 0x7f80
words = []
for x in range(65536):
    if (x & 32767) > infinity:
        words.append(0x7fc0)
    elif x & 32768:
        words.append(32768)
    else:
        words.append(x)

weights = load("components")
image, trials = discover(words, p, weights)
assert all(image.evaluate(i, weights) == y for i, y in enumerate(words))
print(image.size(), len(trials))
```

Give the compiler a complete array of unsigned 16-bit outputs, indexed
by the input bit pattern. Use seven stored fraction bits for bfloat16
or ten for binary16. The nonfinite convention maps positive infinity
to itself, negative infinity to negative zero and all NaNs to a
positive canonical quiet NaN. Special cases are checked. The weights
need only be loaded once. The compiled image does not contain
training examples or an index of prior solutions.

The compiler requires the truth table, checks it and changes its
representation. It cannot certify an arbitrary supplied table as
an approximation to a real function. The experiment uses two
separate reference calculations to do that. Benefits on an
unseen function, processor or memory system require measurement.
No large language model or general-purpose agent is packaged here.
