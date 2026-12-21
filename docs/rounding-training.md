# Training from all reachable rounding orders

The [plan](rounding-plan.md) disclosed the earlier tests. This note
records the training choices and pilots before evaluating either new
family. The [mathematics](rounding-math.md) specifies the integer
coordinates, the distribution used to start rounding and the
differentiable order graph.

## Experience

Train on 64 derivative grids in each of three stages. Within each stage
use 16 trials per dimension from four through seven and draw the degree
from 4 through 19. The stages use reflected noise profiles, directional
trends with jitter and independent noise levels. Each grid uses one
of three rational slacks, 1/100, 1/75 and 1/125. At this point only the
derivative objective is used. A deterministic prefix is fixed by the
[revision announcing this study](https://github.com/nazeeh111/AlgoFoundry/tree/7ae0cc003703ff1661e893e7ee4eef02de64d6d9).

For each grid, test the smallest-variance order on increasing dyadic
gains starting at one. Let the first success have gain C. Collect
feedback for every reachable order at C, C/2 and a random integer
strictly between. The saved [experiments](../results/round-source/)
include the calibration attempts, distinct terminal coordinates,
norms, multiplicities, counts by depth and hashes of the state
transitions and model inputs. The terminal cost may be bad for all
orders at a particular gain. Keep these cases. Collapse any state
whose actions all have the same successor in the training graph.
Ignore a graph with a constant root for gradient updates. Recompute
all intermediate features with [the generator](../algofoundry/round_source.py).
Its temporary cache is unnecessary at deployment.

## Policy and update

Given the exact mean and covariance of the remaining coordinates,
predict which one to round next. A shared network with 30 inputs and
12 hidden units scores coordinate j with

$$
 s_j=x_j^\top a + c^\top\tanh(B^\top x_j+b).
$$

There are 414 parameters. Each row includes scalar uncertainty and
phase, the index and two rank indicators, ten measures of conditional
movement or correlation, and ten comparisons of pairs of coordinate
choices. See the [feature implementation](../algofoundry/rounding.py).
A comparison estimates the quadratic displacement of rounding j
then i, and of rounding i then j. For instance with
$d_j=\operatorname{round}(m_j)-m_j$, the displacement of j then i is

$$
 \frac{d_j^2}{V_{jj}}+
 \frac{\operatorname{dist}(m_i+d_j V_{ij}/V_{jj},\mathbb Z)^2}
      {V_{ii}-V_{ij}^2/V_{jj}} .
$$

These estimates look ahead two positions in a quadratic approximation.
In the last pair they can encode the alternative rounded coordinates.
They never call the full signal objective or try another complete
ordering. They are supplied to all full-input learned actors. Analytic
controls use the same pair estimates. A reduced learner sees only
the first ten descriptors. Another sees the first twenty. A third
loses position and the two explicit rank features. These interventions
test dependence on a supplied approximation and the coordinate order.

For an order that produces weighted numerator cost J at gain G, put
$r=(J-GR)/(G\epsilon R)$. The loss is
$$
 \mathbf 1_{\{r>1\}}+\tfrac12\min(2,\log(1+r)).
$$
The dynamic program differentiates the expected loss over all
orders of a training grid. The number of distinct orders includes
all permutations even when many map to the same filter. Separate
fits use failure alone or $\min(3,\log(1+r))$ alone. Deployment
uses the first maximum after rounding scores to multiples of
$10^{-6}$. A prior order and the training records are never inputs
to the primary actor.

Use 96 Adam updates per stage. Each minibatch starts from four grids,
one per dimension, with all their informative gain choices. Shuffle
batches in cycles within each stage. Replace every fourth update of
each later stage by earlier experience drawn uniformly by stage,
keeping the group index. The learning rate declines from 0.025
toward 0.005 on a cosine schedule within each stage. Use seeds
101, 211, 307, 401 and 503. Preserve initialization and the three
stage boundaries. Release seed 101 at 288 updates, irrespective of
future outcomes.

The [controls](../algofoundry/train_round.py) repeat stage one, use
only the last stage, shuffle the three batches at each within-stage
time, reverse the three blocks, randomly permute outgoing action
assignments within states, fit a linear rule and make the input and
loss interventions above. The shuffled and reversed streams preserve
the entire batch multiset at each within-stage learning rate.
Repetition and last-only preserve the number of updates but may
process different numbers of states. The evolutionary comparison
evaluates four pairs of opposite perturbations on one batch sampled
from each group of eight consecutive updates. It moves toward the
top two. It uses 288 batch evaluations, with fewer distinct batches.
The number of actual scoring calls and training clocks are reported
separately. No equality of total training time is assumed.

## A short program competitor

A second learner uses an explicit small expression class. Give it
the same 30 descriptors rounded to seven decimal places. Enumerate
all nonzero one-term scores with coefficient one or minus one
and all primitive pairs with coefficients from
$\{-3,-2,-1,1,2,3\}$. There are $60+435\cdot28=12{,}240$ scores.
For each program follow its deterministic path on every training graph,
breaking ties by coordinate order. Minimize total failures. Break ties
by total excess r capped at 32 per episode and rounded to millionths,
then number of terms, absolute coefficient sum and enumeration order.
This computes an empirical optimum in the stated class. Training
compares many programs, while deployment computes only the selected
score. [Native search](../kernels/round_sparse.cpp) and
[packing and selection](../algofoundry/round_sparse.py) are included.

## Pilot decisions

The first run used the first four grids of each stage and 24 updates
per stage, seed 101. At the previously known minimum depth the final
fit made 37 valid proposals across the 60 previous prediction and
sum grids versus 23 with initial weights and 36 with shuffled edges.
The second used the first 24 grids per stage, 96 updates each and
the same seed. These counts were 38, 23 and 30. The fixed pairwise
vote yielded 39. The two fitted policies succeeded on 148 and 145
of the 192 previously studied derivative tasks respectively. The
pairwise vote succeeded on 151. The pilot numbers include the
development cases that motivated these rules. They were used to
select the scale and check for a learning signal. They are not
estimates of generalization.

The [recorded pilots](../results/round-pilots/) include the programs,
weights, case-level decisions and the order diagnostic. The two-term
pilot program changed at both stage transitions. Its
final expression was twice the average absolute induced displacement
with clipping, minus the largest logarithmic two-coordinate displacement.
It achieved 111 valid proposals on the 216 training episodes.
The rule search used a different optimization objective from the
neural model. Neither model is selected on the new tests.
