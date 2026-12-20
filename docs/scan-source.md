# Five answers that all say one

The [first plan](scan-plan.md) specified 4,374 seven-weight scan programs.
The [training run](../results/scan/training.json) and
[independent census](../verification/scan.py) cover 5,467,500 predictions
on 1,250 distinct signed histograms. The set of differences realizable
with two to four boxes per side includes the 20 one-box differences,
since adding the same box to both sides cancels. For these inputs we
use the smallest representative. The common prediction table cost
2.04 CPU seconds out of 2.14 seconds for the training run. Logical votes
below count the candidates seen by each acquisition strategy on that
table. They are not independent elapsed time measurements.

| Acquisition | Box pairs asked | Subset sizes checked | Logical votes |
|---|---:|---:|---:|
| Maximum disagreement | 5 | 10 | 114,660 |
| Lexicographic | 7 | 14 | 11,320 |
| Largest weighted support first | 4 | 8 | 10,816 |
| Start with the larger pool | 6 | 14 | 6,811,250 |
| Repeat the first pool | 5 | 10 | 109,740 |

All five strategies identify the same four implementations. For the
first strategy the successive posterior counts are 4,374, 704, 300, 87,
14, 4. The decoded transition reaches its final form on the fourth
observation. Every selected first-phase example has equal box counts
and different single-box occupancies. All five first differences are
therefore one. Permuting the labels changes nothing. There is no
evidence that the second phase adds information in this language.
The larger pool reached the same answer without the first phase and
asking about the largest examples first used fewer measurements.

## What the four programs compute

Each surviving update is $h \leftarrow h \pm x$, scanning either left
or right. It emits the running state at each input site. If its terminal
value is zero, discard that terminal and scan the remaining entries
again. For array $x_0,\ldots,x_r$ put $p(z)=\sum_j x_jz^j$.
The terminal is zero exactly when $p(1)=0$. In that case the
left-to-right array of retained states is, up to a global sign,
the coefficient list of $p(z)/(1-z)$. For a reverse scan the retained
suffix sums differ only by another sign since totals vanish. Thus the
number of successful zero-terminal passes is the multiplicity of the
root at one. The all-zero polynomial has no distinguishing order.

Expanding $p(1+y)$ by counting subsets, the coefficient of $y^k$ is
$\sum_j x_j {j\choose k}$. Its first nonzero degree is exactly the
teacher's answer. This proves all four programs correct at every input
length. Each complete pass only uses additions or subtractions. No
power sums, factorials or polynomial coefficients beyond the input
are stored. The inverse interpreter solves each site's piecewise
affine equation on the integer line. In this case reversing one zero
pass multiplies the polynomial by $1-z$ up to sign.

The mathematics is classical finite differencing. The
[export](../model/scan.json) is learned in a supplied grammar.
The advance to test is whether a learned transformation can construct
examples that invalidate alternative programs, then transfer to the
graph problem. A constant-one classifier also fits every observation of
the first strategy, but is excluded by this grammar. The
[expanded control](scan-extension-plan.md) addresses that weakness
after observing it. No graph results are part of this training run.
