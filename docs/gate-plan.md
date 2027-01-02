# Can a learned program library change the best exact code?

## Plan before the six full tests

The [earlier signal experiment](field-evidence.md) failed its registered
prediction. A subsequent [proof](priority.md) showed that changing
the order of failure messages could not rescue it. That learner
prioritized existing programs. We now let it *change the programs
available to the next search*.

A compact integer decoder must reproduce an entire table of neural
activation values without computing the transcendental function at
runtime. We will ask whether the library learned on other numerical
functions improves what a search can achieve on a small budget and
whether the improvement remains after both solvers finish. See the
[research context](gate-research.md), [training code](../bench/gate_fit.py)
and [weights](../model/gates.md).

This is a deterministic test on six complete finite domains. The
functions are known. The full target tables, test scores, timing
results and compiled target programs have yet to be computed when
this protocol is committed. The target formulas influenced the
design, notably our treatment of small numbers and repeated blocks.
The authors know the mathematical properties of these gates.
This test measures transfer between numerical functions within a
fixed representation. It cannot estimate the population of all
future functions or establish open-ended self-improvement.

## Fixed targets

For each format in order, first bfloat16 with seven stored fraction
bits and then IEEE binary16 with ten, process these exact functions.

| Name | Real function |
|---|---|
| SiLU | $x/(1+\exp(-x))$ |
| GELU | $x\Phi(x)$ with the standard normal distribution function |
| Mish | $x\tanh(\log(1+\exp(x)))$ |

Use all 65,536 input words per table. Round the exact real value once
to nearest in the input format, ties to even. Preserve the sign at
zero, including underflow. Map positive infinity to itself, negative
infinity to negative zero by the limiting value, and every NaN to the
positive quiet NaN with only the quiet fraction bit set. No status
flags, NaN payload propagation, alternative rounding modes, flush
to zero or fast approximations enter the required behavior.

The [primary calculation](../bench/bittruth.py) encloses values
using integer intervals in units of $2^{-640}$. A second
[implementation](../verification/gate_reference.py) uses a decimal
exponential, a positive normal integral series, a separate computation
of its normalization constant and an ordered grid of target words.
The endpoints must certify the same result. Inspect every word of
each compiled function. Any mismatch stops acceptance. Retain and
explain an invalidated attempt if the verifier or method must change.

## What the model can invent

A tile contains 64 consecutive output words $y_t$. For a proposed
integer correction $H$ fit the predictor
$\lfloor (A+Bt+H(t))/64\rfloor$. Store an unsigned exact residual
at every position. The slope $B$ is a signed 16-bit integer.
The intercept is represented modulo $64\cdot 65536$ and the output
addition is modulo 65,536. The fit minimizes the common residual
width before this wrapping. It uses an unwrapped integer intercept
and ordinary integer differences. No claim of optimality over all
modular encodings is intended. Cap the width at 16 by using literals.

We supply a grammar of integer quadratic, cubic and hinge terms,
the order of the input words, the tile width, the structural compressor
and the learning and verification objectives. The learner measures
979 starting expressions, selects 24 useful terms and forms 300 sums
with repetition. It then fits a 32-entry dictionary including the zero
expression. The marginal gain of a formula counts still-uncovered bit
savings across earlier tiles. After greedy selection, one-entry
exchanges run until no strict improvement is possible. All stages
refit from accumulated experience. No earlier example or fitted
target program is loaded by the deployed decoder.

The exact fit can return a certificate involving at most four tile
positions. The main search knows the nine readings at positions
0, 8, 16, 24, 32, 40, 48, 56 and 63. It first minimizes the spread
of the detrended values on this subset for each available expression.
It pays for a full fit of the expression with the smallest restricted
spread, breaking ties by dictionary position. Add the revealed
extremal positions to the shared subset, eliminate expressions whose
lower bound cannot improve the incumbent and repeat. Every method
pays for its winning full fit. Width optimality is relative to its
own dictionary. The [planner](../algofoundry/gatesearch.py) receives
a callback and the pilot readings. Initial pilots, restricted
optimizations and the generation of all reference values have costs
separate from full fits. This is a comparison of compiler search
procedures on complete truth tables.

## Course and development

The first block contains discrete companding, reciprocal and circle
tables. The second adds rounded log magnitude, hypotenuse and inverse
square root. The last adds exponential decay, a Gaussian, a sigmoid
and a hyperbolic tangent. These include ingredients of the target
functions. No multiplied activation is a source. Both encodings
of floating-point words occur in training. The distribution shift
is to new functions and their products. There is no claim of
having held out a precision format.

Each distinct tile after removing translations, integer slopes,
vertical reflection and reversal receives one vote. The three
cumulative counts are 2,226, 2,892 and 3,267. The model selection
process also inspected 1,020 other development tiles. The pilot
used ordinary system math on tanh, erf, exponential, atan,
softsign, asinh, expm1, sigmoid, softplus and a Gaussian in both
formats. Approximate pilot labels are for design and exclusion
only. The archived pilot signatures bind the development
exclusions even on systems with different math libraries.

On the 1,020 additional development tiles the final library beat the
initial one after exact search. The first choice was worse. With
static nine-point ordering, sums of residual widths at one and four
full fits were 1,332 and 1,164 for the initial library and 1,374
and 1,027 for the final library. A boosted regression model changed
the final pair to 1,366 and 1,028. We chose the shared active
set method on this evidence and developed the four-fit criterion
knowing those results. Training the boosted ranker remains part
of the experiment. Development is excluded from the decision.

## Comparisons at matched access

The first four dictionaries use the same 32 slots, nine pilot
positions, candidate solver and adaptive certificate procedure.
Compare the fixed hand grid, fixed-point training, added elementary
training and complete training in that order. In the records these
are `plain`, `fixed`, `elementary` and `components`. The following
five controls also use 32 slots with the same procedure.

| Control | Question |
|---|---|
| `single` | Do the best single terms learned on all blocks suffice? |
| `recent` | Does the final block on its own suffice? |
| `separated` | How much is carried by the pairing of learned components? |
| `random` | What does a fixed untuned sample of the starting terms do? |
| `local` | Can a data-dependent analytical agent do better without learning? |

For `separated`, reverse the second operands and take the first cyclic
shift preserving 32 distinct values after subtracting affine parts.
The selected shift is 13. The local agent fits quadratic, cubic and
hinge amplitudes to the nine readings. It proposes nearby integer
variants before receiving the same adaptive feedback. Even its
per-tile parameter storage is free in the width comparison. This
is a strong control for local search. No access to a commercial
language model, proprietary search agent or remote compute is assumed.

Include an optimal line, the boosted learner, full fits in static
nine-point order without pruning, and two fixed rankings which use
earlier obstructions to skip alternatives. The complete blind run
audits every candidate of the final library. Its prefixes use the
stated budget. Its exhaustive audit cannot feed any earlier choice.

## Which tiles count

Each sign bank is partitioned independently. The common structural
pass recognizes exact rational ramps and translated repetitions,
and uses literal spans of tiles elsewhere. A segment costs four
units plus one per represented tile, regardless of its later width.
The extra three units beyond the descriptor discourage frequent
dispatch. It sees the truth table but no learner, candidate labels
or fitted widths. Every controller receives the same remaining tiles.

Report all represented tiles, including duplicates. For the primary
comparison exclude exact ramps with denominator at most 16, and
exclude every prior signature and every already counted signature.
Use the first occurrence in the stated function and format order
then increasing input address. A signature is the lexicographically
least residual sequence after the four choices of sign and reversal,
subtracting the line through its first two values. Store the first
128 bits of its SHA-256 digest. This identifies differences consisting
only of an integral tilt or translation, even when reversed. The
prior list contains all 4,287 development signatures plus the sharp
obstruction, the adversarial pulse family and auxiliary integer
fixtures used during development. The supplementary
comparison also requires a previously unseen set of optimal entries
in the final library, retaining only the first such set. That
additional exclusion is relative to training and the test stream.
It is conditional on the selected library.

## Decision before testing

A loss is the least residual width achieved so far. Lower is better.
At a budget above termination keep the proven minimum. Sum over the
primary tiles. Each unit corresponds to eight physical payload bytes
on a 64-word tile. Report losses after 1, 2, 3, 4 and all full fits.
Also count the terms in the restricted and full fitting problems.
Charge a restricted problem on $r$ positions for $r$ units per
candidate and each full fit for 64. Count all such work through
each submitted proposal, with separate process timing. These
units are a measure of work for the common optimizer. They omit
ranking and setup costs. No speed conclusion follows from them.

The registered claim requires **every** condition.

1. All six tables contribute primary tiles.
2. Loss falls strictly at every checkpoint at four full fits.
3. Loss also falls strictly at every checkpoint at certified completion.
4. At 1,024 units the final model beats all three earlier checkpoints.
5. At four fits it strictly beats each of the five controls.
6. At four fits no individual table has higher primary loss than
   with the fixed hand grid at four fits.
7. At four fits it beats the hand grid even after the hand grid
   completes its search.

The strict test cannot be rescued by averaging in familiar cases,
reordering sources after the fact, changing the pilot, ignoring
a failed control, or giving a model a larger library. The tables
are related and tiles are dependent. These are census comparisons
on a finite design. No tests of statistical significance are planned.

## Separate mathematics and engineering questions

We conjecture that an ideally rounded, unbounded-exponent binary
intermediate with a strictly wider significand needs at least 135
bits for bfloat16 SiLU and 134 for bfloat16 GELU to avoid all
second-rounding errors under nearest-even. The obstruction is
the first positive input. With the same minimum normal exponent
the conjectured values are 143 and 142. We will check both
formats, all three gates and the domain after a small integer
repair. This is a human mathematical conjecture. The learned
dictionary has no role in the rounding proof.

For each compiled table count all segment descriptors, tile
descriptors, residuals and three padding bytes. Count the 128-byte
shared dictionary separately. Report the 128 KiB direct table,
the shared structural pass with optimal affine fitting and the
trained implementation. Report actual native speed and generated
code separately. Ordinary transcendental kernels may also have
numerical errors. No speed threshold enters the transfer decision.

## Reproduction and integrity

The input manifest binds source, weights, evidence and exclusions.
One commit publishes the plan and the next adds the first observations.
The complete truth tables require no random seed. The immutable
Git chain establishes publication order. It cannot establish that
no private pilot ever existed. The first experiment may be replayed,
never silently replaced.

```sh
python3 -IBu tools/gate_lock.py --inputs
sh tools/check-gate-plan.sh
```

These commands check the plan and repeat learning using Python 3.12,
a POSIX shell and C++17. The replay does not need external training
services. The full test uses `python3 -IBu bench/gate_run.py` once
the observations exist. A complete checkout can additionally run
`python3 -IBu tools/gate_lock.py --history`.
