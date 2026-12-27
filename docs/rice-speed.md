# What the smaller Rice states cost

Our fastest implementation for answering a complete 64-sample block
was a two-pass three-candidate control. The smaller states are for
receivers that must retain or combine many independent fragments.
The resource charged changes which method wins.

| Method | State before a join | PM2.5 | Dew point | Stress |
|---|---:|---:|---:|---:|
| **Read 64 letters and answer** | | | | |
| Shift and try three parameters | — | 21.14 | 22.63 | 22.11 |
| Mean bracket and try three | — | 27.10 | 25.38 | 29.02 |
| Pack one buffered 64-letter chunk | 8 bytes | 36.78 | 37.67 | 37.00 |
| Sixteen quotient sums | 64 bytes | 52.33 | 52.36 | 51.73 |
| Four 16-letter chunks | 8 bytes | 65.12 | 66.91 | 64.68 |
| Binary search | — | 67.99 | 67.67 | 65.28 |
| Pack one letter at a time | 8 bytes | 512.94 | 510.14 | 507.03 |
| Sixteen saturated margins | 16 bytes | 974.72 | 938.20 | 974.31 |
| Paired digits | 4 bytes | 1,816.77 | 1,641.71 | 1,794.78 |
| Refresh at 36 | — | 28,947.10 | 30,560.61 | 14,020.51 |
| Ranked ID at each position | 22 bits | 96,807.74 | 97,043.29 | 75,073.24 |
| **Join two prepared 32-letter summaries and answer** | | | | |
| Packed marginal sums | 8 bytes | 4.91 | 5.19 | 4.87 |
| Sixteen quotient sums | 64 bytes | 11.94 | 12.75 | 11.61 |
| Paired digits | 4 bytes | 19.32 | 18.30 | 20.62 |
| Sixteen saturated margins | 16 bytes | 20.07 | 19.85 | 24.27 |
| Ranked ID | 22 bits | 938.42 | 970.70 | 605.98 |

Times are median process CPU **nanoseconds per block** from the
[third run](../results/rice/phase.json). The first column of sizes
gives the logical state accepted by a merge. The two 22-bit designs
both use a 32-bit carrier. The refresh design is for sequential
ingestion, with a 22-bit ID across samples. The staged table never
merges two equal-length halves in this benchmark. The first two
[timing](../results/rice/timing.json) [runs](../results/rice/chunks.json)
predate some implementations and remain available. No minimum across
runs was selected.

## A word of exact marginal sums

Use the notation of the [one-pass result](rice-space.md). For any
fragment let $l$ be the first shift with $R_l\le n$. Since
$Q_l\le2R_l\le128$ for $n\le64$, only $R_l,\ldots,R_{l+7}$ can be
nonzero above this point and the last one is at most one. Pack them
in 57 bits, in low-to-high byte order, and put $l$ in the remaining
bits. [Word](../src/rice.hpp) supports unsigned input widths through
64. A 129-entry table of 1,032 bytes makes a singleton state after
shifting its input down until at most $2n$ remains.

To merge, align both words at the larger starting shift and add.
Each marginal sum is at most $2n$, so ordinary integer addition
cannot carry into the next byte. At the aligned shift the combined
quotient is at most $4n$. Two shifts later it is at most $n$.
Thus test the first two lanes against $n$ and slide by the number
of tests that exceed $n$. The surviving prefix now represents
exactly the state on the union. The lane sum telescopes to $Q_l$
and fits in one byte. Multiplication by a word of repeated byte
ones places that sum in its highest byte.

For 16-bit symbols [Half](../src/rice.hpp) instead pairs the live bit
counts at relative shifts $(0,6),(1,7),(2,5),(3,4)$. The pairs
$(p,q)$ obey $p+vq\le M$ for $(M,v)=(64,32),(64,64),(32,8),(16,2)$
respectively. This follows by retaining just those terms of $R_l$.
Each pair has at most 128 assignments. Its rank is
$p+q(M+1)-vq(q-1)/2$. Four seven-bit fields and the four-bit
shift fit in 32 bits. Decoding needs 662 shared bytes.

## Buffered fragments

[Chunk](../src/rice_chunk.hpp) constructs exactly the same packed
word when a fragment can be read twice. If the sum is $S$, set
$a=\max(0,\operatorname{bitlength}(S)-8)$. For positive $a$,
$S\ge128\cdot2^a$. A comparison $R_{a-1}\le n$ would imply
$S\le n(3\cdot2^{a-1}-1)$ by bounding the quotient by $2n$ and
allowing every possible discarded bit. This is impossible for $n\le64$.
Thus the starting shift is safe. With $y_i=x_i\gg a$ we have
$\sum_i y_i\le255$. Precompute the packed eight marginal increments
for every byte. Add the corresponding table words in the second
pass. No carry occurs because all increments in a lane sum to at
most 255. Discard leading lanes exceeding $n$. At $n=64$ only
the first two can exceed it, since $255/4<64$.

For an answer alone the same shift bounds the optimum in
$[a,a+2]$ at $n=64$. The direct three-price control therefore
avoids the 2,048-byte chunk table. The second three-price control
starts from the least $j$ with $S\le n(3\cdot 2^j-1)$, a version
of the familiar mean bracket. See
[Kiely (2004)](https://tda.jpl.nasa.gov/progress_report/42-159/159E.pdf).
In particular narrowing the candidate list to three is prior art.

## Measurement and checks

[The harness](../bench/rice_speed.cpp) interleaves nine independently
shuffled repetitions per suite using a fixed random seed. Each measured
loop takes at least 12.5 ms of process CPU time, cycling through an
entire suite on each pass. The input is already in memory. Each
method returns summed shift and cost receipts. Setup also checks
every individual answer and both join orders. Table construction
and the producer cost for the prepared-half experiment are excluded.
Packing an ID into a bitstream, emitting residuals, buffering,
allocations outside the measured batch, wire traffic, and energy are
outside the experiment. Data-dependent tables or cache effects may
behave very differently on another processor.

The machine was a busy shared arm64 host running Darwin with Apple
Clang 21.0.0 and `-std=c++17 -O3 -DNDEBUG`. The third run's measured
loops accumulated 8.006 CPU seconds and 377.923 wall seconds. The
ranked table took 0.469 ms of process CPU time to initialize. Treat
these numbers as local observations. The 19 methods and tasks were
not sampled from a population, and repetitions are not independent
machines.

The [input builder](../bench/rice_speed.py) uses only the exposed
six-month [air pilot](../data/air/README.md). Remove missing samples,
use the previous valid value for prediction after three initial
observations and fold residuals to unsigned integers. Keep complete
blocks within each series. This gives 775 PM2.5 and 462 dew point
blocks. A further 1,024 blocks mix extreme values, random symbols and
power-of-two boundaries. [A separate reader](../verification/rice_speed.py)
reconstructs every block, price and expected receipt from the raw
extract. It verifies the 324, 486 and 513 timing rows in the three
runs without assuming which method should win. [Separate native
tests](../verification/rice_chunks.cpp) cover every block length up to
64, each single input letter, every possible block sum, 65,536 test
blocks and [98,302 boundary blocks](../results/rice/chunk-check.txt).

Run `sh tools/check-rice-sparse.sh timing` for remeasurement.
The project uses Python 3.12 and a C++17 compiler. The recorded table
sizes and traces refer to the tested ABI.
