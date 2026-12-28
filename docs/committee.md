# Which experiments would change the best attainable cost?

In the [coding test](air-results.md), an agent that simulated 10,601
hypothetical failures needed 67 fewer real trials than the frozen
priority model. We can predict the **exact change in optimum cost**
under any one additional rejection by counting only two levels of
the current objective. We can also score how widely the decision is
shared among the current optimizers. This is an input to further
learning. It does not give the complete replacement program.

[Reference selector](../algofoundry/committee.py) ·
[Exhaustive small tests](../tests/test_committee.py) ·
[What the query can reveal](trial-certificates.md)

## Count the possible replacements

A policy selects two distinct tests in order on each row. A test ID belongs
to just that row. Let $D$ denote the disclosed failures. We price
every policy $h$ optimistically, with all other results treated as
successes. Write its cost as $L_D(h)$, the total number of failures
through the first success or exhaustion on each row. Write
$m=\min_h L_D(h)$. An as yet unbought test $x$ can raise a given
policy's cost by zero, one or two units. Call this increase $d_x(h)$.

In each row the current offer is the first test if it is outside
$D$, the second if only the first is in $D$, and absent if both
are in $D$. An offer can be the same already bought success as in
another fit. The selector removes exactly those successes before
paying for anything. The following counts use the potential offers
before that removal.

* $V$ and $W$ count policies costing $m$ and $m+1$.
* $A_x$ and $B_x$ count policies at those respective levels offering $x$.
* $T_x$ counts policies at the minimum offering $x$ first with
  their second test already in $D$.

**Proposition.** For every unbought test $x$,

$$
 \min_h L_{D\cup\{x\}}(h)-m =
 [A_x=V]+[T_x=V\ \text{and}\ B_x=W].
$$

*Proof.* A policy's contribution increases precisely when it offers
$x$. It increases by two precisely when the offer is first and the
second is an already known failure. The old minimum is still
attainable exactly when at least one minimizing policy escapes the
increase. If none does, the only ways to attain $m+1$ are a
minimizer increasing by one or an old $m+1$ policy escaping any
increase. No higher level can improve. An old minimizer always
remains within two units. This proves the formula, including $W=0$.

The equality tests refer to integer counts. Rounded shares need
never decide whether an intervention is forced. An optimizer can
change even if the minimum cost stays fixed. A model using these
counts can therefore behave differently from the agent that examines
the changed programs.

## Compute the counts without enumerating pairs of actions

Collapse actions that return the same vector of ordered pairs on
the whole batch. Keep the earliest parameter in the declared order.
Give one vote to every constant action and one to every triple of
a legal cut and actions for its left and right side. Distinct triples
can induce identical behavior. This is an explicit choice of measure.
It affects the shares. Positive multiplicities do not affect either
test of unanimity.

For a cut $c$ and side $S$, let $L_{c,S}(a)$ be the contribution
of action $a$ on that side. A left action contributes exactly as
many copies at level $z$ as there are right actions costing
$z-L_{c,\mathrm{left}}(a)$. The symmetric formula applies on the
right. Thus we can count occurrences of every offer by summing
over individual actions at $z=m,m+1$. Each side needs only its
own minimum and the multiplicity one step above it. For $n$ rows,
$u$ cuts and $a$ actions, dense arrays take $O(n(u+1)a)$ work
and $O((n+u+1)a)$ cells. There is no loop over the $a^2$ pairs.
The number of possible failure subsets visited by training can
still be exponential.

The feature vector contains the 16 earlier incidence features and
ten new measurements. These include $A_x/V$, $(A_x+B_x)/(V+W)$,
the two exact equality flags, retry and two-unit shares, which
position is currently being priced, and two symmetric disagreement
scores. Fractions are floored in ten-thousandths. The policy score
is a sum of integer multiples of single entries or products, with
each product divided by 10,000 and rounded down. A constant first
entry of 10,000 lets one representation express both kinds of term.

## Check the proposition

Run `python3 -m unittest -v tests.test_committee` from the repository
root with the verification dependencies installed. The enumeration
visits every subset of nine possible failures and constructs all
constant and split programs explicitly. Each offered test is also
checked by an ordinary refit after adding just that failure. The
fixtures realize all three possible changes. Another test checks
the older priority loop and the exact stopping decision, including
single-row schedules with no legal cut.

The counts use no undisclosed outcome. They weight programs by how
they use a pending proposal. This differs from predicting the
proposal's outcome from a committee of classifiers. The wider
ideas of [query by committee](https://cris.huji.ac.il/en/publications/query-by-committee/)
and [differential inference](https://arxiv.org/abs/1301.3847) predate
this construction. Any benefit of changing the learned priorities
requires its own comparison on new inputs.

## How the selector learns

[Build the training stream](../bench/committee_data.py) ·
[Train](../bench/committee_train.cpp) ·
[Reconstruct the stream independently](../verification/committee_inputs.py) ·
[Replay the purchases](../verification/committee_replay.cpp)

The learner reuses 68 groups of numerical experiments and 96 groups
from the previous coding experiment. All are **training data for this
model**. In particular the earlier air-quality test has lost its
status as a test for this model. The program sees the four numerical
families in order, then the coding pilot, particulate measurements
and dew points. The cumulative roster sizes are 18, 36, 52, 68, 80,
122 and 164. The scientific question concerns reuse on later problems.

Start with a zero score. At each stage replay the history available
so far for every proposed weight vector. Each simulation pays one
unit for a previously undisclosed binary label. Minimize the sum of
purchases needed to certify optimality, including successes. The
learner has the outcome tables for simulation. This is offline
optimization of an adaptive policy. It would be incorrect to charge
only the winning simulation as the cost of collecting training data.

A move multiplies old coefficients by eight and adds a signed power
of two from 1 through 32 times the previous largest absolute
coefficient (at least one) to one term. Divide by the common divisor
and remove zeros. Try each nonconstant field alone. After a nonzero
move, also try each field multiplied by the higher numbered input
of the last selected term. This is a restricted search for interactions.
At equal cost prefer no update, then fewer nonzero terms, a single
field, lower ordered input indices, smaller magnitude and lower signed
step, in that order. Features and operations were supplied by humans.
The choice of terms and coefficients is learned.

The trainer caches states by disclosed failures. A success can remove
an offer but cannot change any other offer or its priority. Up to the
first rejection in score order the trainer can thus count all unseen
successes at once. It discards the cache between groups and stages.
The [independent reader](../verification/committee_training.py)
regenerates the legal moves, choices and cumulative rosters. It prices
each proposal by selecting **one** still unpaid experiment at a time.
It checks the price on each group, including proposals that lost.
Neither the cache nor prior query outcomes enter the deployed weights.

Run the compact test with Python 3.12, the verification dependencies
and a C++17 compiler. It uses synthetic groups and tests all seven
modes. The mutation test moves one purchase between groups without
changing the sum, and requires the independent reader to reject it.

```sh
sh tools/check-committee.sh smoke
```

For a real fit, run the following from the repository root. Choose a
fresh output path. Training histories can be regenerated using only
the tracked outcomes. The check rebuilds them independently.

```sh
mkdir -p build
c++ -O3 -std=c++17 bench/committee_train.cpp -o build/learn
c++ -O3 -std=c++17 verification/committee_replay.cpp -o build/replay
python3 -B -m bench.committee_train --driver build/learn --folder build/fit
python3 -I verification/committee_inputs.py build/fit/lessons.txt
python3 -I verification/committee_training.py --file build/fit/growing.json \
    --executable build/replay --out build/fit/checked.json
```

The controls limit the vocabulary to the original incidence fields
(`static`), the ten added fields (`support`), or their union without
products (`linear`). The `fresh` control resets the weights and uses
only the current family. It has one update per family and a smaller
optimization budget. The `reversed` mode adds the same groups in
reverse family order. The `permuted` mode rearranges labels within
each group using the tie ranks as indices. This last control preserves
the number of failures but can couple a label to tie priority. It is
a sensitivity check, not an exchangeability test.

### Checking interleaved monthly records

The two coding signals share a calendar. In the stream, episode 80
is the first dew point group and episode 81 is the first particulate
group. The sequence alternates to the end. Training adds particulate
groups before dew points even though dew points come first in each
month. The learner selects records by their source tags.

The first exporter assigned episode IDs from the seven stage sizes
as though each family occupied a contiguous block. The independent
purchase replay rejected this assignment on group 80 in the fresh
control. We corrected the exporter to walk the serialized headers.
The verifier separately reads the group tags from its own reconstructed
stream. The change affects the IDs in update six of the growing
model and updates six and seven of the fresh control. Comparing the
initial and corrected records shows no change in trial costs, ranking
or weights. Both the interleaving and an intentionally incorrect
42-group assignment are exercised by the smoke test.

## The seven learned updates

[Released weights](../model/committee.json) ·
[Complete simulated charges](../results/committee/growing.json) ·
[Independent receipt](../results/committee/growing-check.json) ·
[Native process clocks](../results/committee/growing-clock.json)

On the final 164 training groups, the learned rule paid 3,785
experiments. Training afresh with one update on any single family
selected the same rule, prioritizing support alone. This cost 3,879
across the seven separate family fits. The reduction of 94 is measured
on the data used to choose terms. It cannot establish transfer.

| New evidence | Groups so far | Before the update | After the update |
|---|---:|---:|---:|
| Heat | 18 | 675 | 541 |
| Aperture | 36 | 890 | 867 |
| Wave | 52 | 1,542 | 1,518 |
| Fringe | 68 | 1,836 | 1,827 |
| Coding pilot | 80 | 2,069 | 2,060 |
| Particulate series | 122 | 3,337 | 3,308 |
| Dew point series | 164 | 3,791 | 3,785 |

Each row holds the available evidence fixed while comparing consecutive
programs. Rows have different numbers of groups. The native trainer
priced 3,907 candidate updates on 319,140 group and rule combinations.
Their simulated purchases sum to 8,654,358. Reusing disclosed training
outcomes makes this possible without buying that many distinct labels.
The native update clocks sum to 184.93 CPU seconds, excluding input
construction, independent verification and the original measurement
campaigns. The independent replay checks all losing candidates too.

A triple `[i,j,w]` contributes `w * floor(x[i] * x[j] / 10000)` to the
priority, where `x[0] = 10000`. The [ordered inputs](../algofoundry/committee.py)
and the [original 16 fields](../algofoundry/trial_priority.py) define
the indices. The greater score wins. The final terms reward support
among current minimizers, support including the next cost level and
use on a retry. They penalize a long uninterrupted stretch of first
positions in a chart. When a first test would expose a known failed
retry, the interaction with near support becomes more important and the
interaction with first-position frequency subtracts priority.
These are descriptions of the coefficients. They do not establish
a causal mechanism for out-of-sample improvement.

To fit the policy again and compare the complete deterministic log,
use `sh tools/check-committee.sh train growing`. To replay the existing
training data, use `sh tools/check-committee.sh check growing`. For
deployment, pass the decoded JSON triples, schedules, a verdict callback
and a tie seed to `algofoundry.committee.run(rows, terms, buy, seed)`.
A callback returns a Boolean, true on failure. The output includes the
chosen design, final loss, price and full path. Only one label per
callback is consumed.

## Same-history comparison

Every candidate in the following table was frozen and run on **the same
164 exposed groups**, with the same unmodified outcomes and deterministic
tie order. An early checkpoint had not trained on all these rows when it
was formed. This retrospective comparison cannot turn any of them into a
prospective test. The particulate and dew point columns group by source,
even though the files alternate in calendar order.

| Rule | Heat | Aperture | Wave | Fringe | Pilot | Particulate | Dew point | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No weights | 675 | 367 | 888 | 365 | 250 | 1,379 | 539 | 4,463 |
| Support, update 1 | 541 | 349 | 705 | 319 | 232 | 1,241 | 492 | 3,879 |
| Update 2 | 524 | 343 | 675 | 321 | 233 | 1,262 | 485 | 3,843 |
| Update 3 | 521 | 342 | 655 | 318 | 238 | 1,266 | 488 | 3,828 |
| Update 4 | 517 | 341 | 651 | 318 | 242 | 1,284 | 487 | 3,840 |
| Update 5 | 516 | 340 | 650 | 318 | 236 | 1,277 | 485 | 3,822 |
| Update 6 | 518 | 338 | 649 | 321 | 233 | 1,249 | 483 | 3,791 |
| Update 7 | 515 | 338 | 652 | 319 | 233 | 1,245 | 483 | 3,785 |
| Mixed batch order | 525 | 342 | 660 | 321 | 237 | 1,240 | 485 | 3,810 |
| Linear fit | 523 | 339 | 661 | 323 | 237 | 1,248 | 484 | 3,815 |
| Delete all products | 522 | 341 | 665 | 321 | 236 | 1,271 | 487 | 3,843 |
| Permuted labels | 542 | 355 | 713 | 328 | 236 | 1,249 | 494 | 3,917 |
| Earlier trial order | 550 | 351 | 734 | 335 | 255 | 1,347 | 511 | 4,083 |

There are measurable reversals. Update four saved nine purchases on
its training prefix but cost twelve extra across the complete history.
Update seven improved the overall count by six without improving the
newly added dew point column. Removing products cost 58 purchases.
Allowing a separate linear fit recovered 28 of these.

The [mixed control](../bench/committee_order.py) assigns whole groups to
the original seven cohort sizes in a deterministic permutation of their
indices. Only the entry stage changes. The labels, tie ranks and final
roster are identical. Both growing and mixed used 3,907 proposed updates
and 319,140 individual prices. They required 8,654,358 and 7,023,306
simulated purchases respectively. Their training clocks cover 184.93
and 68.81 CPU seconds. A matched number of prices permits different
amounts of work. This one permutation cannot identify an optimal order.

[All group prices](../results/committee/historical.json) ·
[Mixed audit](../results/committee/mixed-check.json) ·
[Linear audit](../results/committee/linear-check.json) ·
[Permuted audit](../results/committee/permuted-check.json)

The first release of the cumulative model was
[retrained from clean tracked inputs](https://github.com/nazeeh111/AlgoFoundry/tree/f4eb5fb7178194fbd3e55d673302892929e4a71e).
Rebuilding both executables and recalculating the 3,418,080-byte
training stream reproduced the deterministic training history,
seven coefficient triples, all charges and replay digest
`f28bf72ac9530941883ea963c5f78aeb7819b64ab9941a87c6146d709c6cd011`.
Timing was measured anew. The exported file has SHA-256
`f293cce615e28132b10878162c38a38bef5b8214ac148db782c29f2c70686795`.

After building `build/learn` and `build/replay` as above, run the
following in a fresh output folder. The matrix includes the permuted
model deployed on the original labels. Its own optimization prices are
on the permuted stream and need not agree.

```sh
python3 -B -m bench.committee_data --out build/order-stream.txt
python3 -B -m bench.committee_order --driver build/learn \
    --stream build/order-stream.txt --folder build/order-fit
cmp build/order-fit/mixed.json results/committee/mixed.json
python3 -IB verification/committee_order.py --executable build/replay \
    --folder build/order-fit --out build/order-check.json
cmp build/order-check.json results/committee/mixed-check.json
python3 -IB verification/committee_matrix.py --executable build/replay
```
