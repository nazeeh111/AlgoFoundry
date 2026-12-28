# Two reads can identify the responsive sensor

In a stored table of 636 signed measurements, the final signal can
be recovered well enough to select the correct sensor by reading just
**two vectors**. An exact weighted sum followed by a largest-magnitude
decision needs all 636. An exact binomial sum modulo the best integer
modulus needs six. The two-read calculation allows earlier signals to
survive. It arranges their values so they cannot change the decision.

[Implementation](../algofoundry/endpoint.py) ·
[Independent check](../verification/endpoint.py) ·
[Timing experiment](../bench/endpoint_cost.py) ·
[Raw observations](../results/endpoint/cost.json)

This is an analytical consequence of the integer promise in the
[signed sensor experiment](ratio-study.md). It is a new decision
procedure for this interface, proposed after seeing the experiment.
The earlier trained model learned a binomial recurrence. It did not
invent this proof or this two-read procedure.

## Try it

```sh
python3 -B -m algofoundry.endpoint 5 127
python3 -B -m algofoundry.endpoint 3 13
sh tools/check-endpoint.sh
```

The first command gives a certified plan for order $5\cdot127=635$.
The second prints two inputs with different correct answers but the
same two observed residues at order $3\cdot13=39$. The tests construct
actual difference tables. To select from an existing table, pass a
function that reads one row.

```python
from algofoundry.endpoint import Plan

select = Plan(5, 127).compile()
# A single input row can require hundreds of bits per channel.
# Only supply the two entries that the algorithm will request.
# Here the first 635 signals are (1,0) and the last is (0,1).
endpoints = {0: (1, 0), 635: (-1, 1)}
assert select(endpoints.__getitem__) == 1
```

All indices start at zero. The input promise matters. Reading only two
rows cannot validate the rest of the table. Use `plan.select(read)` to
recheck the plan and the two observed vector types on each call.
The compiled version assumes integer entries.

## The observation model

At every order $j=0,\ldots,n$, one of $r\ge2$ channels is active.
Write $y_j=h_j e_{a_j}$ for its vector. Here $e_c$ is a unit vector
in channel $c$ and $h_j$ is an integer with $1\le|h_j|\le H$, for
an integer bound $H\ge2$. Channels and signs can change at every
order. The array already holds the forward differences at zero,

$$
 z_i=\sum_{j=0}^i (-1)^{i-j}\binom ij y_j.
$$

One probe reads one entire $z_i$. The goal is the index $a_n$.
Computing the final vector itself is unnecessary. We separate probes
from arithmetic and from constructing the table. Even one entry may
take $O(n+\log H)$ bits. If the original $y_n$ is available, reading
it directly is of course sufficient.

## Why two work

**Theorem 1.** Let $k,p>H$ be distinct primes and $n=kp$. Let $u$
satisfy $ku\equiv1\pmod p$. Denote distance to a multiple of $p$
by $|v|_p=\min_{b\in\mathbb Z}|v-bp|$. Compute

$$
 L=\frac{H(2^k-2)}{k},\qquad d=\min_{1\le a\le H}|ua|_p .
$$

If $d>L$, the exact worst-case probe minimum is two. This holds in
particular for $p>H(2^k-1)$.

**Algorithm.** Read $z_0$ and $z_n$. Form $D=z_n-(-1)^nz_0$ and
return the channel with largest $|uD_c|_p$.

**Proof.** The polynomial of the signed coefficients satisfies

$$
 (x-1)^{kp}\equiv(x^p-1)^k \pmod p .
$$

Indeed the interior coefficients of a prime row are divisible by
that prime. Apply this first to $p$, then to $k$. Since $z_0=y_0$,

$$
 uD\equiv u y_n+R\pmod p,\qquad
 R=\sum_{j=1}^{k-1}(-1)^{k-j}\frac{\binom kj}{k} y_{pj}.
$$

Every coefficient of $R$ is integral. Its sum of absolute coordinates
is at most $L$ because each $y_{pj}$ has only one nonzero coordinate.
For the correct channel the score is at least $d-|R_{a_n}|$. Any
rival $c$ has score at most $|R_c|$. Their difference is at least
$d-L>0$. For the simpler sufficient range, multiplying a least
absolute representative of $ua$ by $k$ gives $a+bp$ with $b\ne0$
since $1\le a\le H<k$. Thus $d\ge(p-H)/k$.

For the lower bound, a single reading below order $n$ is independent
of the final signal. At order $n$, interchange the two distinct
unit contributions $(-1)^ny_0$ and $y_n$, leaving every interior
vector alone. The reading stays fixed and the correct answer changes.
A deterministic adaptive algorithm cannot choose its first index
using data it has yet to read. This proves the minimum.

At order 635 with $H=2$, $u=51$, $d=25$, and $L=12$. After the
subtraction and scaling the only possible earlier terms are

$$
 y_{127}-2y_{254}+2y_{381}-y_{508}.
$$

The final channel therefore wins by at least 13. A simpler two-stage
alternative requires $p>2H(2^k-1)$. In that range take the centered
residue of $D$ modulo $p$. It is exactly $y_n+kR$ because no
coordinate exceeds $H(2^k-1)$ in magnitude. Reduce this result
modulo $k$. The scaled score also works in cases where this
no-wrap argument fails, including $k=5,p=67,H=2$.

## A sharp converse for the two residues

**Theorem 2.** If $k\le8H+3$, the condition $d>L$ is necessary as
well as sufficient for any decoder given exact $z_0$ and $z_n\bmod p$.
This converse concerns the specified residues. It leaves open what
another decoder can infer from all bits of the two integers.

**Proof.** The signed weights $w_j=(-1)^{k-j}\binom kj/k$ have two
copies of each magnitude $v_j=\binom kj/k$ for $1\le j\le(k-1)/2$.
Every integer in $[-L,L]$ can be written as $\sum_j w_j b_j$ with
integral $|b_j|\le H$.

To see this, start at zero and add digits in increasing order of
magnitude. If every integer in $[-B,B]$ is attainable, introducing
a weight $v$ extends the interval to $[-B-Hv,B+Hv]$ without gaps
provided $v\le2B+1$. The first two magnitudes are one. When $v_2$
exists, $v_2=(k-1)/2\le4H+1$ and the two ones already give
$B=2H$. For each later transition, $j\ge2$ gives

$$
 \frac{v_{j+1}}{v_j}=\frac{k-j}{j+1}
 \le\frac{k-2}{3}\le\frac{8H+1}{3}\le4H.
$$

The two preceding copies give $B\ge2H v_j$, so the new magnitude
is at most $2B$. Adding the second copy can only be easier.

Now suppose $d\le L$. Take $a$ attaining $d$ and represent a least
absolute residue of $-ua$ by these digits. Use terminal signals
$a e_1$ and $a e_2$ on two inputs. At each order $pj$ with
$b_j\ne0$, use $b_j e_1$ and $b_j e_2$. At all other earlier orders
use the same legal unit vector in both inputs, including at order
zero. The scaled difference of the last readings is

$$
 \left(ua+\sum_j w_j b_j\right)(e_1-e_2)\equiv0\pmod p .
$$

The two observations agree but the labels differ. At $H=2$, $k=3$,
$p=13$ the boundary is $d=L=4$. Use terminal amplitude one and
digits $2,-2$ at orders 13 and 26. Every prime $p\ge17$ works for
$H=2,k=3$.

## What must the competing procedures read?

**Real linear score.** Compute a common real weighted sum of the
observed rows and require a unique largest absolute coordinate.
For universal correctness this takes all $n+1$ positions. To see why,
write $c_t$ for the resulting coefficient of $y_t$. A unit final
signal and earlier signals aligned on one rival force
$H\sum_{t<n}|c_t|<|c_n|$. The input weights are
$u_i=\sum_{t=i}^n\binom ti c_t$ by binomial inversion. No $u_i$
can vanish since $\binom ti\le\binom ni$.

**Exact linear residue summaries.** Permit any finite collection of
integer weighted sums, each evaluated modulo its own integer $m_b\ge2$.
Require each result separately to be independent of the earlier
signals. The joint decoder can be arbitrary. Count the union of row
indices used after reducing the coefficients modulo each modulus.
The minimum is

$$
 \min_{m>H} s_m(n),\qquad
 s_m(n)=\#\{0\le i\le n:\binom ni\not\equiv0\pmod m\}.
$$

Indeed, varying an earlier amplitude from one to two in a fixed channel
forces $c_t\equiv0\bmod m_b$ for every $t<n$. For that summary
$u_i\equiv c_n\binom ni\bmod m_b$. Its effective support is the set
of positions where $\binom ni$ is not divisible by
$d_b=m_b/\gcd(m_b,c_n)$. The union uses the same test with
$m=\operatorname{lcm}_b d_b$. If $m\le H$, an allowed final
magnitude $m$ gives zero in every summary, concealing the channel.
Conversely, exact binomial inversion modulo any $m>H$ suffices.

The two-read method uses a nonlinear decision on a contaminated
quantity. An arbitrary nonlinear decoder is outside the real-score
lower bound. The residue-summary comparison allows arbitrary decoding
but excludes contaminated summaries. These restrictions are essential.

At $H=2$ every modulus above two is divisible by four or by an odd
prime. Passing to that divisor can only decrease support. A prime
larger than $n$ needs all positions. For four, let $w$ be the number
of ones in the binary digits of $n$ and $b$ the number of adjacent
patterns `10`. Then $s_4(n)=2^{w-1}(2+b)$. By Kummer's theorem
there must be zero or one borrows in binary subtraction of the
column from $n$. Zero borrows give $2^w$ choices. A single borrow
must begin at a zero bit with a one immediately above it. The
column digits there are forced, leaving $2^{w-1}$ choices per pattern.

For a prime $q$, writing $n=\sum d_j q^j$ gives
$s_q(n)=\prod_j(1+d_j)$ by Fine's formula. Expand
$(1+x)^n\equiv\prod_j(1+x^{q^j})^{d_j}\pmod q$ and use uniqueness
of the base-$q$ digits. The
[study of prime powers by Rowland](https://arxiv.org/abs/1001.1783)
gives the earlier results and generalizations. The solver examines
small primes directly. Above $\sqrt n$ an improving prime must have
$n=a q+b$ with $(a+1)(b+1)$ below the best count. This gives a finite
search over the quotient and remainder. The independent verifier
uses factorial valuations.

## The separation is unbounded

**Theorem 3.** For every fixed prime $k>H$, infinitely many primes
$p>H(2^k-1)$ give $\min_{m>H}s_m(kp)=k+1$. Holding $H$ fixed and
then varying $k$ makes the cost ratio $(k+1)/2$ arbitrarily large.

**Proof.** We have $s_p(kp)=k+1$. It suffices to rule out
$s_q(kp)\le k$ for every prime $q$, since a modulus uses at least
the support of any prime divisor.

For each $1\le b\le k$ choose a different prime $r_b>k$ and impose
$kp\equiv b\bmod r_b$. By the Chinese remainder theorem these give
one reduced residue class for $p$ modulo a fixed product. By the
[prime number theorem for fixed progressions](https://www.math.tau.ac.il/~rudnick/courses/sieves2015/fixed%20progressions.pdf),
there are order $X/\log X$ qualifying primes in $(X,2X]$ for large
$X$, with constants allowed to depend on $k$.

If $q>\sqrt{kp}$ and $s_q(kp)\le k$ we must have $q\le kp$.
Write $kp=a q+b$ with $0\le b<q$. Then $(a+1)(b+1)\le k$,
so $1\le a<k$ and $b<k$. If $b=0$, the only sufficiently large
prime divisor of $kp$ is $p$, which gives $a=k$. Otherwise $r_b$
divides $a q$, forcing $r_b=q$, impossible for large $X$.

For each $q\le\sqrt{2kX}$ at most $O_k((1+\log X)^{\lfloor\log_2 k\rfloor})$
positive integers up to $2kX$ have $s_q(n)\le k$. They have at most
$\lfloor\log_2 k\rfloor$ nonzero digits, each less than $k$, and
$O_k(1+\log X)$ possible positions. Summing over the small bases
therefore excludes only $o_k(X/\log X)$ candidates. This leaves
infinitely many primes $p$ as claimed.

The result gives no uniform growth rate in $n$. For example, when
$k=7,p=269$ the prime 941 gives $1883=2\cdot941+1$ and only six
positions, below $k+1=8$. At order 90,101 the case $k=11,p=8191$
does require 12. Both examples were checked independently.

## Measurements and limits

Three six-channel inputs per order used dispersed, alternating and
concentrated signals. The program materialized all the difference
vectors. It then timed seven batches of 180 queries for each method,
rotating the run order. Each entry below gives reads per query and
median batch process time divided by queries in microseconds. The last
column includes type and plan checks at every call.

| Order | Full integer | Exact residue | Two reads, precomputed | Two reads, checked |
|---:|---:|---:|---:|---:|
| 51 | 52 / 37.022 | 4 / 3.806 | 2 / 2.611 | 2 / 7.861 |
| 335 | 336 / 439.183 | 6 / 5.778 | 2 / 3.200 | 2 / 7.522 |
| 635 | 636 / 1544.872 | 6 / 6.789 | 2 / 3.550 | 2 / 9.022 |
| 959 | 960 / 4074.217 | 6 / 7.550 | 2 / 4.078 | 2 / 9.350 |

The precomputed column times the inner function in the timing script.
The public `compile()` also checks vector lengths. Its timing is not
reported here. The fully checked path lost to the residue baseline
at all four orders. At order 635 the three traces took 245 ms to
construct and all plans together took 0.477 ms to prepare. Repeating
a selection on stored data is a different workload from generating
the table. Over the three traces at that order, reading two endpoints
used 8,264 payload bits, versus 24,725 for the exact residue method
and 2,618,670 for the full sum. This measure counts bit length plus a
sign bit and excludes indices, delimiters and object overhead.

The [test suite](../tests/test_endpoint.py) includes all small moduli
through order 127, the first failed tie, and all 110,377 attainable
signed sums used at $k=19,H=2$. A separate program checked 350,720
assignments of the surviving orders, 686 pairs of indistinguishable
inputs and the exact linear-residue minima at nine orders through
90,101. The larger orders use column counts, with no dense array
timing claim. These measurements are from one host.

The method requires the specified signed amplitude promise and
random access to a difference table. It has no guarantee under
rounding of the observations. It does not replace the exact rule on
diffuse signals. The use of modular observations in other settings
has a substantial literature, including
[Bhandari, Krahmer and Raskar on unlimited sampling](https://arxiv.org/abs/1905.03901).
That work concerns reconstruction from folded samples of signals
under different assumptions. The contribution considered here is
the decision guarantee and its observation cost in this specific
finite difference model. No claim of general priority is made.
