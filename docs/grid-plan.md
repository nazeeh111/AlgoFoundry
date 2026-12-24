# Comparison of static indexes

This plan fixes the performance study before the measured run. There
have been Python and native correctness tests, review and operation
counts. The proof and first implementation are public at
[0b3ede5](https://github.com/nazeeh111/AlgoFoundry/commit/0b3ede5e74d05115c06e3eb37a9bdc0cd19c2b01).
No measurements below concern interleaving updates and queries.

Use the first 12 hexadecimal digits of the Git commit publishing this
plan and [driver](../bench/grid_time.py) as an unsigned integer seed.
A small implementation check with 17 updates uses seed one. The main
comparison has 128, 512, 2,048 or 8,192 signed rectangle additions,
followed by 16 queries per addition. Inputs have three geometries.
One uses two independent random endpoints per axis. Another uses
nested rectangles. The last alternates horizontal and vertical strips.
One eighth of queries reuse update boundaries, one eighth are points,
and the remainder choose endpoints anew. All computations use integer
coordinates, weights and counts.

[Blocked and binary indexes](../kernels/grid_min.hpp) share the nested
cuts and ancestor reduction. The binary control replaces the two
constant-time tables with ordinary iterative range trees. It uses
linear work per slab to build, then up to a logarithmic factor more
query work. The [history control](../bench/grid_history.hpp) uses a
tree over successive columns and a versioned range-add tree on rows.
It computes minimum prefixes of column changes within each span,
including multiplicities and earliest witnesses. Each piece queries
the starting column. This implements the historical minimum idea
from Lau and Ritossa with different machinery. It shares the answer
type, validation, arithmetic and binary interval summaries. It has
$O(m\log^2(m+2))$ construction time, $O(m\log(m+2))$ storage and
$O(\log^2(m+2))$ query time. No claim of timing their implementation
is intended.

Build the [comparison executable](../bench/grid_time.cpp) at C++20,
-O3 and -DNDEBUG. Use one thread and a fresh process per method, size
and trial. Cycle the order over three trials. Compute all queries,
retain and compare every byte of the answers outside the timed
intervals. A disagreement blocks comparison until resolved. Record
CPU and elapsed construction times, times to complete the first m and
all 16m queries, peak process resident memory and final index storage.
The latter counts object and vector capacity bytes, excluding allocator
overhead and caller-owned buffers. Report medians including end-to-end
construction plus query CPU. Source generation, parsing, output and
destruction are separate. Treat wall times on a shared machine as
diagnostic. Report losses as well as wins. The mathematical bounds
do not predict the best implementation at these sizes.
