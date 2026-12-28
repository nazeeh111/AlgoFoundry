# The space cost of dyadic blocking on lower sets

[Read the 15-page paper](space.pdf) · [Typesetting archive](arxiv.zip) ·
[Offline reproduction kit](source.zip) · [Commands](checks.txt)

A staircase of 243 active cells fits in three square tiles of side
nine under a budget of 256 slots. With power-of-two sides it needs
126 entries at that budget. To get back to three entries, it must
use at least 768 slots. The ratio of three is sharp for the plane.

The paper determines the worst ratio in **every dimension** when
the tiles have one uniform shape, the grid starts at zero and the
allocated slots include padding. For dimensions one to nine the
factors are 1, 3, 6, 14, 28, 60, 124, 252 and 504. A single choice
of tile volume can allow many shapes. Redistributing powers of two
between axes beats the worst case for rounding each side up in
every dimension above two.

## Try the construction

```sh
python3 -m algofoundry.space --witness 2
python3 -m algofoundry.space --witness 6
python3 -m algofoundry.space --input '{"boxes":[[66,66,33],[66,33,66],[33,66,66]],"sides":[33,33,33],"budget":262144}'
```

The [constructor](../../algofoundry/space.py) works on a union of
boxes anchored at the origin. Each extent is the first excluded
coordinate on that axis. Boxes may overlap. The third example starts
with seven occupied tiles. Simple rounding needs seven times the cap.
Trading two doublings for a division by four needs five times the cap
and keeps five entries. The algorithm guarantees the dimension bound.
It does not attempt to minimize the bill for every individual input.

For the sharp examples, the implementation constructs the balanced top
layer by coordinate swaps. Explicit examples have an exponential number
of points even before inflation. The default output limit is 4,096.
Use `from algofoundry.space import constants` and `constants(60)` for
the partition product, budget multiplier and factor without expanding
a witness. In dimensions one and two the multiplier is a special case.

## Reproduce or challenge the result

- The [main checker](../../verification/space_arithmetic.py) uses exact
  coefficients and rational enclosures. A [second implementation](../../verification/space_second.py)
  uses a sliding Pascal window, a different expansion and arithmetic on
  packed integers. Both cover 29,996 dimensions. Section 5 of the paper
  proves the remaining infinite range using an explicit logarithmic bound.
- The [physical checks](../../verification/space_layouts.py) count
  actual grid origins, including 24,307 profiles through dimension eight.
  They also exercise every branch of the reshaping algorithm.
- The [fixed-capacity solver](../../docs/integer-tiles.md) minimizes
  entries. The [reverse solver](../../docs/slot-frontier.md) minimizes
  slots. Cross-checking thresholds on 512 exposed layouts finds only
  one case above twice the original budget. These tasks are much less
  extreme than the worst possible examples.
- The [review record](../../reviews/space.md) describes the independent
  mathematical check, a wording correction and a tie found in testing.

The problem arose while analyzing a [failed transfer test](../../docs/tiles-results.md).
The trained selector did not derive the theorem. The results concern
slot counts and entries. They do not establish a speedup in a physical
array kernel. The paper is an unsubmitted manuscript.
