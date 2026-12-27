# Exact three-byte summaries with two lookup tables

A sequential or parallel producer of unsigned 16-bit residuals can use
a 23-bit state for **both the least Rice parameter and its price**, with
a fixed block length of 64. It can skip zeros and merge fragments without
storing the fragment sizes. This attains the [zero-skipping bit lower
bound](rice-refresh.md). The state is held in a 32-bit register. The
native implementation also provides three-byte load and store functions.

[Table generator and codec](../src/rice_tile.hpp) ·
[Layout search](../algofoundry/rice_layout.py) ·
[Search results](../results/rice/layout.json) ·
[Independent optimizer](../verification/rice_layout.cpp) ·
[Exhaustive state test](../results/rice/packed.txt)

## Split the digit counts

The [position-free representation](rice-stationary.md) gives four bits
for the bottom shift $l$ and eight nonnegative counts $v_i$ from there,
zero padded if necessary. They satisfy

$$
 \sum_{i=0}^7 w_i v_i\le64,\qquad
 w=(1,1,2,4,8,16,32,64).
$$

Split $v_i=r_i q_i+e_i$ with $0\le e_i<r_i$. For any fixed integer
radices $r_i\ge1$ the exact number of possible coarse vectors is

$$
 H(r)=\#\left\{q\ge0\text{ integral}:\ \sum_i w_i r_i q_i\le64\right\}.
$$

There are $P=\prod_i r_i$ possible remainders if we allow the entire
remainder rectangle, including unused points near the boundary. A
layout pays for $PH$ slots per shift. The fields are packed into an
integer of the form $P\cdot\mathrm{rank}(q)+\mathrm{rank}(e)$.
At shift zero all coarse vectors are attainable. At other shifts
the actual set may be smaller. Restricting the search to one book
for every shift is an explicit design choice.

Split the eight dimensions into two groups. Assign an address to each
side by mixed-radix indexing with bases $1+\lfloor64/(w_i r_i)\rfloor$.
Sort the valid left addresses by cost, then by numeric address. One
table gives each left entry's position in that ordering. For each
valid right address the set of compatible left entries is an initial
segment. Store the total size of all preceding segments at the right
address. **Adding two table entries now ranks a feasible coarse vector.**
A single inverse table maps the sum back to its eight coarse counts
multiplied by their radices. Add the unpacked remainders to recover
all counts. Production calls only accept IDs issued by the same book.

## Optimal power-of-two radices

For any positive weights, target and fixed total number of remainder
bits, the following rule minimizes the number of coarse points. Begin
with all radices one. Double any radix minimizing $w_i r_i$, and
repeat until the remainder bits are used.

To prove it, consider a step where the rule doubles a weight $u$,
but a competing completion leaves $u$ unchanged and doubles another
weight, possibly several times. Move the last doubling of that other
weight to $u$. The pair changes from $(u,2v)$ to $(2u,v)$ with
$v\ge u$. Every feasible pair $(x,y)$ of the latter maps injectively
to $(2x+(y\bmod 2),\lfloor y/2\rfloor)$ of the former at no greater
weight. Hence the number of coarse points cannot increase. Induct on
the agreed steps. The proof works for a common integer factor in
place of two by replacing the parity bit with a residue in that base.

Doubling a radix cannot decrease $PH$. The old tile is contained in
the enlarged tile anchored on the coarser grid. Equivalently the new
tile cover is a union of sets of old tiles, including every previously
used tile. Thus stop at the last affordable doubling. This gives
the smallest dictionary achievable by any dyadic choice at that
budget. The rule minimizes the inverse table, with no guarantee about
the sum of the two forward table sizes.

## Allow arbitrary integer radices

Use $r_i=1,\ldots,1+\lfloor64/w_i\rfloor$. Larger radices can always
be reduced to the final choice without changing the coarse alphabet
or its counts. At a partial assignment set the other radices to one.
The resulting $PH$ is a lower bound on the slots of every extension
because each new radix is a multiple of one. Thus we can prune the
whole subtree if that cost already exceeds the budget. Never prune
all larger sibling radices on this basis. In general sibling tiles
need not nest. Even in one dimension at budgeted weight 5, radix
4 covers eight slots and radix 6 covers six.

| State bits | Searched family | Chosen first four radices | Entries | Slots per shift | Table object |
|---:|---|---|---:|---:|---:|
| 23 | Powers of two | 2, 4, 2, 1 | 29,367 | 469,872 | 262,288 B |
| 23 | Any integer | 5, 5, 2, 1 | 10,393 | 519,650 | 98,200 B |
| 24 | Powers of two | 8, 8, 4, 2 | 2,047 | 1,048,064 | 22,248 B |
| 24 | Any integer | 8, 9, 5, 3 | 964 | 1,041,120 | 11,856 B |

The remaining radices are one. There were 201 feasible normalized
assignments at 23 bits and 14,618 at 24 bits. At 23 bits the
entry minimum is unique and at 24 bits exactly eight assignments
attain it. All the mixed-radix entries minimizing the inverse table
also minimize the declared table score in this instance. The score is
$8H$ plus the sum of the two dense table lengths times two bytes
when $H\le65536$, four bytes otherwise. Exclude singleton tables,
padding, code size and construction scratch space. This gives
97,678 and 11,330 bytes respectively. The **table object** instead
uses the physical size on the tested ABI, with alignment and a
129-element 32-bit singleton table. Its size is shared across streams.

The [independent search](../results/rice/layout-independent.txt)
runs in reverse column order and convolves the counts of vectors
in each half. It evaluates up to 161,382 search nodes and compares
the entire sets of optimal radices. The Python generator took
[1.71 CPU seconds](../results/rice/layout-time.json) across both
searches. These are exhaustive searches over a particular construction.
No optimality among arbitrary codecs, compression of tables or hardware
implementations is claimed.

## Accuracy and latency

A merge aligns and adds digits as in the [stationary algorithm](rice-stationary.md).
To choose the next shift, reverse the byte order so the most heavily
weighted digit is the least significant byte. Multiply by a word
with successive low-to-high bytes $1,1,2,4,8,16,32,64$.
The top two bytes give the current and next marginal sums. The
lower coefficients are suffixes with weakly reduced weights and
therefore at most 128. There is no carry between them. A first
implementation used the opposite orientation. It failed the native
test because lower coefficients could overflow. The correction also
applies to recovering the quotient with powers of two. A 64-count
low digit exercises the failure.

The [final timing run](../results/rice/mixed.json) charged every
method on the same [inputs and measurement protocol](rice-speed.md).
Here are median CPU nanoseconds per block on the exposed PM2.5
residuals.

| State | Ingest and answer | Join prepared states and answer |
|---|---:|---:|
| 23-bit powers of two | 1,359.21 | 17.38 |
| 23-bit mixed | 1,694.84 | 26.18 |
| 24-bit powers of two | 1,223.69 | 16.45 |
| 24-bit mixed | 1,957.28 | 31.19 |

The smaller tables cost additional arithmetic, especially division.
The simplest packed word joins faster on this machine. The measured
loops exclude the optional three-byte serialization. The native
[checker](../verification/rice_tile.cpp) tests all 4,340,110 reachable
vectors per book for unique encoding, inversion, byte round trips with
guard bytes, correct output and both zero joins. It tests every input
symbol plus 65,536 random and adversarial merge trees per book.
It does not exercise all pairs of states.

Run `sh tools/check-rice-sparse.sh` or append `timing` for new
measurements in a fresh directory. This is an analytic and enumerative
result. None of the learned experiment-order policies was used to
synthesize these tables.
