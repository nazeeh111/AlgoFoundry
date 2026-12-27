# How much does a saved measurement buy?

The [transfer result](teaching-order.md) counts reads from an existing
array. In a separate timing study the original learned order made
166,141 reads, 12,087 fewer than the refit. **The fastest method for
the whole task was direct batched evaluation.** The data do not show
a speed advantage over computing all the prices that way.

[Benchmark](../bench/read_cost.py) · [Independent reader](../verification/read_cost.py) ·
[All 816 records](../results/read-cost) · [Audit and timings](../results/read-cost-check.json)

## Same starting point

This is an exploratory study after seeing the transfer outcomes.
Every method gets the identical expanded prefix tree, path order and
continuous optimum. Scalar evaluation constructs and checks a formula
for each path using the original submission API, including validation,
bookkeeping and a rational loss. Batched evaluation uses the known
operator form to assemble all free coefficients and apply one integer
matrix product. It bounds intermediate magnitudes before using 64-bit
arithmetic. There is no validation of a general user-supplied formula
in that optimized path. Both return every exact price.

The other three methods see existing forecasts on those parent records.
They round values on access and prove a Boolean decision with the
enlarged library. The original and fixed policies were trained with
the smaller library. The refit was trained with the enlarged library.
The bounds for each instance, access, comparisons, proof search and any
direct fallback are timed. Common code and policy objects are already
loaded and the lists of active inequalities cached. Each invocation has
new submission and feedback logs. No agent may reuse another's answers.
On every repeat all methods have to produce the same Boolean vector.

## Results on 82,368 paths

| Method | Forecasts read | Inequalities tried | Direct prices | CPU seconds by repeat | Median |
|---|---:|---:|---:|---|---:|
| Original order | 166,141 | 96,859 | 14 | 0.9333, 0.8807, 0.8974 | 0.8974 |
| Refit | 178,228 | 203,552 | 14 | 1.0162, 0.9473, 0.9856 | 0.9856 |
| Fixed order | 170,711 | 103,439 | 14 | 0.9421, 0.8621, 0.8876 | 0.8876 |
| Scalar | 0 | 0 | 82,368 | 9.4517, 9.5166, 9.5989 | 9.5166 |
| Batch | 0 | 0 | 82,368 | 0.6296, 0.5399, 0.5565 | 0.5565 |

The separate one-time setup took 8.720 CPU seconds. Expanding the
parents took 64.262 more. Each total above sums a repeat across all
tasks. They count actual unweighted paths. Family-level statistical
tests elsewhere reweight paths to give every task equal mass. Timings
use the process CPU clock on shared Apple silicon, Python 3.12.13,
NumPy 2.5.5, one BLAS thread. A task-dependent shuffle and a rotation
by two places between rounds change which method runs first. The
recorded wall clock includes host contention.

Exactly 5,086 prices satisfied the tolerance. Nine aperture and five
fringe proposals still required direct prices with the enlarged library.
A separate rational implementation reconstructed every proposal,
verified all five decision vectors through the recorded checks, checked
the price digest and independently counted every access, proof test
and fallback. It also checked that every individual fired inequality
gave the correct sign. Recorded times themselves are observations.

The audit's `wins` field counts cases where the original order's median
is strictly lower than a specified comparator's median. Against the
batch that is only 60 of 816. The task-specific timing order can change
when the processor, layout, implementation or batch size changes.
Computing forecasts specifically for verification would introduce
further costs. These numbers support a claim about access to a shared
store, with a concrete counterexample to inferring a runtime win from
fewer accesses.

## Reproduce

Run from the repository root with the verification dependencies installed.

```sh
sh tools/check-read-cost.sh
sh tools/check-read-cost.sh measure
```

The first command rechecks the released records. The second creates an
independent timing run, reconstructs all prices and compares outcomes
and workload counts. Clock equality is never required across runs.
