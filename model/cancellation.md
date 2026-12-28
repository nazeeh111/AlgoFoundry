# Cancellation program

[Weights](cancellation.json) · [Learner](../algofoundry/cancellation.py) ·
[Training history](../results/cancellation/training.json) ·
[Method and limitations](../docs/cancellation.md)

This exact, sparse model synthesizes a reduction of an integer
signal to a signed score. A zero predicts cancellation. Its output
is proportional to the response, in units set by a common factor.
It is not a probability.

The JSON contains a degree and 30 signed weights, four nonzero.
The first 15 are the numerator, the rest the denominator. Each
block uses graded monomials in the number of steps, zero-based
position, left setting and right setting. The exact order is given
by `terms(2)`. Generation evaluates a rational transition once per
step and clears denominators. Inference requires only these weights
and the fixed interpreter. No stored example or external lookup is
used. All arithmetic uses unbounded integers and fractions.

```python
import json
from pathlib import Path
from algofoundry.cancellation import coefficients, score

rule = json.loads(Path("model/cancellation.json").read_text())
row = coefficients(rule, 4, 1, 1)
print(row)                         # (1, 4, 6, 4, 1)
print(score(row, [2, -2, 1, 0, 0]))  # 0
```

```sh
python3 -B -m unittest -v tests.test_cancellation
python3 -IB bench/cancellation_train.py
python3 -IB verification/cancellation.py
python3 -IB bench/cancellation_active.py
python3 -IB verification/cancellation_active.py
```

Run the commands at the project root. Retraining compares against
the archived versions. The creation mode refuses existing outputs.
The [full script](../tools/check-cancellation.sh) also checks every
hypothesis in the small-prior experiment.

The training run uses only synthetic local field and word-counting
experiments. The two mechanisms share an exact algebraic structure.
In the growing run ten parameter replacements occur across 73
contexts and 133 purchased bits. The first block learns a false
extrapolation. The final two blocks select the same program. The
last block by itself can also arrive at it. A separate active
selector reaches a quadratic certificate in 36 measurements, after
using the earlier result to set a compact proposal class.

These weights rediscover the adjacent binomial coefficient relation.
The input representation and polynomial search space were designed
by the investigators. The program has a proof for the stated
positive settings and exact integer signals. Arbitrary floating point
data, noisy measurements, running-time gains and general algorithm
invention are outside that guarantee. Code and parameters use the
[project license](../LICENSE).
