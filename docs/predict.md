# Run a fitted filter designer

Use Python 3.12 with the verification dependencies installed. The
[program](../algofoundry/predict.py) takes a signal specification,
an optional list of readings, a checkpoint and a budget. It computes
the real optimum, extracts the response to rounding each free
coordinate and scores the next integer using the learned law.
Each complete attempt is checked against the original moments
and exact noise limit. No source-example lookup is required for the
final weights.

## Observe one decision change

```sh
python3 -m algofoundry.predict examples/prediction/surface.json --bits 4 --updates 0
python3 -m algofoundry.predict examples/prediction/surface.json --bits 4 --updates 288
```

The first command deliberately fails with exit status 3. Both have
one proposal, the same four-bit depth and the same observations.
The path changes from `000000` to `001000`, where 1 means the
alternative neighboring integer. The weighted numerator cost falls
from 900 to 896, crossing the exact limit $3036868/3375$. The samples
are values of $100+3x^2-7y+2xy+xy^2$. The predicted value at
$(-1,-1)$ is 111.

## A case that needs more trials

```sh
python3 -m algofoundry.predict examples/prediction/cycle.json --bits 6 --report build/one.json
python3 -m algofoundry.predict examples/prediction/cycle.json --budget 8 --proof build/proof.json --report build/eight.json
python3 -I verification/prediction.py build/proof.json
```

The first returns status 3 with cost 376. The search gives costs
376, 376, 376, 378, 374, 382, 376 and 384. The fifth attempt
satisfies the limit $4070704/10875$. On these readings the signal
is $100-2i+i^2+\mathbf1_{i\ {\rm odd}}(3i+4)$. Its value at
time −1 is 104. [Only one possible path works](marginal-results.md).
The search runs the full eight attempts, or every path when there
are fewer than eight. It returns the first success.

These two illustrations were selected retrospectively. All four
one-shot checkpoints and the paired search traces are compared to
the original sealed records in [the inference tests](../tests/test_predict.py).

## Your own signal

Start with the [cyclic](../examples/prediction/cycle.json) or
[surface](../examples/prediction/surface.json) JSON. The examples
include integer values. Other readings may be rational strings. Omit
`readings` to inspect the formula and sites first.

* `degree` sets the polynomial degree, `size` the number of free
  coordinates and `lag` the positive prediction distance. Set
  `tolerance` to a positive rational such as `"1/100"` and `noise`
  to an empty list for unit observation errors, or one positive
  integer bound per site.
* For a cycle, set `period` to 2 or 3 and `drift` between zero and
  the degree. Keep `extras` empty. Readings run in chronological
  order from time zero. The target is minus the lag.
* For a surface set `period` and `drift` to zero. Supply `size`
  additional integer pairs in `extras`. They extend the initial
  triangular core one site at a time, preserving downward closure.
  The returned `sites` list specifies input order. The target is
  the point (−lag, −1).

Without `--bits` the reference solver separately determines the
minimum and proves it. Its proposed coefficients are withheld
from the actor. On success the saved proof uses the model's actual
numerator. With `--bits` in 0 through 80 the actor runs at that
depth without a minimum claim. The reference cap can end in an
unresolved outcome. A failed policy trial is not an infeasibility
certificate. `--updates` selects 0, 96, 192 or 288 steps at seed
101. The final actor loads [Safetensors](../model/marginal.safetensors)
and checks every scalar against the signed-off JSON export. Earlier
checkpoints come from [the training history](../results/marginal-fit/learn-101.json).
Default budget is 1. The two new families and assumptions are
defined [mathematically](prediction.md).

## Experimental two-law fit

The post-v1.2.0 option `--remaining` uses a separate policy fitted to
three previously exposed failures. Its input format is unchanged.
It permits one proposal. Omit `--updates` and `--budget`.

```sh
python3 -m algofoundry.predict examples/prediction/remaining-cycle.json --remaining --proof build/time.json
python3 -I verification/prediction.py build/time.json
```

The 21 readings are $2i^3-3i+20+\mathbf1_{i\ {\rm odd}}(9-2i)$.
At $i=-1$ the prediction is 32. The model learned to use different
weights at the beginning and end of the solve. The original model
misses this selected example. It performs better on the full exposed
study and remains the default. See the [scope of the result](remaining.md).
