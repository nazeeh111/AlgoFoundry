# Exact block shapes beyond the two search paths

On a five-dimensional region containing **2,067 cells**, neither of two
mixed-radix paths improved the best dyadic layout. They needed 16
dictionary entries and exhaustive dyadic search needed 15. The global
integer choice needs only **nine**. Use sides `8 7 4 2 2`. Each occupied
tile takes 896 slots and the total is 8,064 under a cap of 8,192.

This is a post-study algorithmic result. The new solver was developed
after inspecting the [failed experiment](tiles-results.md). Its search
and proof are separate from the trained selector. Its input has only
the family, radius, budget, dimension and axis weights. It gets no list
of candidate shapes, training records, prior prices or known optimum.

[Header](../src/mixed_tiles.hpp) · [Command line](../bench/mixed_tiles.cpp) ·
[All 512 solutions](../results/tiles/integer.csv) ·
[Independent enumeration](../verification/mixed_enum.cpp)

## Run the example

```sh
mkdir -p build
c++ -O3 -std=c++17 bench/mixed_tiles.cpp -o build/pack
echo 'rotor 112 8192 5 1 3 9 12 14' | build/pack
echo 'rotor 112 8192 5 1 3 9 12 14' | build/pack --dyadic
```

The output begins with active cell count, occupied tiles and allocated
slots. Next come the sides in input order. For this example the first
eight integers are `2067 9 8064 8 7 4 2 2`. The final six counters give
visited prefixes, products of prefix and suffix counts, candidate
widths, cuts by the prefix bound, dominated widths and leaves examined.

Input coordinates $x_i$ are nonnegative integers. Each line specifies
a region name, radius $n$, cap, number of axes, then positive weights.
The program supports $2\le n\le300$, one through nine axes, weights
at most $n$, and any positive signed 64-bit cap that fits the input.

| Region | Membership test |
|---|---|
| `line` | $\sum_i w_i x_i \le n$ |
| `ball` | $\sum_i w_i x_i^2 \le n$ |
| `rotor` | $\sum_i w_i x_i(x_i+1)/2 \le n$ |
| `cross` | $\prod_i (1+w_i x_i) \le n$ |

The solver chooses one rectangular tile, aligned to the origin and used
everywhere in the region. It minimizes the number of occupied tiles,
then slots, then the vector of side lengths in lexicographic order.
Change `--dyadic` to no flag to allow all positive integer side lengths.
The method does not choose different block sizes at different sites.

## Why the search is exact

Let $S$ be the set of active cells. It is closed under coordinatewise
decrease. A tile is occupied if and only if its least corner is in $S$.
With side vector $r$, the number of dictionary entries is therefore

$$H(r)=\#\{q\in\mathbb{N}_0^d:(q_1r_1,\ldots,q_dr_d)\in S\}.$$

It requires $H(r)\prod_i r_i$ slots. Larger sides cannot increase $H$.
Increasing a side from 2 to 3 on a line of length 3, however, changes
the slot bill from 4 to 3. Stopping at the first over-budget integer
width can miss a solution.

**Safe projections.** Resetting one side $s$ to 1 splits every block
into at most $s$ occupied blocks. Slots cannot increase. Thus a partial
choice of widths that is infeasible with every remaining side 1 has
no feasible completion. Only extensions of such a prefix are skipped.
When the current axis width fails the budget test, other widths on
that axis remain eligible.

**Sharing a count across siblings.** Process axes in decreasing order of
weight. At the next axis $i$, retain a table $P(v)$ counting processed
quotient prefixes with remaining allowance $v$. Let $T(u)$ be the number
of suffix points of cost at most $u$ on the still untouched axes after
$i$. It is tabulated once using unit spacing. Write $v\ominus a$ for
$v-a$ under addition and $\lfloor v/a\rfloor$ under multiplication.
Use count zero for negative additive or zero multiplicative allowance.
Write $f_i(x)$ for axis $i$'s contribution. Form

$$F(x)=\sum_v P(v)T(v\ominus f_i(x)),\qquad
H_i(s)=\sum_{j\ge0}F(js).$$

The two sums count completions by conditioning first on the processed
prefix and then on coordinate $i$. Under multiplication, successive
floored divisions equal division by the product followed by flooring.
All siblings reuse one array $F$. With current volume multiplier $M$,
discard lengths larger than $\lfloor B/(M F(0))\rfloor$. A whole axis
can fit in one interval of length one plus its largest coordinate. No
greater integer width improves entries. In the dyadic mode include the
first power of two at least this large.

**Identical coarse sets.** A larger side shrinks the *set* of quotient
vectors, by the least-corner test. If a smaller side gives the same
cardinality with unit-spaced suffix, the two sets coincide. Coarsening
any suffix coordinates applies the same maps to these identical sets.
The larger side can never win the slot tie. The implementation compares
adjacent choices in the relevant alphabet. Equal-weight axes may be
sorted by side length in their original order because swapping them
preserves both costs. Every feasible prefix also contributes at least
one tile per occupied prefix vector, using suffix zero. This gives a
further lower bound against an incumbent.

**Resources.** With $p$ visited prefixes, one simple upper bound is
$O((d+p)n^2)$ arithmetic operations and $O(dn)$ auxiliary words.
Indeed, all sums over multiples for one array take $O(n\log(n+1))$
additions. Extending a surviving prefix by one width costs $O(n^2)$.
The number of prefixes can grow exponentially in dimension. All four
families lie in $\sum x_i\le n$, so every count is at most
$\binom{309}{9}=62{,}920{,}976{,}643{,}980{,}686$. Each partial count
injects into the full set by setting omitted coordinates to zero.
Capacity division precedes multiplication by a proposed width.

## Validation on all exposed tasks

| Family | Tasks | Beats best dyadic | Beats both complete paths | Beats the better reference |
|---|---:|---:|---:|---:|
| Rotor | 256 | 175 | 101 | 87 |
| Cross | 256 | 126 | 8 | 8 |
| Both | 512 | 301 | 109 | 95 |

Counts are strict decreases in the number of entries at fixed cap.
The references are the best layouts in each class, including both
complete paths before any projection to learned offers. On **417 of
512** cases the better reference already attained the integer minimum.
In particular there is little room left on crosses. The sole source
of these cases is the registered [archive](../results/tiles/study.zip).

A separate implementation convolves exact shell counts from scratch,
screens every axis length individually and then enumerates feasible
non-unit supports in order of the number of surviving single-axis
lengths. It uses no shared prefix table, plateau skip, symmetry reduction
or incumbent cut. Across 11,146,403 standalone counts it found
2,137,073 feasible labelled shapes within the useful extent limits,
including ties. The two implementations agree on every optimum, slot
bill and vector of sides. A further 386 small or boundary cases use
literal coordinate sets and a separate calculation on a 301-cell line.
The latter caught a dyadic extent bug in development. Rounding the extent
up to the next power of two fixed it without changing any of the 512
results. The earlier experiment used the correct dyadic endpoint.

## Timing and controls

Median process CPU seconds across five rotated runs of all 512 inputs
on arm64, Apple Clang 21 with `-O3 -DNDEBUG`. Each run checks the full
answer, including tie order for the integer variants. The first column
counts search prefixes, the second counts tested side lengths. The
timed interval covers construction and search inside the executable.

| Mode | Prefixes | Lengths | CPU seconds |
|---|---:|---:|---:|
| Shared counts | 337,536 | 1,304,956 | 0.768 |
| Reprice each positive section separately | 337,536 | 1,304,956 | 1.117 |
| Increasing weight order | 673,070 | 1,270,263 | 0.944 |
| Disable plateau and incumbent cuts | 363,361 | 2,110,586 | 1.038 |
| Restrict widths to powers of two | 58,830 | 124,843 | 0.173 |

Computing shared counts used about 31% less CPU than repricing the same
siblings. The smaller dyadic search was faster still. The counts refer
to constructing a layout. No timing here measures tensor contraction or
claims a memory-bandwidth speedup. CPU times are local observations.
On a busy host, median elapsed time for the default run was 27.46 seconds.

[Measurements](../results/tiles/integer-clock.json) ·
[Exact totals](../results/tiles/integer-check.json)

```sh
sh tools/check-mixed.sh --small-only
sh tools/check-mixed.sh
python3 -IB bench/mixed_timing.py --driver build/pack --out build/new-clocks.json
```

The full check uses a separate enumeration and may be much slower than
the layout tool. It reads the compressed inputs in place. Both programs
can also run on ordinary specifications without any experiment files.
