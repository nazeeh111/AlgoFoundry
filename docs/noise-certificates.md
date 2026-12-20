# A decision tree of signed noise bounds

A certificate stores three objects for a grid. They are an optimal
real interpolation formula with a dual polynomial, an integer formula
at the proposed bit depth, and an infeasibility tree one bit earlier.
Use the standalone checker with Python 3.12 and the standard library.

```sh
python3 -I verification/noise.py results/short-proofs/*.json
```

For the [20 derivative grids](bit-results.md) the complete files
total 18,794 bytes. There are 80 internal and terminal proof nodes
combined. The largest lower-bit rectangle in the separate brute-force
verification contains 267,690,192 tuples. Its new certificate uses ten
nodes and occupies 1,573 bytes including the two feasible formulas.
These are proof sizes. Producing a certificate requires additional work.

[Standalone checker](../verification/noise.py) ·
[Generator](../algofoundry/noise_proof.py) ·
[Order-eight certificate](../results/short-proofs/derivative-08-15.json)

## What the checker trusts

The inputs are a derivative order or future sample offsets, a grid,
pointwise observation bounds, and a relative tolerance. Each formula
must have the correct ordinary moments through the designated degree
k. If the request is a kth derivative, the numerator convention
includes $(-1)^k$ and that sign is applied to the output. If the
request is a prediction or block sum, it evaluates the polynomial
at the specified negative indices and adds them. In either case the
objective is the weighted sum of absolute coefficients. Independent
noise signs attain this worst-case value.

The checker computes the interpolation weights by applying the moment
functional to ordinary cardinal polynomials. It checks that the dual
values g are bounded by the observation limits and have zero differences
of order k+1. Evaluating g against either a candidate or the optimal
real interpolant gives the same inner product by polynomial exactness.
Equality between the interpolant's norm and this inner product proves
real optimality. The allowed normalized cost L is obtained with the
reported tolerance. Verify the integer numerator separately at
$2^a$ including every moment and the exact weighted inequality.

## How each node rules out arbitrarily many choices

Suppose $a>0$. Write $C=2^{a-1}$. Start with the unique numerator
supported on nodes 0 through k at gain C. It has integer coefficients
for these problems. The difference of any two integer solutions is
divisible by $(1-z)^{k+1}$, by expanding about one. If the grid
ends at n, put $s=n-k$. Choose columns
$$
 H_j(z)=(1-z)^{k+1}(-z)^{\lfloor(s-1-j)/2\rfloor}(1+z)^j
 \quad(0\le j<s).
$$
After removing the common factor and setting $y=1+z$, the matrix in
powers of y is triangular with unit diagonal. It spans **all** integer
differences. The checker builds these columns by repeated addition
or subtraction. It never computes the training representation.

At any node the remaining possibilities have the form
$x=u+\sum_{j\in F}v_j H_j$ where u includes all earlier choices.
Select any remaining j. Supply two integer vectors q, each with a
positive integer denominator D, satisfying
$$
  |q_i|\le D w_i,\qquad
  q\cdot H_l=0\quad(l\in F\setminus\{j\}).
$$
Here $w_i$ is the noise limit. Every feasible numerator must satisfy
$$
 (q\cdot H_j)v_j \le D C L-q\cdot u.
$$
The first vector must have negative slope and the second positive
slope. Rounding the inclusive lower bound up and the inclusive upper
bound down leaves a finite interval of integers. The node stores one
child per value in increasing order and the checker recomputes the
number. An empty interval ends the proof. A nonempty interval on the
last axis is rejected as incomplete. No floating-point computation,
learned score, LP solver or claim about the accuracy of a forecast
enters this proof. Doubling a smaller-depth numerator would give a
solution at the preceding bit depth. Its impossibility proves the
minimum. At depth zero the integer witness alone suffices together
with the real comparison.

## Finding signed witnesses

The generator uses an endpoint of a projected interval produced by
[exact slicing](bit-results.md). A supporting signed sum at a boundary
signal x has known entries $q_i/D=w_i\operatorname{sign}(x_i)$ on
the nonzero coordinates. The other entries lie inside their allowed
intervals. Solve the linear equalities annihilating the other free
columns by small signed minors, trying both end signs for any surplus
variables. A candidate is useful only if the remaining slope has the
required sign. The verifier reconstructs the inequalities on the
original samples and does not rely on how they were found.

This is linear programming duality specialized to the filter. We
claim no invention of dual bounds or proof trees. Their use here
decouples the precision proof from the software that discovered it.
The [tests](../tests/test_noise.py) change a denominator, delete a
branch, alter weights, substitute a wrong axis, modify the dual,
lower the claimed precision and reverse a slope. Every corrupted
record must fail.
