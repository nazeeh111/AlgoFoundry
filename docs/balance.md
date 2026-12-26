# What can the verdicts certify without another read?

A verifier can prove that it beats **every fixed order** on a batch
without running a single alternative. For the [registered menu](read-order.md)
it needs four counters. The resulting cost bound is exact on 392 of
432 measurement tasks. A family of calibrated sensors also exposes
a failure of the learned cutoff when the number of choices grows.

These are post hoc deductions from the [deployment experiment](read-results.md).
They concern the cost of reading an existing store under its specified
proof rules. They make no claim about the work to construct the store.
The restriction on proof rules matters. Stronger information about
the physical measurements can invalidate the bound.

[Monitor](../algofoundry/balance.py) · [Solver experiment](../bench/balance.py) ·
[Observations](../results/balance.json) · [Independent check](../verification/balance.py)

## Four counters

Use the same menu for every verifier. Let $P,F$ denote the numbers
of pass and fail proofs, $U$ the number of paths still unresolved at
twelve reads, and $R$ the total paid. A request for a direct price
counts in $U$ regardless of the price. For any permutation the charge
is at least

$$
                 L=2(P+F)+12U+\min(P,F).
$$

Every method can buy the whole store. Thus the three verdict counts
are invariant. No proof uses fewer than two readings. The 108 tests
have ten two-reading supports. The pair $(2,11)$ proves a pass,
and the other nine can only prove failure. For a fixed first pair
at least one sign must buy a third reading. This proves the bound,
including for fixed orders chosen after seeing all inputs. A mixture
of fixed orders independent of the path obeys it in expectation.

The same argument works for any menu requiring at least $r$ reads,
with at most one verdict per support of size $r$. For multiple
verdicts of total mass $V$, unresolved mass $U$, $d$ available
measurements and largest certified verdict mass $M$, the cost is
at least $rV+dU+V-M$. All masses may be weighted. Reset the counters
whenever the comparator is allowed to choose a new order.

| Family | Pass | Fail | Unresolved | Paid | Sum of bounds | Exact fixed minimum | Tight tasks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Heat | 1,062 | 17,082 | 0 | 36,381 | 37,346 | 37,350 | 214/216 |
| Aperture | 834 | 17,301 | 9 | 36,883 | 37,196 | 37,296 | 178/216 |

These are raw reads summed after computing a bound on each task.
With equal task weights the monitor gives 116,377 and 116,919,
respectively, against bills of 111,433 and 114,372. The lower
bounds certify 7,491 of the observed 8,167 savings. They require
only the billing stream of the one deployed program once the
menu property has been checked. The offline experiment additionally
replays the proofs and fixed orders to measure tightness.

### Why a pair has one polarity

This feature extends beyond the 108 tests under a specific relaxation.
Consider arbitrary convex functions on the measurement interval, with
no sign restriction. For two absolute observations with distinct centers,
their restrictions to affine functions are independent. Subtract
an affine function from a hinge so that both observations become zero.
Some hinge leaves a nonzero target value. Otherwise target evaluation
would be a linear combination of the pair on all sampled data, since
affine functions and hinges span them. This is impossible for this
menu. The negative sites unique to the symmetric increments force
their coefficients to vanish, the displaced averages have their own
unique sites, and none of the four remaining evaluations is the target.
The six increments annihilate all affine functions and belong
to the dependent case below.

Adding an arbitrary nonnegative multiple of the corrected hinge
preserves both readings and convexity. It pushes the target without
limit in one fixed direction. Thus two values cannot sometimes
establish a pass and sometimes establish a failure using only this
relaxation. When the two affine restrictions are dependent the target
can be moved in both directions by a suitable affine function, since
no absolute measurement is centered at the target. This also covers
a single acquisition. Integer pricing and tolerance boxes do not
block the argument since the entire ray is continuous and the readings
are fixed. The abstract curve may become negative elsewhere. Requiring
a globally nonnegative curve changes the problem.

## A sharp separation at the minimum physical precision

There is a converse for one-comparison programs settling every path
in two readings. Their first reading is common, and the two suffixes
can use at most two different second readings. A fixed permutation
can try the more frequent second reading first, then the other.
It spends at most $5/2$ reads on average. Thus the ratio of best
fixed cost to the two-read program is at most $5/4$. The following
family attains the ratio. It also distinguishes a learned threshold
from its analytic reset. Both use the same suffixes.

Let $h$ be odd, $1\le h\le 99{,}999$, $d\ge11$, $m=2^d$,
$s=h+1$, $p=h+2$, and $r=64m+2h+1$. Observe each of $s$
independent scalars $v_j$ and its calibrated replica $c_jv_j$
with separate unit error bounds. Set $c_j=m$ for the first $h$
and $c_s=m/2$. Target $r\sum_jv_j$. At gain $g$, every exact
integer formula has weights $gr-c_j z_j$ and $z_j$ on each pair.
The total noise price is

$$
 J_g(z)=\sum_j\bigl(|gr-c_jz_j|+|z_j|\bigr).
$$

At gain $m$, the unique real minimizer is $z^*=(r,\ldots,r,2r)$
with price $\mu=pr$. Use relative tolerance $B/\mu$ with
$B=h(m-1)/2$. The real minimum scales with $g$. At gain $m/2$
the first $h$ optima are half-integers, so each costs at least
$(m-1)/2$ extra. Their sum $B$ exceeds the allowed $B/2$.
Doubling would preserve feasibility at every larger gain. Thus
$d$ is the minimum and $z^*$ is an integer witness. This setting is
designed to study information costs. The explicit optimum makes it
easy to solve the underlying filter problem directly.

### Verify the binary chart without enumerating a tree

At gain $m$, moving a single coordinate by $-a_j$ or $b_j$
reaches the boundary, where

$$
 a_j=B/(c_j-1),\qquad b_j=B/(c_j+1),\qquad
 D_j=a_j-b_j,\qquad T_j=p(a_j^2+b_j^2).
$$

Since $a_j<z_j^*$ there is no further bend along these segments.
The [rounding schedule](../algofoundry/rounding.py) uses the mean
$z^*-D/p$ and a matrix proportional to
$\operatorname{diag}(T)-DD^\top$. After fixing $j$ of the first
$h$ positions, $k$ of them to $r-1$ and the rest to $r$,
the predicted mean for remaining coordinate $i$ is $z_i^*-D_i\xi$,
where

$$
 \xi=\frac{1/p - k(m^2-1)/(p B(m^2+1))}
                {1-2j/(p(m^2+1))}.
$$

To verify the formula, invert the fixed principal block with the
rank-one inverse formula. Each fixed index contributes
$D_i/T_i=(m^2-1)/(pB(m^2+1))$ times its move indicator in the
numerator. It contributes $D_i^2/T_i=2/(p(m^2+1))$ to the
subtracted term in the denominator. The remaining matrix is
$\operatorname{diag}(T)-DD^\top/(1-2j/(p(m^2+1)))$ on the
unfixed indices. The last diagonal stays largest.
Indeed $T_s>3T_1$ and the fractional correction to $T_s$ is
$2/[p(c_s^2+1)(1-2j/(p(m^2+1)))]<1/100$.

As $k\le h<B$, we have $0<\xi<1.001/p$.
Thus every deficit is positive and less than $1/2$ because
$D_s\xi<1.001h(m-1)/(p(c_s^2-1))<1/2$.
The smallest-diagonal pivot with earlier ties chooses the first $h$
in order. Their options are exactly $r,r-1$. The last step rounds
to $2r$ for every path, with a nonzero displacement $\eta=D_s\xi$
computed at $j=h$. This proves the assumed history inductively.
The final normalized curve at a path with $k$ alternate choices is

$$
 f(t)=\frac{2k}{h}+
       \frac{\eta}{B}\bigl(c_s|1-t|-(1-t)\bigr).
$$

In particular $f(1)=2k/h$ and $f(1/2)=2k/h+\xi/(c_s+1)$.
All sampled replica weights stay positive on $-2\le t\le 2$.
Exactly half of the $2^h$ paths pass, by complementing every bit.
Every bit is pivotal on some path.

### Proof costs and the first scale failure

Use $Q=10^7$ ticks per unit, error allowance 10 per reading and
$X_i$ the purchased integer. Since $B$ is a half-integer the pass
and fail barriers in excess units are $1+1/(2B)$ and $1-1/(2B)$.
For a proof with target coefficient of magnitude one the total
penalty, including the actual measurement error and guard, is at
most $20/Q$ times the sum of the absolute observation coefficients.

* On a failing path $2 f(3/4)-f(1/2)=2k/h$ is a lower bound,
  detected with readings 2 and 3. Its margin is at least $1/h$.
* On a passing path the upper bound from readings 2 and 11 is
  $2k/h+0.82c_s\eta/B$. Its extra term is less than $0.002/h$.
  Both two-value certificates tolerate a penalty of $60/Q$.
* If a passing path takes the high branch, the first two reads
  cannot establish a pass. The third, index 6, is the symmetric
  increment at radius one. It vanishes here by affinity on $[-1,1]$.
  The three-reading upper bound
  $2 f(3/4)-f(1/2)+2X_6/Q$ before guarding uses the measured
  increment. Its exact center is $2k/h$. The penalty $100/Q$
  is strictly smaller than $1/h$.

Consequently a fixed order beginning $2,11,3$ attains $5/2$
and the verdict bound proves optimality. The unit threshold
compared with $X_2/Q$ always selects the correct sign, attaining
two reads. For the trained cutoff $0.9841811$, the highest passing
class has $f(1/2)=1-1/h+\xi/(c_s+1)$. For odd $h\le63$ this is
at most $1-(1-1.001/1025)/63$, still below the cutoff with the
ten-tick allowance. For odd $h\ge65$ it exceeds the cutoff even
after the allowance. No failure takes the low branch. The resulting
read count for exact nearest-tick readings is

$$
 2^{h+1}+\sum_{k=0}^{(h-1)/2}
  \binom hk\,\mathbf 1\{\operatorname{round}(Qf(1/2))>9{,}841{,}811\}.
$$

At $h=63,d=11$ the ordinary solver produced $9{,}841{,}420$
on the last passing class. At $h=65,d=11$ it produced $9{,}846{,}299$.
The respective costs were two and three. We ran the solver on every
path at $h=1,3,5,7$ and four paths each at $h=13,63,65$.
The grouped calculation instead uses exact rational observations
on every Hamming class for 17 choices of $h$ through 4,095.
It does not enumerate $2^{4095}$ paths. The claim for unbounded
$d$ assumes the observation contract. Real hardware has finite
range, and the proof makes no uniform floating-point guarantee.

If the tick scale increases with $h$ so that $Q>100h$ and the
fractional cutoff stays fixed, the extra charge per path tends to
$1/2$. Indeed the normalized Hamming weight converges in probability
to one, while exactly half the paths pass. The chance of taking
the low branch vanishes. In this limit the learned advantage over
the best fixed order disappears. The unit cutoff retains the sharp
factor $5/4$. This extension changes the resolution and holds for
exact observations as well.


## A counterexample with a stronger verifier

An independent [review](../reviews/balance-review.md) suggested
testing the physical fact $f\ge0$ directly. Write $A=u_{11}$ and
$v=u_3$. Convexity and nonnegativity imply
$
        (91v-50A)/66\ \le f(1)\le\ 91A/66 .
$
For the upper bound interpolate on $[0.09,1.41]$ at 1 and assign
the larger interpolation coefficient to both nonnegative endpoints.
For the lower bound interpolate at $0.75$ on $[0.09,1]$ and use
$f(0.09)\le2A$. At $h=1$, $d=11$ the passing upper bound is below
0.000595 and the failing lower bound above 1.2423 even after charging
20 ticks per term for uncertainty and the guard. A fixed order
starting with 11 then 3 spends one and two reads respectively.
These extra rules violate the monitor's two-read assumption. Their
joint effect on the learned program is examined separately.
