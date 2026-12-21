# When every pair agrees and the last choice still matters

A failure in the [rounding project](rounding-math.md) suggests a way
to distinguish a limitation of the training signal from a limitation
of the representation. The data in this note are **development data**.

The 72-grid pilot optimizer put a large negative linear coefficient
on the frequency of pairwise disagreements and a positive one on
net pair victories. Those features compare quadratic penalties. This
prompted a stricter diagnostic on all the previously seen grids.
Call a coordinate locally unchanged if fixing any other coordinate
first leaves its rounded value unchanged and fixing it first leaves
all other rounded values unchanged. This is exact equality of integers.
We tested the tempting inference that such a coordinate is safe to
take first whenever a working continuation exists.

It is false. Of 192 derivative problems at known minimum precision,
111 admit a working order and at least one locally unchanged
coordinate. Six have such a coordinate which eliminates **all**
working continuations if taken first. For 30 prediction and 30 block
problems the corresponding figures are two of 17 and three of 14.
[Traces and order counts](../results/round-pilots/diagnostic.json)
include all cases. Other orders can fail too.

## Three coordinates are enough

The [case](../results/section-source/0-026.json) asks for a fifth
derivative through degree five on nine sites, in the signed
generating-polynomial convention. Use the weights
$(3,2,3,2,5,4,3,4,3)$ and slack $1/125$. The real optimum is six.
At gain 512 the allowed numerator cost is $387072/125=3096.576$.
Let 0, 1, 2 index the three centered columns. Every coordinate
is locally unchanged. The first two coordinates of every permutation
receive their respective entries in $(-256,-365,-73)$.

| Orders | Final coordinates | Cost | Within budget |
|---|---|---:|---|
| 012, 102, 120, 210 | $(-256,-365,-73)$ | 3,104 | No |
| 021, 201 | $(-256,-366,-73)$ | 3,090 | Yes |

The second row yields the numerator
$(73,-182,-2,258,0,-258,2,182,-73)$.
A [standalone derivation](../verification/round_obstruction.py)
checks the real optimum from a dual polynomial, enumerates all
512 signed sums for each ray, integrates the eight tetrahedra
separately and solves every conditional system over the rationals.
The [record](../results/round-obstruction.json) gives each exact
conditional mean. Two coordinates cannot exhibit this failure,
because the two possible orders are already the entire pair test.

## A family with no visible disagreement before the final decision

This section concerns abstract quadratic rounding states. Realizability
by the polynomial filters above is established for the concrete
three-coordinate obstruction only.

For any $s=d+1\ge3$ mark one coordinate 0. Put $b=1/4$,
$c=1/(4d)$, give the d other coordinates means b, and set
$m_0=-1/2+(d-1/2)cb$. Let V be the identity except for
$V_{0i}=V_{i0}=c$ on the d spokes. It is positive definite since
$1-dc^2>0$. Apply exactly the conditional rounding dynamics used by
the model. Every proper prefix of every permutation yields zeros.

Indeed, as long as 0 is unassigned, the other coordinates are
independent and round to zero. Given r such zeros the conditional
mean at 0 is
$$
 -\tfrac12+(d-\tfrac12-r)cb .
$$
It rounds to zero unless $r=d$, when it rounds to minus one.
If 0 has already been rounded to zero, after r additional or previous
spokes fixed at zero a remaining spoke has conditional mean
$$
 b-c\frac{m_0-rcb}{1-rc^2}.
$$
It lies strictly between zero and one half, since
$b+c/(2(1-dc^2))<1/2$. This completes the induction. Only orders
ending at 0 produce the alternate vector. With the quadratic
criterion $(z-m)^\top V^{-1}(z-m)$ the alternate vector costs
$cb/(1-dc^2)$ less. This follows by conditioning on all spokes
and comparing the two squared distances to the last mean.

For a uniformly relabeled hidden center, any strategy observing only
the previously rounded **integers** of proper prefixes, even across
multiple experiments, has probability $1/s$ of putting it last on
its first completion. The observation history gives no information
about its label. This bound does not apply when the means, covariance,
partial costs or completed examples are visible. In particular it
is no lower bound on the released model's information.

## What changes when the final position can be queried?

With current m and V, let $t_i$ be the independent nearest integers
and $P=V^{-1}$. Fix all other coordinates to their entries of t.
Completing the square in the quadratic criterion gives the mean for
coordinate j if it comes last under those assignments,

$$
 \widehat m_j=t_j-\frac{[P(t-m)]_j}{P_{jj}} .
$$

The new binary input marks whether this mean rounds differently
from $t_j$. This tests a particular hypothetical assignment. It does
not predict that those other coordinates really will be chosen.
The precision after conditioning is the corresponding principal
submatrix of P, by the same square-completion argument. Hence a
single inverse at the root and one matrix-vector product per
decision give every flag. The [implementation](../algofoundry/round_joint.py)
uses a fraction-free adjugate since the common factor cancels.

Consider the fixed modification that defers marked coordinates if
there is any unmarked alternative. On the abstract family, exactly
the center is marked before it is fixed. Deferring it recovers the
alternate vector at every size. On the nine-reading example,
coordinate one changes only at the end. The rule defers it at
both decisions, producing cost 3,090. These favorable cases do not
imply that a change at the end is desirable in general.

With the 72-grid pilot model and the same 252 earlier problems,
the modification rescued six derivatives and one forecast, with no
loss. With the fixed pairwise vote it rescued three derivatives, one
forecast and one block sum, but lost two derivatives and one forecast.
This motivated an additional training comparison planned before the
new families were scored. Every development observation is disclosed
in the [intervention log](../results/round-pilots/joint.json).

## Matched refit

Keep the published 414-weight primary architecture and schedule.
Replace only coordinate position, at zero-based input index seven,
by the binary flag. A matched control sets that input to zero and
another permutes its values inside each training state, once per seed,
with the genuine input at evaluation. These extra runs start at the
same weights as the original actor. They process the same batches,
branches and terminal costs. The flag and its interpretation were
constructed by the researcher following the counterexample. The
fit is allowed to use it, ignore it or prefer an opposite decision.

The [refit code](../algofoundry/train_joint.py) reuses saved choices.
Every nonterminal transition between retained nodes still removes
one coordinate. To prove this, a contracted node could have a
nonterminal successor only if every possible first decision could
reach that same successor. Such a successor would have already
assigned every currently free coordinate, which makes it terminal.
Thus the exact conditional frames can be recovered by following
edges between retained states. This refit needs no extra terminal
evaluations. Reconstructing the covariances and new inputs does cost
time and is accounted for separately.
