# When can a zero sample be skipped?

A frequent zero in a sensor residual stream contributes nothing to any
Rice quotient sum. It is reasonable to expect to leave the state alone
when it arrives. That choice can change the **minimum number of bits**.

For 64 unsigned 16-bit samples, return the least minimizing parameter
and its exact payload length. Position signals are public. Emit on the
last sample. Retain only one integer between samples.

| Update rule | Minimum IDs | Bits |
|---|---:|---:|
| Every position may change the ID | 3,988,872 | 22 |
| Zero must always leave the ID unchanged | 4,320,575 | 23 |
| Permit a zero update at sample 36 only | 4,102,431 | 22 |

One refresh is sufficient exactly at samples **34 through 39**.
A refresh means that on that transition the program can rewrite the
state even if the new input is zero. All rows include the cost of
the entire input-dependent state. These are worst-case bounds. The
amount of energy a device saves by skipping zeros is a separate question.

[Proof of the basic width](rice-space.md) ·
[Phase compiler](../algofoundry/rice_clock.py) ·
[Alternative derivation](../verification/rice_clock.py) ·
[Native tables](../src/rice_refresh.hpp) ·
[Width record](../results/rice/clock.json)

## An exact formula for any function of a fixed number of letters

Let $f$ have a finite alphabet with a distinguished zero. Two prefixes
at position $t$ are equivalent if $f$ agrees under every common
suffix of length $n-t$. Write $W_t$ for the number of classes. Appending
zero induces a function on classes from $t-1$ to $t$. Write $U_t$
for the size of its image. In a phase consisting of retained positions
$a,\ldots,e$, suppose zero cannot change the stored label on any
transition *within* the phase.

**Theorem 1.** The exact number of labels for this phase is

$$
 D(a,e)=W_a+\sum_{t=a+1}^e (W_t-U_t).
$$

Necessity holds even with position-dependent nonzero transitions.
Sufficiency holds with such transitions for every $f$. For a symmetric
$f$ the nonzero transition can be identical throughout the phase.

**Proof.** At $a$, prefixes from different classes must have different
labels. A class outside the zero image at $t$ requires a label unused
at *any* earlier layer in this phase. Otherwise take an earlier prefix
having that label and extend it by zeros to $t$. The label persists
but the class belongs to the zero image. This contradicts distinguishability.
All new classes at the same $t$ also require different labels.

Conversely, propagate every label along zero extensions and allocate
a fresh label to each class with none. For a nonzero use the current
class and position to compute the next class, choosing any label that
represents it there. Distinct labels for the same class cause no problem.

Now suppose $f$ is symmetric. Store a representative prefix $u$ of
the layer where each label was allocated in the public transition
description. A label introduced at length $i$ represents
$u0^{t-i}$ at every later $t$ in this phase. On a nonzero $x$, take
any label representing $ux$ at length $i+1$, even if this step is
actually occurring later. Zero extension and symmetry show that its
meaning at $t+1$ is correct. At a refresh into position $s$, append
$x$ then pad to $s$ before choosing a new label. At the final input,
pad to $n$ and evaluate. Only the ID is retained. The external
interface identifies ordinary calls, a change of phase and the
last sample. This construction proves a state count without bounding
temporary computing space. $\square$

In the one-phase symmetric case this construction even allows a
receiver to combine two IDs for disjoint subblocks of total size below
$n$. Concatenate their representatives and choose a label at that
length. Padding and symmetry give the claim under every continuation.
If the receiver has the final pair it can emit directly. Different
merge trees can give different IDs with identical answers. A separate
[one-bit theorem](rice-stationary.md) gives **identical IDs**,
including for complete blocks.

With a fixed refresh schedule take the maximum of $D$ over phases,
since the public phase permits label reuse. Trimming either end of
an interval cannot increase $D$. For the left end, use
$D(a,e)-D(a+1,e)=W_a-U_{a+1}\ge0$. Thus, at a capacity limit,
greedily taking the longest feasible first phase and repeating
minimizes the number of phases. It can only shorten or eliminate
phases of another solution. At $2^{22}$ the longest first phase is
$[0,38]$. The earliest transition it cannot cover is sample 39.

## Counting new classes without tracing arrivals

Use the [path description](rice-space.md) of a joint class. A path
has live shifts $l$ through $h$ and quotient totals $Q_l,\ldots,Q_h$.
At $0<t<n$ the class is outside the zero image exactly when at least
one of the following holds.

* $l>0$ and $Q_l=n+1-t$.
* An interior bit count $Q_j-2Q_{j+1}$ equals $t$.
* The top is $h=b-1$ and $Q_h=t$.

Indeed these force $t$ nonpadding slots. Otherwise the lower endpoint
and all interior digits can use $t-1$ slots. If $h<b-1$, then
$B_h=n-(n-t)2^{b-1-h}\le t-1$, so $Q_h\le2B_h$ is realizable using
$Q_h\bmod2$ letters in bit column $h$ and $\lfloor Q_h/2\rfloor$
letters in column $h+1$. These two counts fit, including when $t=1$
and $Q_h=0$. Place each column in the earliest slots. The final letter
is zero. The original position-dependent path is unchanged. In the
dynamic program count paths meeting at least one of the three tests.
The independent program instead counts clipped marginal words with
$t-1$ free letters and $n-t$ suffix slots, then subtracts this number
from $W_t$.

| Refresh at | Exact maximum | Native first | Native second |
|---:|---:|---:|---:|
| 33 | 4,254,397 | — | — |
| 34 | 4,159,058 | 4,032,434 | 4,166,478 |
| 35 | 4,103,220 | 4,071,456 | 4,107,472 |
| 36 | 4,102,431 | 4,106,368 | 4,070,742 |
| 37 | 4,131,740 | 4,137,485 | 4,047,619 |
| 38 | 4,157,649 | 4,165,122 | 4,032,048 |
| 39 | 4,180,550 | 4,189,594 | 4,020,645 |
| 40 | 4,200,773 | — | — |

The extremal feasibility claims follow from the decreasing second
cost and increasing first cost. The nearest failing positions bracket
the six admissible choices. The [complete check](../results/rice/clock-check.json)
uses a shortest path computation independent of greedy scheduling.

## Two small shared tables implement every feasible timing

The exact compiler above minimizes labels. The native implementation
uses extra IDs within the 22-bit limit to simplify transitions.
For a phase $[a,e]$ allow $e$ free letters and protect comparisons
against up to $n-a$ future letters. This is a conservative
representation count. The two extremes need never occur together.
The first phase keeps all quotient columns starting at the first live
shift $l$. The second phase may discard the last column if
$R_{14}\le 2s-64$, where $s$ is the refresh position. No lower
comparison can be discarded at the top since $64-4(64-s)<0$.
When the last column is omitted, fill it back with
$\lfloor Q_{14}/2\rfloor$. This preserves $Q_{14}$ and minimizes
$R_{14}$. This comparison will still hold after all remaining samples.
Indeed for any on-time prefix at length $t\ge s$ the original and
substituted contributions are at most $2s-64+2(t-s)=2t-64$.
Thus a previously discarded column can safely reappear in a
representative after further additions. The substitute is realizable
at the actual length because the counts fit at substitution and all
subsequent columns are added letter by letter.

For $j=0,\ldots,15$ count higher continuations given $Q_j=x$.
Let $p=e$ and $u=-1$ in the first phase or $u=2s-64$ in the second.
Begin at $l$ with $x\le128$ and $x\ge65-p$ if $l>0$. At 15 stop
exactly for $x\le p$. At 14 allow a stop if $x\le 2u$.
Otherwise, or to count longer paths, sum over

$$
 \max(0,x-64,\lceil(x-p)/2\rceil)
 \le Q_{j+1}\le \lfloor x/2\rfloor
$$

with the extra bound $Q_{15}\le x-u-1$ when leaving 14.
Sort a stop before continuation and use prefix sums to rank and
unrank. After seven ascents $x\le1$. From such a value all
further higher continuations are uniquely determined. Hence rows
0 through 7 agree. Keeping nine distinct rows per phase takes
9,512 shared bytes including metadata on the tested ABI. Each
active stream has a 22-bit logical ID held in a 32-bit variable.
The clock-aware reference ranker uses 545,220 shared bytes.
No controller state, timers or tables are private to a stream.
External framing and transient arithmetic are separate costs.

## Check the results

Run `sh tools/check-rice-sparse.sh full`. The C++ round trip covers
all [49,147,463 IDs](../results/rice/refresh.txt) in the twelve books.
It also checks 120,000 whole streams against all 16 prices. The
accounting proof and the ID check have different roles. Inverting
each ID alone cannot establish the correctness of every transition.
Small alphabets additionally receive exhaustive checks covering
every stream and refresh schedule with at most one refresh.
For the cost of doing this in software see [native timings](rice-speed.md).
