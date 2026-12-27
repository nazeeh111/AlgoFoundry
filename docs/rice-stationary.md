# One bit buys position-free merging

For every announced block length $n\ge2$ and unsigned symbol width
$b\ge1$, there is a deterministic summary for exact optimal Rice
parameter selection with all of these properties.

* A zero input is the identity. No position or fragment size is stored
  or used in an update.
* Combining disjoint fragments is commutative and associative on valid
  inputs, down to the **same integer ID**. Even a complete block fits.
* It uses at most **one extra retained bit** over the best one-pass
  selector allowed to know the position and emit directly on the last
  sample. This holds separately for the parameter and for the parameter
  together with the exact payload cost.

The caller knows when the block is complete. The operation is promised
a total length at most $n$. There is no requirement to identify overflow
or count the samples from the ID.

The bit cannot in general be saved. For three two-bit symbols, the
parameter requires four position-aware states but skipping zeros
already requires five. For six three-bit symbols the corresponding
joint counts are 59 and 74. See the [zero-extension theorem](rice-refresh.md)
and the [independent counts](../results/rice/unclocked-check.json).
The result for 64 unsigned 16-bit symbols is below.

| Output | Position-aware optimum | Position-free construction | Bits |
|---|---:|---:|---:|
| Parameter | 3,660,362 | 3,980,441 | 22 to 22 |
| Parameter and cost | 3,988,872 | 4,340,110 | 22 to 23 |

These are counts of labels, with tables and arithmetic scratch space
separate. The right column of counts is an upper bound on the best
position-free implementation. The exact 4,320,575-label optimum for
the joint output with zero skipping need only support streaming.

[Codec](../algofoundry/rice_stationary.py) ·
[Independent count](../verification/rice_stationary.py) ·
[Identity checks](../tests/test_stationary.py) ·
[Layer widths and notation](rice-space.md)

## A stationary representation

Write $Q_j=\sum_x\lfloor x/2^j\rfloor$, $R_j=Q_j-Q_{j+1}$ and
$c_j=Q_j-2Q_{j+1}$. Thus $c_j$ counts ones in column $j$. The
first $l$ with $R_l\le n$ is the least optimal shift on padding
the fragment by zeros. Once $R_j>n$, adding more letters cannot
reverse that inequality.

In joint mode keep $l$ and **all** digits from $c_l$ through $c_{b-1}$.
Align two fragments at the larger bottom, add corresponding digits,
then discard low columns while the bottom comparison exceeds $n$.
This is exactly the state computed on the union. Read the final price
as $n(1+l)+Q_l$. The ID does not distinguish the number of zeros.

Put $w_0=1$ and $w_i=2^{i-1}$ for $i>0$. For $m\ge1$ write

$$
 A_m(y)=\#\{v\in\mathbb Z_{\ge0}^m:\ \sum_{i=0}^{m-1}w_i v_i\le y\}.
$$

The weighted sum is $R_l$, hence the bound for $m=b-l$ is $n$.
For $l>0$ exclude the all-zero vector. Every remaining vector occurs.
Each digit is at most $n$. Assign the bits column by column on $n$
letters. When $l>0$ set $c_{l-1}=n$ so $R_{l-1}=n+Q_l>n$.
This proves that the exact number of joint IDs for this construction is

$$
 C_b=1+\sum_{m=1}^b(A_m(n)-1).
$$

In index mode a fragment at $l=b-1$ needs only a distinguished absorbing
state. Otherwise subtract $Q_{b-1}=c_{b-1}$ from each live quotient.
It leaves all needed differences unchanged. In digit form, add
$c_{b-1}$ to each of $c_l,\ldots,c_{b-2}$ and remove the top column.
These digits add on merging, and a new bottom of $b-1$ triggers the
absorbing state. Every described vector occurs by setting $c_{b-1}=0$.
The absorbing state occurs, for example, on $n$ maximal letters.
This gives $I_b=C_{b-1}+1$ for $b\ge2$ and $I_1=1$.

For ranking, set $A_0(y)=1$ for $y\ge0$ and every negative argument
to zero. Use $A_m(y)=A_{m-1}(y)+A_m(y-w_{m-1})$. Once the next
weight exceeds $n$, every further row is identical. The state count
takes $O(n\min(b,1+\log n))$ additions and $O(n)$ counters plus a
single multiplication to extrapolate. For the codec keep each
different row. In a fixed tier with budget $y$, the number of
vectors whose last digit is strictly below $v$ is
$A_m(y)-A_m(y-w_{m-1}v)$. Subtracting those ranges by binary search
recovers the digits from an ID.

## Proof of the one-bit guarantee

Let $W^J_t(b),W^I_t(b)$ be the exact joint and index layer counts.
The aim is $C_b\le2\max_{t<n}W^J_t(b)$ and the corresponding bound
for $I_b$. All logarithms used to convert counts to bits are base two.
The case $n=1$ is excluded because the optimum can emit its answer
immediately with no retained information.

### Joint output

Write $h=\lfloor n/2\rfloor$ and choose $t=n-h$. At this layer
the full joint representation distinguishes exactly the necessary
classes. Indeed the lower clipping threshold for any nonterminal
comparison is nonpositive except possibly $B_{b-2}=1$ for odd $n$.
In that case $R_{b-2}\le1$ forces
$c_{b-2}+c_{b-1}\le1$. The known $Q_{b-2}=c_{b-2}+2c_{b-1}$
uniquely identifies the two digits. This only matters when the
bottom is at most $b-2$.

Count the surviving digit vectors with $t$ slots. For $m\ge2$ only
the two unit-weight digits can exceed $t$. The two exclusions are
disjoint and each costs $A_m(h-1)$. For $m=1$ there are $t+1$ choices.
At a positive bottom we also need $Q_l>h$ to permit $R_{l-1}>n$.
The forbidden vectors at this bottom have binary-weight sum at most
$h$. Their number is $A_{m+1}(h)-A_{m+1}(h-1)$, by fixing the
weighted sum to $h$ and using the extra unit digit as slack.
None violate the digit bound. Sum the terms and reindex to obtain

$$
 W^J_t(b)=t+1+\sum_{m=2}^b[A_m(n)-A_m(h-1)-A_m(h)].
$$

For fixed $h$, twice this count minus $C_b$ is smallest for $n=2h$,
since the other terms $A_m(n)$ enter the difference positively.
At $n=2h$ its value is $1+\sum_{m=2}^b D_m$, with

$$
 D_m=A_m(2h)-2A_m(h-1)-2A_m(h)+1.
$$

Now $A_2(x)=(x+1)(x+2)/2$ and
$A_3(x)=\sum_{j=0}^{\lfloor x/2\rfloor} A_2(x-2j)$.
Substitution gives $D_2=-h$ and
$D_3=\sum_{j=1}^h(j^2-1)\ge h-1$.
For $m>3$ fix the weighted contribution $z$ from digits after the
first three. The zero tail gives $D_3$. Every nonzero tail has
$z\ge4$ and gives a nonnegative contribution. Double a triple of
weight at most $h-z$ and independently add zero or one to its first
two digits. The four images are disjoint and fit under $2h-z$.
This proves the bound for $b\ge3$ and also for $b=1$.

For $b=2$ take $t=h+1$ if $n\ge3$. With $d=2t-n$ the two low
counts range independently from zero to $t$. A sum at most $d$
has $2d+1$ distinct prices. A sum above $n$ gives $d$ possible
upper digits. Between these ends each pair is distinct. Removing
the two end triangles and restoring the distinct classes gives

$$
 W^J_t(2)=(t+1)^2-d^2+d.
$$

Here $d$ is one or two. In either case $2W^J_t(2)\ge C_2$.
For $n=2$, $W^J_1(2)=4$ and $C_2=8$.

### Parameter alone

For $b=1$ there is one ID. For $b=2$ the clipped comparison at
$t=\lceil n/2\rceil$ has $n+1$ possible values and $I_2=n+2$.
For $b=3$ at the same $t$, let $p=c_1+c_2=R_1$. For each
$2t-n\le p\le t$ take $c_2=0$ and vary $c_0$ from 0 to $t$.
Then $R_0=p+c_0$ has $t+1$ distinct clipped values. Each
$p=t+1,\ldots,2t$ contributes at least one further class. Twice
this lower bound is at least $I_3=(n+1)(n+2)/2+n+1$.

For $b\ge4$ start at $t=h$. A joint state of width $b-1$ injects
into the index classes of width $b$ by setting $c_{b-1}=0$.
All nonterminal lower thresholds at width $b$ are nonpositive.
The differences starting at the first live shift determine every
live quotient since the top is known to be zero. At least one more
index class has $R_{b-2}=2h>h$, outside this image. This settles
even $n$ by the joint proof.

For $n=2h+1$ the floor layer has one fewer slot than the earlier
ceiling calculation. The threshold clipping still loses no joint
digits. At a positive bottom the excluded $Q_l\le h+1$ vectors
now include one that already violates the slot bound, namely
$c_l=h+1$ with zero higher digits. Thus at width $q=b-1\ge3$

$$
 W^J_h(q)=h+1+\sum_{m=2}^q[A_m(n)-A_m(h)-A_m(h+1)+1].
$$

Twice this minus $C_q$ is the sum from $m=2$ to $q$ of
$E_m=A_m(2h+1)-2A_m(h)-2A_m(h+1)+3$.
Here $E_2=-3h-2$ and $E_3(4)=16$, where 4 is the value of $h$.
The two elementary sums for $A_2,A_3$ give
$E_3(h)-E_3(h-1)=h^2-3$ for $h\ge2$.
For $m>3$ the same doubling injection works since
$2(h+1-z)+2\le 2h+1-z$ whenever $z\ge4$.
Consequently $E_m\ge E_3$ for $m\ge3$ and the result follows for $h\ge4$.

The three small odd cases use the ceiling layer for the index.
The following entries are $2W^I_{\lceil n/2\rceil}(b)-I_b$
beginning at $b=4$. They use the [layer recurrence](rice-space.md)
and $A_m$ above. The last entry is one step past the guaranteed
start of the affine law $2\lfloor\log_2 n\rfloor+3$. Both counts
are affine thereafter, so their positive final increment suffices.
The [independent calculation](../verification/rice_stationary.py)
recomputes each entry.

| $n$ | Differences starting at width four |
|---:|---|
| 3 | 8, 14, 20 |
| 5 | 14, 26, 44, 62, 80 |
| 7 | 27, 47, 91, 135, 179 |

This completes the proof for all $n\ge2$.

## A uniform memory estimate

The factor of two also determines the information cost up to one
bit from the elementary sum $C_b$ or $I_b$. For an explicit
growth law let $m=b$ for the joint output and $m=b-1$ for the index.
When $m\ge1$, put $d=\min(m,\lfloor\log_2 n\rfloor)$. The optimal
peak bit count is

$$
 \log_2(m+1)+\sum_{i=0}^{d-1}\log_2(1+n/(d2^i))+O(d).
$$

Indeed the largest tier $A_m(n)$ bounds the total by $(m+1)A_m(n)$.
At least $\max(1,m-\lfloor\log_2 n\rfloor-1)$ tiers have that size
before excluding their zero vector. Hence the log cost of using the
full prefactor in the lower estimate is $O(\log(d+1))$. For a lower
bound on the largest tier vary the first $d$ digits independently
from zero through $\lfloor n/(d2^i)\rfloor$. For an upper bound use
$\mathbf1_{\sum w_i v_i\le n}\le\exp(d-d\sum w_i v_i/n)$ on the
digits with $w_i\le n$. Summing geometric series gives the bound
$e^d\prod_i(1+n/(d w_i))$ by $e^x\ge1+x$.
There are at most two extra factors of bounded size. Replacing
$w_i$ by $2^i$ costs at most one bit per term. This proves the formula.

For $m\ge\lfloor\log_2 n\rfloor$ write $L=\log_2 n$.
The sum equals $L^2/2-L\log_2 L+O(L)$ by summing the positive
parts of $L-\log_2 d-i$ with a bounded error per term. The
partition connection is related to
[de Bruijn's study of Mahler's partition problem](https://pure.tue.nl/ws/files/4342300/597482.pdf).
The finite one-bit guarantee and the exact price of zero skipping
concern this specific coding decision. No claim about general-purpose
streaming or improved code rate follows.

## Reproduction

`python3 -m algofoundry.rice_stationary 64 16` prints both counts.
Append 64 decimal symbols to see their IDs and outputs.
`sh tools/check-rice-sparse.sh` exercises arbitrary merge trees,
zero identities and all small classes, including the finite base cases.
