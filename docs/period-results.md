# What the search learned about compact determinant products

The [construction](periodic.md) controls noise in an asymptotic
family of integer differentiation filters. One compact block needs p
rows of representatives with equal summed squared increments at every
lag. A consecutive row supplies the global maximum guarantee. Using
p such rows gives the smallest possible number under that particular
sufficient condition at primes at least five. The constraint on the
step lengths is separate.

On eight held-out primes the trained policy found compact blocks for
all eight. A static mixture of the same choices and an ordinary fixed
score also produced solutions. Changing the permitted lists of
representatives led to **zero successes in 3,168 trajectories**.
Consequently the comparison fails its joint criterion, even though
the learned policy improved on initialization in the original
representation.

[Question](periodic-plan.md) · [Protocol and hypotheses](period-freeze.md) ·
[Public freeze](https://github.com/nazeeh111/AlgoFoundry/tree/83b8a3d27267896101ee94ffd0c7a6b1f7aa4976) ·
[Learned policy](../model/period.safetensors) · [Report](../results/period-report.json)

## Regenerate a block

From a checkout root with NumPy and Safetensors installed, run the
following commands. The first builds a C++17 library with the same
name on macOS and Linux.

```sh
mkdir -p build
c++ -std=c++17 -O3 -Wall -Wextra -pedantic -shared -fPIC kernels/period.cpp -o build/period.so
python3 -m algofoundry.compact --prime 67 --start 0 --out build/block.json
cmp examples/compact-67.json build/block.json
python3 -m algofoundry.compact --verify build/block.json
```

The [example](../examples/compact-67.json) uses 45 actual edits,
scoring 196,020 alternatives. The largest step is 130 against a
limit of 132. Each nonzero lag up to reflection has 4,489 pairs.
Orienting by that lag makes the sum of the steps zero and the
sum of their squares 6,643,720 at every lag. This is an integer
certificate of common local behavior. The explicit determinant
rows provide global control. The product has order 148,137 at one
and degree 4,623,666. It is represented by the multiplicities of
130 possible steps. Expanding this high-degree polynomial is
unnecessary for verification. A different seed or start may exhaust
its search budget.

The following first successes by edit count are measured over six
starts with each method. The last column searches across all 66
methods and is a hindsight diagnostic.

| p | Successful starts for released policy | Fewest edits for that policy | Largest step of that block | Fewest edits across methods |
|---:|---:|---:|---:|---:|
| 37 | 6 | 14 | 67 | 12 |
| 41 | 6 | 21 | 75 | 12 |
| 43 | 6 | 22 | 81 | 16 |
| 47 | 4 | 25 | 88 | 18 |
| 53 | 2 | 78 | 98 | 22 |
| 59 | 4 | 52 | 112 | 30 |
| 61 | 3 | 44 | 115 | 32 |
| 67 | 3 | 45 | 130 | 40 |

## What changed in the weights?

The 252-parameter policy uses residual scale and the time since
the last energy improvement. It chooses among 12 ways of ranking
the next edit, including a random choice, squared distance with
different movement costs and two covariance-based metrics. Training
compares returns from three trials at the same start with different
action draws. At deployment the frozen model still samples actions.
Its score table is computed from its weights alone.

The numbers below refer to the original representation with 48 starts
per policy. A range is the minimum and maximum over the five training
seeds. The medians of success and work are taken separately. Every
failed start is charged its full budget.

| Procedure | Median successes | Range | Median proposals |
|---|---:|---:|---:|
| Initial | 27 | 25–28 | 17,019,424 |
| 128 updates | 33 | 30–36 | 14,443,136 |
| 256 updates | 32 | 27–34 | 14,635,820 |
| 384 updates | 34 | 28–36 | 14,207,568 |
| Repeat early | 32 | 30–35 | 14,787,468 |
| Recent only | 36 | 30–38 | 14,064,920 |
| Rearranged experience | 30 | 29–36 | 15,656,932 |
| Broken reward | 16 | 11–35 | 19,072,056 |
| State-independent mixture | 35 | 31–37 | 14,286,208 |
| Inverse teacher | 15 | 10–19 | 17,997,712 |

Using the registered lexicographic comparison of successes then work,
the final policy beat initialization and scrambled feedback at all
five seeds on this representation. It beat the first full stage at
only three seeds, recent experience at one and the state-independent
mixture at one. The mixture uses the final policy averaged over
training-state frequencies. Its performance suggests that learning
a choice distribution accounts for much of the success. The study
does not establish a benefit of reacting to the state or accruing
older experience.

The best fixed search across all 48 starts achieved 30 successes
in 13,720,056 proposals. It used a quadratic move cost scaled by
0.75. The released seed 101 achieved 34 in 13,108,604 proposals.
Its search loop used 0.584 CPU seconds compared with 0.547 for the
fixed score. Validating the additional successes also took time.
The best single actor by the final outcomes was the recent-only
fit at seed 211, with 38 successes. These observations do not justify
switching the released weights after the fact.

## Stress test and audit

Each permuted input changes the relation between the index of a
representative and the legal moves. The target condition is unchanged.
There is no proof here that all these new restricted dictionaries
contain a solution. The result therefore establishes a failure of
the full procedure with the new representation. It does not isolate
a particular cause of that failure. Every method used 20,557,728
proposals across the permuted inputs and none succeeded.

The [audit](../verification/period_panel.py) reconstructs the tasks,
action choices, deployed weights, covariance transform and final
histograms. Its [separate native kernel](../verification/period_ranks.cpp)
expands the quadratic objective using a precomputed norm. The original
kernel directly scores the difference vector. It checks every eligible
edit, including the random ordering of ties and the exceptional
admission of immediate successes. It reproduced all 2,427,005,056
proposals, 1,687 [successful trajectories](../results/period-ranks.json)
and the reported absence of solutions within budget for all other
starts. These are trajectories and can repeat a design.

The [feedback histories](../results/period-fit/) include 115,200
training searches across 25 fitted feedback policies, including
controls, with 916,191,432 proposals in total. The separate five
inverse teachers saw 122,880 examples and 2,949,120 sampled alternatives.
All training and setup calls used 42.18 CPU seconds in total.
The [test cases](../results/period-panel/) cost 130.02 CPU seconds,
including preparation and validation. See the [training](../results/period-cost/)
and [evaluation](../results/period-eval-cost/) clocks. Development
pilots, the independent audit and replication are additional costs.
There is no evidence that adjusting parameter count alone would
solve the observed representation failure.
