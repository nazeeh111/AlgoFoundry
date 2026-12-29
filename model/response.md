# Model card · Choosing an observation to synthesize a shorter program

[Weights](response.json) · [Training](../bench/response_train.py) ·
[Every purchase and update](../results/response/training.zlib) ·
[Discovery and execution](../algofoundry/response_search.py) ·
[Boundary example and proof](../docs/boundary-signal.md)

The 47 learned integer weights rank earlier measurements. The generated
program can then run many times without access to any training history.
The program takes a small number of samples of a signed array and
identifies the channel of the final signal. A separate exact checker
rejects incorrect coefficients before deployment.

## Information and cost

An instrument has an unknown unit lower triangular matrix $B$ over
the integers. The array contains vectors $Z_0,\ldots,Z_n$. At every
time $t$ the response

$$
 Y_t=\sum_{i=0}^t B_{ti} Z_i
$$

is promised to be a unit coordinate vector times an element of
$\{-2,-1,1,2\}$. The channel can change arbitrarily. Only the channel
at the final time matters. Every sequence of legal responses is
realizable by solving for the input vectors in order.

At design time the terminal row is public. A **calibration** reveals
one complete earlier row, as could be obtained by exciting each site
individually. The accounting charges for the complete row. The program
can be used on future instances of the same instrument. Each nonzero
coefficient then costs one **read** of an input vector. The model
never sees a hidden input vector, a family name, future prices or
unopened earlier rows while choosing a calibration. The environment
and calibration contract are synthetic. A scientist who knows the
mechanism may be able to compute a row directly.

```python
import json
from pathlib import Path
from algofoundry.boundary_signal import row
from algofoundry.response_search import search

policy = json.loads(Path("model/response.json").read_bytes())
program, history = search(row(20), row, policy, budget=1)
assert history == [(7, (2, 13, 4), 2)]
assert program.taps == ((18, 9), (20, 4))
program.check(row(20), row(7))
```

Call `program.select(read)` with a function returning the actual
vector at an initial site. A measurement program is certified only
for the stated input promise. A few readings cannot check all
earlier times for violations.

## Program space and verification

The exact baseline reduces the final row modulo each odd prime through
59 and modulo four. It keeps the one with fewest nonzero terms. Any
of these moduli preserves the nonzero final amplitude.

For a prime $p$ in the same set, choose a time $t<n$ and a nonzero
scale $u$ modulo $p$. Construct the row

$$
 W_i=u B_{ni}+B_{ti}\pmod p
$$

with the earlier row extended by zeros. Score each channel by the
distance of its weighted sum to the nearest multiple of $p$. The
score vector before taking distances is $uY_n+Y_t$ modulo $p$.
A strict decision is guaranteed when both $u$ and $2u$ have distance
greater than two. An earlier signal can diminish the gap to any
one rival by at most two. If the test fails there is a nonzero
terminal amplitude $a$ such that $ua$ is a legal earlier amplitude
modulo $p$. Put the two contributions on distinct channels and
interchange them. The same observed vector gives different correct
answers. Thus no decoder of that mixed vector alone can be universal.
Any nonzero multiplier of the earlier row can be absorbed into $u$
by rescaling the observation, so the search covers every such
two-response mixture over those primes. It does not cover several
earlier responses, arbitrary composites or arbitrary programs.

At $i>t$ the coefficient is already determined up to a nonzero
factor. At $i=t$ the earlier diagonal is one. The lower bound on
reads for a pair $(p,t)$ is the number of nonzeros strictly after
$t$ plus one if no legal scale can erase the diagonal. Some monic
completion attains the bound since it can set every earlier entry
to $-uB_{ni}$. Prune a pair if even the lower bound cannot improve
the current best count.

Once a row is measured, an equal-scale histogram finds the optimum
without trying each full program. A nonzero $B_{ni}$ vanishes for
exactly the scale $-B_{ti}/B_{ni}\pmod p$. Count these votes, add
positions at which both rows vanish, and select the legal scale
with most cancellations. Every improved program is rebuilt from the
two rows and checked. This is a supplied compilation algorithm.
Learning controls the order of the measurements.

## How the policy learns

The model assigns one integer dot product to each surviving pair
$(p,t)$. The best ranked period at each time places the whole row.
Ties prefer the smaller period and then the later time. The model
file lists features in execution order. The first 17 encode position,
period and relative distances. The next 12 cover the diagonal,
support sizes and price bound. Fourteen compare the terminal prefix
with a right-aligned suffix, treating that suffix as a possible earlier
row. The remaining four describe sparsity and the floor. Features
use units of $1/256$ and weights use units of $1/10000$. Equality
and pattern tests are human-supplied. The score is a learned linear
combination, without a retrieval index.

In each block the entering checkpoint orders all measurements.
Training buys every row that could improve the original baseline,
including unproductive purchases. Exhaustive feedback removes
dependence of the training labels on whether the initial ordering was
lucky. There is no claim that the weights reduced that census cost.

For every surviving action the label is the positive part of the
reduction in reads. On each problem with some gain, normalize those
gains into a probability distribution over actions. Fit by full-batch
softmax cross entropy with squared-weight regularization. Problems
with no improving action are charged and retained but supply no
gradient. Each stage takes 120 steps on all examples so far, starting
at the rounded previous checkpoint. The training script specifies
the moment updates. No task-specific refit occurs in deployment.

| Block | Inputs | Calibrations | Improvable | Baseline reads | After first purchase | Available savings |
|---|---:|---:|---:|---:|---:|---:|
| Counts | 266 | 1,127 | 12 | 542 | 538 | 15 |
| Paths | 342 | 2,095 | 69 | 947 | 848 | 105 |
| Products | 570 | 8,461 | 102 | 5,171 | 5,069 | 146 |

The counts block uses translated and squared binomial rows and a
shifted composition array. The paths block changes local walk weights.
The products block uses rising products, partition recurrences and
three variable-coefficient controls. Orders range from 7 through 44.
Exact duplicate terminal inputs are discarded in chronological order.
The last two columns count first purchases by the **entering** rule
and full-census potential relative to the baseline. The first block
therefore reports the zero-weight prior's performance.

Training the model and controls took 5.70 process seconds in one
recorded run. The archive contains 1,178 inputs by exact generation
parameters and terminal digests, 11,683 row purchases, every block's
120 updates and pre-update losses, and the fitted controls. The
[separate verifier](../verification/response_oracle.py) reconstructs
the inputs and all 77,629 candidate period and time pairs and
enumerates every scale for each.

## Limitations and controls

The development program search first identified a pattern on a
reflected boundary evolution by exhaustive enumeration. That family
was left out of fitting but had already been inspected. At 13
illustrative time horizons the final policy, first checkpoint,
second checkpoint and pooled fit all found a two-site decision after
one calibration. The all-zero prior did so on none. A fit with
permuted labels did so on nine. These are diagnostic cases, with
no demonstration of cumulative superiority. The proof in the
[boundary study](../docs/boundary-signal.md) covers the independent
mathematical generalization, including a comparison beyond the
training period cap.

The training archive includes a 392-parameter tanh network trained
for 360 steps, single-block fits, reversed and pooled schedules,
a within-input permutation control, and two fits with feature blocks
removed. At deployment all these models are frozen. A weight change
does not demonstrate that the policy discovered the mathematical
basis or that it can outperform a hand-coded rule using the same
features.

## Reproduce

Use Python 3.12 and NumPy for training. The tested NumPy version is
2.5.5. All deployment and isolated arithmetic checks use the standard
library.

```sh
sh tools/check-response-search.sh
python3 -B -m algofoundry.boundary_signal 20
```

Load the compressed record with
`json.loads(zlib.decompress(Path("results/response/training.zlib").read_bytes()))`.
The final JSON is sufficient to run the search alone. Every returned
program includes its actual sites and integer coefficients. All files
are provided under the [project license](../LICENSE).
