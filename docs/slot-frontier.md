# How many slots buy the same directory?

The following program minimizes padded array slots given a limit on the
number of occupied tiles. Every side is a power of two. At the least
slot bill it prefers fewer entries, then the lexicographically first
shape in input order. This is the reverse of the [earlier search](integer-tiles.md)
that minimized entries at fixed capacity.

[Standalone C++17](../bench/slot_frontier.cpp) ·
[512 exact thresholds](../results/tiles/slot-frontier.csv) ·
[Verifier](../verification/slot_frontier.py)

## Run two examples

```sh
mkdir -p build
c++ -O3 -std=c++17 bench/slot_frontier.cpp -o build/frontier
printf 'rotor 64 1 4 1 5 6 14\nline 4 2 1 1\n' | build/frontier
```

Each line gives the region, radius, **maximum entries**, dimension and
one weight per axis. Region definitions and supported dimensions match
the [integer solver](integer-tiles.md). The entry cap can be any positive
signed 64-bit integer. The first line starts with `274 12 1 16 8 8 4`.
There are 274 active cells. The tile volume is $2^{12}=4096$ and one
tile with sides $(16,8,8,4)$ fits the set. Multiply the third field by
two to the power of the second to recover the total allocated slots.

The second input has five cells in a row. Two tiles of width four and
one tile of width eight cost the same. The answer starts with `5 3 1 8`.
An initial version stopped at the smaller volume. Literal enumeration
caught the tie. The solver now follows equal costs to the fewest entries.

The last five fields are the first volume exponent tried, the first
feasible exponent, prefixes visited, prefixes cut by the count bound and
leaves evaluated. The chosen exponent can exceed the first feasible one
when there is a tie.

## Why a single boundary suffices

Write $H_b$ for the smallest entry count with tile volume exactly $2^b$.
Doubling any side of a minimizer cannot add entries. Conversely a
minimizer at the larger volume has a non-unit side we can halve. Each
occupied block splits into at most two. Therefore

$$
H_b \ge H_{b+1},\qquad 2^b H_b \le 2^{b+1}H_{b+1}.
$$

For target $h$, start at the smallest $b$ such that $h2^b\ge|S|$.
Test increasing $b$ until $H_b\le h$. This first success minimizes
allocated slots. To tie it one step later requires exactly half as
many entries. Test that smaller cap while the current count is even.
If a cost increases, it cannot fall again. Sides larger than the
first dyadic cover of their axis cannot minimize slots, since halving
such a side preserves the occupied count.

At fixed volume, condition on a prefix of chosen sides. If $t$ bits of
tile volume remain to be distributed, every distinct prefix index must
store its own suffix points in blocks of at most $2^t$ slots. Let $P(v)$
count prefix indices leaving allowance $v$ and $N(v)$ count the possible
suffix points at unit spacing. The prefix requires at least

$$
\sum_v P(v)\left\lceil N(v)/2^t\right\rceil
$$

entries. This is exact with no bits left or just one remaining axis,
where the suffix is an interval. Rejecting a prefix only when the
bound exceeds the best count preserves all ties. For $p$ visited nodes,
$d$ axes and radius $n$, the implementation takes $O((p+d)n^2)$
arithmetic operations and $O(dn)$ auxiliary words. The number of nodes
can grow exponentially. Even the largest supported full grid count
fits in 64 bits by the [simplex bound](integer-tiles.md). The program
reports a volume exponent to avoid multiplying a large slot bill.

## Recheck the measurements

```sh
c++ -O3 -std=c++17 bench/mixed_tiles.cpp -o build/budget
python3 -IB verification/slot_frontier.py --front build/frontier --budget build/budget
```

For each of the [512 previously exposed cases](../results/tiles/integer.csv)
we asked for the [integer optimum](integer-tiles.md) as the entry cap.
A separate fixed-budget search at the returned bill produced the same
shape on every input. One fewer slot failed on 465. For the other 47,
one fewer slot cannot even hold the active cells. A second check
enumerates literal cells and side lengths on 687 small queries.

| Required slots relative to the original cap | Tasks strictly above |
|---|---:|
| 1 | 301 |
| 1.25 | 49 |
| 1.5 | 9 |
| 2 | 1 |

Among the 301 increases the median ratio was $1147/1024$. The maximum
was four. The first example above occupies a single $11\times5\times5\times3$
integer tile in 825 slots under a cap of 1,024. Rounding that box to
powers of two while retaining one entry requires 4,096 slots.

These are exact decisions on a synthetic population used in an earlier
study. They measure the price of restricting the width alphabet. They
do not test a new learned policy or establish a kernel speedup.
