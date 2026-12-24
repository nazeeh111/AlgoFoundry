# Minimum depth in a query region, measured

The [static algorithm](grid-min.md) had the lowest median CPU time
for construction plus 16 queries per addition in 11 of 12 workloads.
For the largest random test it took **1.284 s**, compared with **1.422 s**
for its binary-tree variant and **3.703 s** for the historical sweep.
The new index occupied **102 MiB**, the largest of the three on this
workload. These are measurements of specific implementations.

[Plan](grid-plan.md) · [Frozen revision](https://github.com/nazeeh111/AlgoFoundry/commit/201f0962bb64309f38ad6ae2b7f281398ddd23af) · [All measurements](../results/grid-time) · [Answer checker](../verification/grid.py)

## Reproduce

From the root, use C++20 and Python 3.12. The Python checks need
only the standard library. The first command rebuilds the programs
and checks the original answers. The second also reruns the timings,
writing to a fresh directory. Use another output path for each run.

```sh
sh tools/reproduce.sh grid
sh tools/check-grid.sh build/new-grid-run
```

The proof uses arbitrary integers with stated operation costs.
The [native index](../kernels/grid_min.hpp) supports dimensions up
to $2^{32}-1$, at most $2^{29}$ updates, and total absolute weight
up to $2^{63}-1$, subject to available memory. An out-of-domain
rectangle is an error. The search object is immutable after building.
For example, compile this dependency-free program with `c++ -std=c++20`
and the repository root in the include path.

```cpp
#include "kernels/grid_min.hpp"
#include <cassert>

int main() {
    af::rect::Grid g(9,8,{{{1,3,2,7},-1},{{1,2,1,5},-1}});
    auto r = g.query({2,8,4,6});
    assert(r.value == -2 && r.count == 2 && r.x == 2 && r.y == 4);
}
```

## Costs

Each table entry is a median across three fresh processes on a shared
Apple silicon host using Apple Clang 21.0.0, `-std=c++20 -O3 -DNDEBUG`.
The order was rotated. CPU times below are milliseconds including
construction. A median of sums can differ from a sum of medians.
At m queries, the prefix through the first m of 16m queries is timed.
H is the historical sweep, B the binary variant and C the constant-time
interval variant. All three return minima, counts and first witnesses.

| Geometry | m updates | H at m | B at m | C at m | H at 16m | B at 16m | C at 16m |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random | 128 | 1.64 | 1.49 | **1.44** | 7.05 | 4.50 | **4.08** |
| Random | 512 | 10.08 | 7.79 | **7.71** | 52.74 | 32.49 | **28.01** |
| Random | 2,048 | 63.29 | 37.08 | **34.25** | 508.83 | 225.92 | **200.68** |
| Random | 8,192 | 425.49 | 192.08 | **181.25** | 3,702.95 | 1,422.29 | **1,283.66** |
| Nested | 128 | 1.53 | 1.28 | **1.22** | 6.60 | 3.95 | **3.64** |
| Nested | 512 | 7.55 | **5.28** | 6.00 | 47.81 | 25.99 | **20.93** |
| Nested | 2,048 | 47.74 | 31.20 | **29.00** | 336.00 | **176.12** | 179.18 |
| Nested | 8,192 | 261.47 | **145.55** | 152.15 | 2,126.11 | 1,163.63 | **1,074.58** |
| Strips | 128 | 0.46 | 0.37 | **0.33** | 2.48 | 1.19 | **1.05** |
| Strips | 512 | 2.25 | 1.42 | **1.24** | 16.35 | 6.26 | **5.34** |
| Strips | 2,048 | 12.79 | 6.06 | **5.26** | 106.29 | 35.38 | **32.37** |
| Strips | 8,192 | 65.55 | 30.50 | **27.71** | 624.33 | 219.30 | **207.00** |

The binary variant won on nested rectangles with 2,048 updates and
16 queries per update. It also won two nested tests at one query per
update. Our three repeats characterize one run on one machine. Small
differences can reverse. The timing files include wall times and
individual CPU observations. The measurements exclude generating,
loading and writing the workload and deallocating the index.

The next table shows the largest size. Each row reports construction
CPU and CPU for all queries, both in milliseconds. Storage is the
index's own allocated capacity. Peak resident memory also includes
the program, inputs, output buffers and temporary allocations.

| Geometry | Method | Build | Queries | Index MiB | Peak MiB |
|---|---|---:|---:|---:|---:|
| Random | history | 206.02 | 3,500.22 | 75.5 | 112.5 |
| Random | binary | 103.43 | 1,320.75 | 94.3 | 114.5 |
| Random | blocked | 104.86 | 1,178.67 | 102.0 | 120.5 |
| Nested | history | 131.99 | 1,996.23 | 76.7 | 116.6 |
| Nested | binary | 80.15 | 1,083.47 | 97.6 | 112.7 |
| Nested | blocked | 79.16 | 997.87 | 106.0 | 121.3 |
| Strips | history | 30.93 | 593.11 | 20.1 | 34.5 |
| Strips | binary | 17.14 | 201.80 | 6.8 | 16.7 |
| Strips | blocked | 15.03 | 191.97 | 7.6 | 17.5 |

### How the controls differ

The binary method replaces the two constant-time interval tables
by ordinary binary trees. It retains the clipped ancestor summaries
and linear merging during preprocessing. It uses less index memory
on every workload. The historical method has a different decomposition.
Assign a leaf to each successive column interval. When joining two
spans, track the net change and the minimum **nonempty** prefix sum
at each row. If the left span has net change $a$ and minimum $u$,
and the right has minimum $v$, the combined minimum is
$\min(u,a+v)$. Count both sets of columns in a tie. Ordered merges
give piecewise profiles with total size $O(m\log(m+2))$ because
each event contributes at most two row boundaries per level.

A persistent tree provides column values just before the span. Query
it on each profile piece, then pair that answer with the relative
minimum to construct the row index. Each of these reads costs
$O(\log(m+2))$. A new rectangle uses logarithmically many column
spans and a row query per span, including partial end pieces. The
[implementation](../bench/grid_history.hpp) thus uses the historical
extremum idea from [Lau and Ritossa](https://arxiv.org/pdf/2101.02003#page=33)
with different storage and tie accounting. It has no claim to be the
authors' implementation.

### Validation and limits

The native driver compared every answer byte across all three methods
and repeats. The replay compares 522,240 results again and recomputes
12 queries per workload with an independent Python sweep that clips
the updates to each query first. This is a sample of 144 independent
direct sweep checks. The [native tests](../tests/grid_min.cpp) also use
direct point enumeration, and an additional local run with address and
undefined-behavior sanitizers passed. The three C++ methods share
arithmetic and validation helpers. The independent sweep and
[Python tests](../tests/test_grid_min.py) do not use those helpers.
No comparison covers all geometries or machines. The grid workloads
measure data processing. Evidence for learning requires a separate
experiment.
