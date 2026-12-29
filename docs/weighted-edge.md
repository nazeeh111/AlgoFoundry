# When the largest residue points to the wrong channel

At step 86 of a weighted evolution, two initial vectors are enough
to identify the active channel. Read sites 84 and 86 and subtract
nine times the first vector from the second, modulo 43. A
[trained five-weight score](../model/routed.md) decodes the result.

On a legal input, the three residues can be $(1,35,29)$. Their
distances to a multiple of 43 are $(1,8,14)$. The **first** channel
wins. The learned scores are $(3,-3,-2)$. Rescaling the distance
test cannot make it universally correct, even if one also changes
the two sites and both coefficients.

[Implementation](../algofoundry/weighted_edge.py) ·
[Experiments](../bench/weighted_edge.py) ·
[Independent verifier](../verification/weighted_edge.py) ·
[Exact program history](../results/routed/filters.json) ·
[Numerical checks](../results/routed/physical.json)

```sh
python3 -B -m algofoundry.weighted_edge
sh tools/check-weighted-edge.sh
```

## Where this came from

The earlier [calibration trial](response-results.md) missed its
cumulative-learning criterion. In two of its layered systems the
47-weight policy nonetheless found optimal three-site programs within
the original compiler. Each read site zero. Dropping that site
introduces another earlier pulse into the result. Could the remaining
two sites still give the correct answer?

The [new decoder](routed.md) can handle a target and two independent
nuisance events. On a case with terminal row $B_n$, purchased row
$B_t$ for $t>0$, and mixed coefficients $W=uB_n+B_t$, deleting
coefficient $W_0$ leaves a measurement of

$$
 uY_n+Y_t-W_0Y_0.
$$

This uses $Y_0=Z_0$. All three pulse times are distinct. The decoder
checks all required local comparisons before accepting a deletion.

We applied the same test to the first returned program of **every**
method on the 256 exposed primary instruments. Of the final policy's
17 eligible programs, four could drop site zero. Each had already
reached the old optimum. This changed its total from 2,924 to 2,920
reads with no additional calibration. The earlier paths-only fit
improved seven programs. This enlarged compiler is a post hoc
intervention. It leaves the original trial and its negative result
unchanged.

| Original case | Calibration | Modulus | Before | After |
|:---|---:|---:|---:|---:|
| nodes-01 | 44 | 43 | 13 | 12 |
| nodes-34 | 61 | 59 | 20 | 19 |
| layers-02 | 23 | 23 | 3 | 2 |
| layers-34 | 31 | 31 | 3 | 2 |

The two layered examples suggested looking at time $2p$, with an
earlier pulse at $p$. The exact identity, choice of weighted systems
and lower bounds below are mathematical follow-ups. The trained
program did not derive the identity.

## Signal model

Sites $i\ge0$ hold vectors of integers with at least three channels.
At time zero call them $Z_i$. One step applies the operator

$$
 (AZ)_i=Z_{i+1}+d_i Z_i+c Z_{i-1},\qquad Z_{-1}=0,
 \qquad d_{2i}=a,\quad d_{2i+1}=b.
$$

Write $Y_t=(A^t Z)_0$ for the left boundary. At each time from
0 through $n$, exactly one of its coordinates is nonzero with value
in $\{-2,-1,1,2\}$. All signs, magnitudes and channels can change
arbitrarily. The question is which channel is active at time $n$.
The answer need not give its sign or magnitude.

Each read returns one complete initial vector. Choosing a program
and checking its algebra cost separate work. The promise is exact.
One can realize any prescribed sequence $Y_0,\ldots,Y_n$ over the
integers, since $Y_t$ contains $Z_t$ with coefficient one and
depends otherwise only on earlier sites. Solve recursively. Interior
values can grow large. The result makes no claim about noisy data
or recovering an unrestricted field.

## The identity

**Proposition.** For any odd prime $p$ and integer $a,b,c$,

$$
 Z_{2p}-c Z_{2p-2}
 \equiv Y_{2p}-(a+b)Y_p+(ab-2c)Y_0\pmod p.
$$

Let $K=(A-aI)(A-bI)$. The terms moving by one site cancel. On even
sites $V_j=Z_{2j}$ the resulting operator sends $V_j$ to
$V_{j+1}+2cV_j+c^2V_{j-1}$ for $j>0$, and sends $V_0$ to
$V_1+cV_0$. On this new line let $e_j$ be reading coordinate $j$.
The polynomials $R_0=1$, $R_1=x-c$ and

$$
 R_{j+1}=(x-2c)R_j-c^2 R_{j-1}
$$

give $e_j=e_0 R_j(K)$. Substitute $x=2c+z+c^2/z$. By induction
$R_j-cR_{j-1}=z^j+(c^2/z)^j$ for $j\ge1$. For $j=p$ this is
$(x-2c)^p$ modulo $p$. Substitution is injective by the leading
power of $z$. Evaluating at $K$ and using the binomial identity
for commuting operators proves the formula, also when $c=0$.

## Two sites for weighted evolution

Take $(a,b,c)=(2,2,9)$ and $p>38$. The observation is

$$
 W=Z_{2p}-9Z_{2p-2}\equiv Y_{2p}-4Y_p-14Y_0\pmod p.
$$

The target magnitudes are 1 and 2. The other two events have
magnitudes 4 or 8, and 14 or 28. For disjoint subsets, equality
between a symbol with the target and one without would require a
signed target to cancel a sum of zero or one term of each other
kind. Over the integers this is impossible, and the difference
has magnitude at most 38. The first ambiguity condition of the
[decoder theorem](routed.md) therefore passes. Adding a target to
a pulse of size 4 or 8 cannot yield another such pulse, as their
differences are multiples of four and have magnitude at most 16.
This verifies the second condition. The learned score recovers
the channel for every legal input.

**Unrestricted optimality on an infinite subfamily.** If
$p\equiv1\pmod3$, even a deterministic procedure with arbitrary
integer decoding needs at least two site reads. A site below $2p$
does not determine $Y_{2p}$. Sites above $2p$ are unrestricted.
At $2p$ use the eigenvector $Z_i=3^i h_i$ with $h_i$ repeating
$1,-1,0$. Direct substitution gives $AZ=-Z$. Placing this sequence
on either of two different channels gives different answers and
the same zero vector at site $2p$. Only the prefix through that site
is needed. The rest can be chosen arbitrarily. The class of primes
is infinite, for example by Dirichlet's theorem on primes in
arithmetic progressions.

## Uniqueness among two-site linear measurements

For **all** primes $p>38$, consider one output vector obtained by
taking the same linear combination modulo $p$ on every channel of
at most two sites. The decoder of this vector may be arbitrary.

**Theorem.** Every universally successful such measurement is a
nonzero multiple of $W$. In particular one modular vector from a
single site is insufficient. For $p\equiv2\pmod3$ this result alone
does not rule out a one-site procedure using unreduced integers.

Any nonzero contribution from a site beyond $n=2p$ lets an arbitrary
tail mask the observation. Omitting site $n$ permits changing $Y_n$
without changing the measurement. Normalize its coefficient to one.
Writing

$$
 P_0=1,\qquad P_1=x-2,\qquad
 P_{j+1}=(x-2)P_j-9P_{j-1}
$$

gives $Z_j=e_0 P_j(A)Z$. Thus the measurement has response
polynomial $D=P_n+vP_i$ for $0\le i<n$, allowing $v=0$.

**Two dense blocks.** In $P_n$ the index ranges $1,\ldots,p-2$
and $p+1,\ldots,2p-2$ each have no consecutive zero coefficients
modulo $p$. To prove this, put $x-2=z+9/z$ and $w=9/z$. Then

$$
 P_j=\frac{z^{j+1}-w^{j+1}}{z-w},\qquad
 P_{2p-1}\equiv(x^p-2)P_{p-1}.
$$

The first identity and the recurrence give

$$
 2P_n\equiv(x-2)(x^p-2)P_{p-1}
          +x^{2p}-4x^p-14.
$$

The coefficients of $P_{p-1}$ at degrees $p-2,p-3$ are 2 and 22
modulo $p$. They follow by taking the two terms below the leading
term in the recurrence, namely $-2j$ and $4\binom j2-9(j-1)$
at order $j$. Hence the right endpoints of the two blocks in
$P_n$ have coefficients $-18$ and 9.

The second-kind Chebyshev identity $P_i=3^i U_i((x-2)/6)$ gives

$$
 L P_i=i(i+2)P_i,\qquad
 L=((x-2)^2-36)\,\partial_x^2+3(x-2)\,\partial_x.
$$

This is an integer polynomial identity, so it descends modulo $p$.
See the [Chebyshev differential equation](https://dlmf.nist.gov/18.8).
For $i=n$ the right side vanishes modulo $p$. In the coefficient
of degree $k$, the multiplier of the degree $k+2$ coefficient is
$-32(k+1)(k+2)$. It stays invertible when propagating within either
block. An adjacent pair of zeros would force the nonzero endpoint
to vanish.

**Counting nuisance terms.** When $i\le p$, the high block of $D$
is unchanged. For $i=n-2$, the identity for $W$ shows that this
block is multiplied by $1+v/9$. Thus unless $v=-9$ it has at least
$\lfloor(p-2)/2\rfloor$ nonzero coefficients. The case $i=n-2$,
$v=-9$ is the stated exception. For the remaining $i>p$ the value
$\lambda=i(i+2)$ is nonzero modulo $p$. Therefore
$P_n=D-LD/\lambda$. Four consecutive zeros of $D$ within a block
would give two consecutive zeros of $P_n$. This forces at least
$2\lfloor(p-2)/4\rfloor$ nonzero coefficients across the two blocks.
Both lower bounds are at least $(p-1)/3$.

Each nonzero earlier coefficient contributes four possible residues
when all pulses are placed on a common channel. The
[Cauchy–Davenport bound](https://web.math.princeton.edu/~nalon/PDFS/anrf3.pdf)
gives at least $\min(p,1+3m)$ residues after adding $m$ such
terms. These earlier pulses can therefore cancel the final pulse
exactly. The same zero measurement is possible on different target
channels. The triangular inverse makes each history legal. This proves
uniqueness.

## Why distance fails

A radial decision chooses the coordinate with strictly largest
distance to a multiple of $p$. Allow any shared linear combination
modulo this same prime. By uniqueness the only two-site candidates
are multiples of $W$.

Write $\|x\|$ for distance to a nearest integer. A multiplier divided
by $p$ gives $\theta$, which we may reflect into $[0,1/2]$. Put
$F=\min(\|\theta\|,\|2\theta\|)$ and
$G(x)=\max(\|x\|,\|2x\|)$. The worst target must beat each rival
when the three pulses are on separate channels. Put the first
nuisance on the target with opposing sign and leave the other on
a rival. Strict success would require

$$
 F>G(4\theta)+G(14\theta).
$$

Since $F\le1/3$, both terms on the right must be less than $1/3$.
For $G(x)<1/3$, one has $\|x\|<1/6$ and $G(x)=2\|x\|$.
Consequently $\theta$ must be within $1/24$ of 0, $1/4$ or $1/2$.
Near either endpoint $G(4\theta)$ alone is at least $F$. In the
middle case set $h=|\theta-1/4|$. Now $G(4\theta)=8h$ and
$F\le1/4+h$, so $h<1/28$. Since $G(14\theta)<1/3$ we also have
$h>1/42$. Thus $G(14\theta)=1-28h$ and the sum is
$1-20h\ge1/4+h$. This contradicts strict success.

Three sites suffice. Add $14 Z_0$ to $W$ and multiply by
$(-4)^{-1}$ modulo $p$. The retained earlier pulse has size at
most two. The final pulse has distance at least $(p-2)/4>2$.
The [two-response proof](../model/response.md) applies. The separation
compares a single shared projection at the specified prime and
a strict maximum. Multiple outputs, different moduli or programs
with other side information are outside that lower bound.

## A different family exposes the effect of replay

In the weighted family even the last-block decoder passes. The
following construction deliberately exercises its weakness. Take
a prime $p\ge29$, set $s=5^{-1}\pmod p$ and use representatives of
$a=2$, $b=s-2$, $c=(3s-4)/2$ modulo $p$. The identity gives

$$
 -5(Z_{2p}-cZ_{2p-2})\equiv -5Y_{2p}+Y_p+Y_0\pmod p .
$$

The amplified target has distance at least five and the other two
pulses together can shrink its lead by at most four. Thus a radial
rule works here too. The example studies the effect of replay
within a fixed learned scoring model.

Take all three pulses on one channel with amplitudes $1,1,2$ in the
order shown. Its residue is $-2$ and the other channels show zero.
The winning signature 212 differs from the arithmetic source's 148,
but they agree on all five selected membership tests. The quiet
signature is 65 in both. The last-block model scores the true channel
at −5 and the quiet ones at −4. The replayed model gives the quiet
ones −6 and succeeds. A correct compiler rejects the failing program
before deployment. The second checkpoint and pooled fit also succeed.

## Which steps were learned?

For the 86-step system, the earlier policy asked for step 43 and
returned taps $(0,18),(84,13),(86,32)$ modulo 43. With the new
decoder, the first tap can be deleted. The remaining measurement
equals $32W$. On the second family at $p=29$ the policy bought
step 29 and returned $(0,28),(56,6),(58,24)$ modulo 29. The same
deletion works. No additional calibration is used.

We checked every prime from 41 to 127 for the first family and from
29 to 127 for the second. The fixed policy bought a row leading to a
successful deletion on **2 of 19** and **8 of 22** examples respectively.
The formula requests time $p$ directly, giving the two-site decision
on every example. The policy's original search counts an inspection
of time zero as a purchase. It sometimes spends its entire budget
there. The example selection and families were developed after
inspecting the earlier results. These are mathematical demonstrations
and failure analyses on exposed inputs.

The independent verifier regenerated all 41 measurements, enumerated
70,848 signed placements, checked 164 full integer trajectories and
verified the prices of 469,472 normalized competing filters across
21 primes. It also replayed the deletion on all 22 methods in the
earlier panel. The [tests](../tests/test_weighted_edge.py) include a
direct enumeration of all two-site rivals for step 86, invalid taps
and examples where removing a coefficient is impossible.

## Process time and preparation

The [first timing run](../results/routed/kernel-cost.json) on four
constructed inputs per setting used a fast lookup for two reads but
computed distances directly for three. At 86 steps and three channels
the median times were 1.205 and 1.857 microseconds per input. Matching
the lookups reduced the apparent advantage substantially.

In the [second run](../results/routed/prepared-cost.json) all methods
use dense residue lookup and the same strict maximum operation. The
graph method uses the same two sites with scores computed afresh for
this instrument by topologically sorting the required comparisons.
It has no fitted weights. The five-site formula is also specialized.
For the constant medium the Laurent identity at time $p$ gives
$Y_p\equiv Z_p-9Z_{p-2}+2Z_0$. Substitution gives
$Y_{2p}\equiv W+4(Z_p-9Z_{p-2})+22 Z_0$. This baseline recovers the
entire final vector modulo $p$.

The table gives **median process microseconds per input** for prepared
Python kernels on the recorded machine. Four inputs were repeated 256
times within each of nine batches, rotating the order of methods.

| Steps | Channels | Two, trained | Two, graph | Three, radial | Five, exact |
|---:|---:|---:|---:|---:|---:|
| 86 | 3 | 1.148 | 1.150 | 1.213 | 1.839 |
| 86 | 16 | 3.884 | 3.840 | 4.555 | 7.233 |
| 194 | 3 | 1.379 | 1.374 | 1.575 | 2.098 |
| 194 | 16 | 4.656 | 4.711 | 5.548 | 8.556 |
| 502 | 3 | 2.036 | 1.997 | 2.335 | 3.064 |
| 502 | 16 | 8.298 | 8.325 | 9.418 | 13.977 |

There is no clear execution advantage over the graph method. Both
use precisely the same loop. At 86 steps and three channels, median
table construction took 62.234, 92.562, 11.266 and 0.359 microseconds
in column order, with 64 preparations per batch. At the observed rates
the trained table needs hundreds of uses to repay its extra setup
versus three reads at that setting. Dense tables are a timing choice
that takes $O(p)$ space. The [sparse implementation](../algofoundry/weighted_edge.py)
uses a bounded number of dictionary entries regardless of the prime.

These are measurements on a shared CPU with exact integer inputs.
They exclude generating the inputs and finding the program. The
full trace includes input digests and setup samples. Both timing
scripts validate the stored workloads by default. To take new
measurements without overwriting the originals, run

```sh
python3 -IBu bench/weighted_cost.py --measure
python3 -IBu bench/weighted_prepared.py --measure
```
