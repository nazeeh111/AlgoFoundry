# Read sites 18 and 20 to find a boundary signal at time 20

Imagine a line of sites. Each holds one signed integer per channel.
At each step every channel undergoes the same local update. Only one
channel has a nonzero value at the boundary at each step. That value
may be positive or negative, with magnitude one or two. Given the
initial line, which channel will be active at the boundary after
20 steps?

A trained [search policy](../model/response.md) asks for the response
coefficients at step 7. Its compiler then emits a rule that reads just
**two initial sites**. For each channel take four times the difference
between site 20 and site 18. Choose the channel whose answer lies
farthest from a multiple of 13.

```sh
python3 -B -m algofoundry.boundary_signal 20
```

The output weights are 9 and 4, since $9\equiv-4\pmod{13}$. This is
a [real synthesized program](../algofoundry/response_search.py).
The task family was exposed during development. An exhaustive search
also found the pattern, and the first fitted checkpoint suffices here.
The mathematics below extends that observation to infinitely many
orders. The larger extension was derived analytically.

## What is measured

Write $Z_i$ for the initial vector at site $i\ge0$ and $Z_i(t)$ for
its value at time $t$. The unnormalized update on the half line is

$$
\begin{aligned}
 Z_0(t+1)&=Z_0(t)+Z_1(t),\\
 Z_i(t+1)&=Z_{i-1}(t)+2Z_i(t)+Z_{i+1}(t)\quad(i>0).
\end{aligned}
$$

At every time from zero to $n$, the boundary observation $Y_t=Z_0(t)$
has exactly one nonzero integer component, of magnitude from one to
$H$. There are at least two channels, $H\ge2$ is integral and the
channel and sign may change at every time. The initial interior
values may be large. Only the index of the final active channel is
requested. One read returns all channels at one initial site.
Calibration, plan construction and bit complexity are separate costs.

**The short explanation for time 20.** The update implies the identity

$$
 Y_{20}\equiv Z_{20}-Z_{18}+3Y_7\pmod{13}.
$$

Multiply the difference by four to obtain $4Y_{20}+Y_7$ modulo 13.
The isolated final contribution has distance 4 or 5 to a multiple
of 13. The earlier signal can narrow the gap by at most 2 because
it occupies one coordinate. This is enough to determine the winner
even though the calculated vector still contains an earlier signal.

## A larger family with exactly two reads

Let $k>H$ be prime and $L_k$ the Lucas number defined by $L_0=2$,
$L_1=1$ and $L_{i+2}=L_{i+1}+L_i$. Take any prime $p>H L_k$ and set

$$
 n=(kp+1)/2.
$$

**Theorem.** The exact deterministic worst-case minimum is two reads.
Let $u$ satisfy $ku\equiv1\pmod p$. Read $Z_n$ and $Z_{n-2}$.
Return the index of the largest distance of a coordinate of
$u(Z_n-Z_{n-2})$ from a multiple of $p$.

For example, `prepare(11, 461)` in the [implementation](../algofoundry/boundary_signal.py)
returns time 2,536 and a callable that reads sites 2,536 and 2,534.
The formula for $k=3$ differs in sign from the fitted time-20
program. Taking the absolute residue makes the two decisions equal.

### Forward and inverse equations

Extend to negative sites by odd reflection $Z_{-1-i}=-Z_i$.
The full line update preserves this symmetry and has step polynomial
$x^{-1}(1+x)^2$. Pairing reflected sites in its $n$th power gives

$$
 Y_n=\sum_{i=0}^n B_{ni}Z_i,\qquad
 B_{ni}=\binom{2n}{n-i}-\binom{2n}{n-i-1},
$$

with out-of-range coefficients zero. In particular $B$ is triangular
with diagonal one, so every allowed integer trajectory comes from
one initial segment. The promise does not fix the answer in advance.

Let $A$ denote the update and $e_i$ the operation of reading site $i$.
Then $e_1=e_0(A-I)$ and $e_{i+1}=e_i(A-2I)-e_{i-1}$.
The monic polynomial that expresses $e_i$ through $e_0$ has constant
term $(-1)^i$ by induction. Thus in the inverse formula for $Z_n$
the first and last contributions are $(-1)^nY_0$ and $Y_n$.
Interchange these two distinct unit contributions, fixing every
interior term. This preserves $Z_n$ and changes the correct answer.
Sites before $n$ cannot depend on $Y_n$ and sites after $n$ can be
chosen independently. No one-read algorithm works universally.

### Where the Lucas numbers enter

For each positive odd $s\le k$ put $b_s=(sp+1)/2$ and
$W_s=Z_{b_s}-Z_{b_s-2}$. The forward coefficients come from
$(1-x)(1+x)^{2b_s}$. Reducing modulo the prime $p$ gives

$$
 (1-x)(1+x)^{sp+1}\equiv(1-x^2)(1+x^p)^s,\qquad
 Y_{b_s}\equiv\sum_{j=0}^{(s-1)/2}\binom sj W_{s-2j}\pmod p .
$$

The terms in this sum come from positions $jp$ and $jp+2$ through
degree $b_s$. The next pair is beyond that degree.

Put $Q_0(t)=2$, $Q_1(t)=t$ and $Q_{s+1}(t)=tQ_s(t)-Q_{s-1}(t)$.
These are rescaled Chebyshev polynomials. The recurrence gives
$Q_s(x+x^{-1})=x^s+x^{-s}$. On symmetric Laurent polynomials with
odd powers from $-k$ to $k$, take the linear map sending the basis
$x^s+x^{-s}$ to $W_s$ for positive odd $s$. By the last display it
sends $(x+x^{-1})^s$ to $Y_{b_s}$ modulo $p$. Write
$Q_k(t)=\sum_s d_s t^s$. Applying the map yields

$$
 Z_n-Z_{n-2}\equiv Y_n+
 \sum_{\substack{1\le s<k\\s\ {\rm odd}}}d_sY_{b_s}\pmod p .
$$

All coefficients below the leading term are divisible by $k$.
Expand $(x+x^{-1})^k$ modulo the prime $k$ and use the injectivity
of substitution, seen from the leading degree. The signs alternate
by steps of two. Indeed the polynomials
$\mathrm i^{-s}Q_s(\mathrm i t)$, with $\mathrm i^2=-1$, have initial
values 2 and $t$ and satisfy the recurrence with a plus sign. Their
values at one are $L_s$, giving $\sum_s|d_s|=L_k$.

After multiplication by $u$ the earlier contribution has an integer
representative $R=\sum_{s<k}(d_s/k)Y_{b_s}$ over the positive odd
indices. Its sum of absolute coordinates is at most $H(L_k-1)/k$.
Write $|v|_p$ for distance to a multiple of $p$. The final contribution
has $|uh|_p\ge(p-H)/k$ because multiplying a least absolute
representative by $k$ gives $h+ap$ with $a\ne0$ for $0<|h|\le H<k$.
For the true channel $c$ and any rival $r$, the score gap is at least

$$
 |uh|_p-|R_c|-|R_r|\ \ge\ (p-HL_k)/k>0.
$$

This proves the decision guarantee, including when an earlier signal
shares the final channel.

## How much can other methods save?

Compare with any number of linear summaries of the initial sites,
each reduced modulo its own integer modulus at least two. Each
summary separately must depend only on $Y_n$. The joint decoding
can be arbitrary. Count the union of indices used with nonzero
coefficients after reduction. These are **exact summaries**. A
decision rule that deliberately retains earlier signals can fall
outside this class, as ours does.

**Theorem.** At fixed $H$, for every fixed prime $k>H$ there are
infinitely many admissible $p$ where exact summaries require $k+1$
sites. Thus the ratio of costs can be arbitrarily large as $k$ varies.

As in the [difference-table result](endpoint.md), varying any earlier
amplitude from one to two forces its coefficient to vanish in each
exact summary. Weights above $n$ must vanish too. Hence the weights
modulo $m$ are $a B_{ni}$ for some $a$. The effective support is
the set of positions at which $B_{ni}$ is nonzero modulo
$m/\gcd(m,a)$. Take the least common multiple of these effective
moduli across summaries. It must exceed $H$ to distinguish every
terminal amplitude. Conversely, any modulus above $H$ works by exact
evaluation of the forward row.

Let $M=2n=kp+1$. For any prime $q$, the support of row $B_n$ modulo
$q$ is half the number of nonzero coefficients of $(1-x)(1+x)^M$.
The coefficients reverse with opposite signs and the degree is odd.
Write $M=a q+b$ with $0\le b<q$. Denote the number of nonzero terms
of $(1+x)^a$ modulo $q$ by $s_q(a)$, the product of one plus each
base-$q$ digit by [Fine's formula](https://arxiv.org/abs/1001.1783).
For $b\le q-2$, the translates in

$$
 (1-x)(1+x)^M\equiv(1-x)(1+x)^b (1+x^q)^a\pmod q
$$

are disjoint. The low factor has $b+2$ nonzero terms if $b$ is
even, $b+1$ if odd. Indeed only the midpoint can give equal
consecutive coefficients, since $b<q-1$. If $b=q-1$, the prime
is odd because $M$ is even. The $q-1$ interior coefficients of the
low block are alternating twos and cannot overlap other blocks.
The full support is therefore at least $2s_q(M)/3$ in every case.
At $q=p$ the half support is $k+1$ because $b=1$ and $a=k<p$.

For each $b\in\{0,\ldots,2k\}$ excluding $b=1$, choose a distinct prime
$r_b>2k$ and require $kp\equiv b-1\bmod r_b$. These conditions give
a single reduced progression for $p$. In $(X,2X]$ the
[prime number theorem for fixed arithmetic progressions](https://www.math.tau.ac.il/~rudnick/courses/sieves2015/fixed%20progressions.pdf)
gives order $X/\log X$ such primes with $k$ fixed.
For $q\le\sqrt{2kX+1}$, half support at most $k$ requires
$s_q(M)\le3k$. Each base therefore permits only
$O_k((1+\log X)^{\lfloor\log_2(3k)\rfloor})$ choices for $M$,
by counting the positions and values of the nonzero digits.
The total over small primes is $o_k(X/\log X)$.

For $q>\sqrt M$ and large $X$, half support at most $k$ precludes
$b=q-1$. The disjoint formula with $s_q(a)=a+1$ gives $b\le2k$ and
$1\le a<k$. If $b=1$ this forces $q=p$ and $a=k$, a contradiction.
Otherwise $r_b$ divides $a q$, forcing $q=r_b$, impossible for
large $X$. Thus infinitely many $p$ work against every prime.
The support for a composite modulus contains that for each prime
divisor, completing the proof.

## Direct checks and limits

[The independent simulator](../verification/response_wall.py) updates
every site of the shrinking interval and checks 832 boundary trajectories.
It also evaluates the inverse rows at orders up to 2,536. For
$(k,p,H)=(5,47,4),(7,179,6),(11,409,2)$ the worst realized margins
in the constructed examples were one. At $(11,397,2)$ the specific
rule admits a tie at 36. A different rule outside the sufficient
range is not ruled out.

At orders 168, 676 and 2,536 the smallest exact-summary supports
were 6, 8 and 12. The first two checks use amplitude bounds 4 and 6.
For these checks $H^2\le2n+1$. Any modulus above $H$ has a
divisor above $H$ that is either prime or at most $H^2$. Indeed,
a prime factor above $H$ suffices. Otherwise multiply factors until
first exceeding $H$. Primes above $2n+1$ divide no entry, since
for $0\le j\le n$,
$B_{n,n-j}=\binom{2n}j(2n+1-2j)/(2n+1-j)$.
This justifies stopping the finite comparisons at $2n+1$.
The general separation above
uses the progression argument instead of extrapolating these cases.

This result concerns a small number of probes into already available
initial data, under an exact promise on the boundary trajectory. It
does not reduce the cost of producing such an initial state, handling
noisy data or predicting the entire field.
