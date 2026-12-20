# Eight scalar measurements

A learned rule replaced up to two experiments in the
[rank-four reconstruction](extension.md). Its coefficients reduce to
a two-mode recurrence. The main finding is where that rule is justified,
how it was identified, and how badly it can fail elsewhere.

## Assumption and exact cost

Use the [residual space](radius.md) $W$ of a real additive forest score.
Let its marked rank be at most four, so $\dim W\le 2$. Make one further
assumption, the **multiplier identity**
$$X(x*y)=(Xx)*y=x*(Xy) \quad(x,y\in W).$$
This says that ordinary propagation through an edge commutes with all
residual multiplications. It allows negative weights, non-diagonalizable
operators and indefinite pairings. It is a promise about the target.
A fit satisfying the identity does not certify the target.

**Theorem.** Among deterministic learners using ordinary real scalar
values on unweighted trees, the exact worst-case number of measurements
for this class is eight. The least possible worst-case order of a queried
tree is six. One procedure attains both bounds at once. All marked scores
then follow without further queries.

For a tree with at least two edges write $C(T)$ for its connected
coefficient. It can be obtained by summing $(-1)^{|S|} F(T-S)$ over
subsets $S$ of the original leaves, where the leaves themselves are
removed. The singleton terms of any omitted leaves cancel. Every
proper nonempty connected set of edges omits at least one pendant edge,
so it too cancels. This transformation is shared by the methods.

Write $P_j$ for the path on $j$ vertices, $S_j$ for the star with $j$
leaves and $Y_{ijk}$ for three arms of the indicated lengths from a
central vertex. Let $D$ have two adjacent centers each with two leaves.
Put $Zx=h*x$. The two commuting self-adjoint operators $X,Z$ give
$$C(T)=B(h,X^{e-l} Z^{l-2}h)$$
when $T$ has $e\ge2$ edges and $l$ leaves. In the contraction at an
internal vertex, each nonpendant edge contributes $X$. Multipliers
can be moved through every product and across the final pairing. All
leaves send $h$. Their $l-2$ remaining multiplications give $Z^{l-2}$.
This also covers zero products.

Choose $R=X$ or $Z$ so that $h,Rh$ are independent. The case when
neither works is handled by the [rank-four procedure](extension.md).
Let $a,b,c,d$ be $B(h,R^i h)$ for $i=0,1,2,3$ in order, local notation
independent of vertex and edge terms. The determinant $ac-b^2$ is
nonzero since the basis spans the nondegenerate plane, even for $a=0$.
Writing $R^2 h=\alpha h+\beta Rh$ and pairing with $h,Rh$ gives
$$\alpha=\frac{c^2-bd}{ac-b^2},\qquad \beta=\frac{ad-bc}{ac-b^2}.$$
Consequently for any $w$ with $e=B(w,h)$ and $f=B(w,Rh)$,
$$B(w,R^2h)=Q(a,b,c,d,e,f)=\frac{adf-bcf-bde+c^2e}{ac-b^2}.$$

Use the following table. Every entry naming a tree means its connected
coefficient. Each row predicts the last column from the preceding six
values. The second row reuses the first prediction.

| $R$ | $w$ | $a,b,c,d$ | $e,f$ | Output |
|---|---|---|---|---|
| $X$ | $Zh$ | $P_3,P_4,P_5,P_6$ | $Y_{111},Y_{112}$ | $Y_{122}$ |
| $X$ | $XZh$ | $P_3,P_4,P_5,P_6$ | $Y_{112},Y_{122}$ | $Y_{222}$ |
| $Z$ | $Xh$ | $S_2,S_3,S_4,S_5$ | $P_4,Y_{112}$ | $D$ |

Begin with $P_1,\ldots,P_4,S_3$. Query the fifth path vertex or the
fourth star leaf to complete the Gram test, then $Y_{112}$ and either
$P_6$ or $S_5$. All proper subtrees needed in these differences are
already available. If the first Gram test fails and the first norm is
nonzero, the tested direction is a known multiple of $h$. Its pairing
with the other direction gives $C(Y_{112})$ for free, paying for a
second test. If the first norm vanishes the two off-diagonal entries
already tell which direction to test or that $h=0$. When both directions
are dependent, the generated space has dimension at most one.
These branches use at most eight measurements.

For an explicit synthesis in the two-dimensional case, the Gram and
$R$ are known. The other commuting operator $A$ is determined by
$Ah$ through its two pairings, and $A(Rh)=R(Ah)$. Thus every coefficient
is available. The full $*$ table follows from $h*x=Zx$ and
$(Rh)*x=R(Zx)$, by the promise or associativity. The two offset terms
follow from $P_1,P_2$. The code instead supplies the missing moments
to the existing general linear solve. When a seven-vertex coefficient
is used it is inferred, never requested under this promise.

**Sharpness.** Take two scalar terms, so the connected moments are
$w_1r_1^i s_1^j+w_2r_2^i s_2^j$ with $w_1w_2\ne0$ and $r_1<r_2$.
Use the diagonal pairing with entries $w_1,w_2$, vector $(1,1)$, and
the diagonal maps $X,Z$ with rates $r_i,s_i$. Multiplication is
coordinatewise with factor $s_i$. These are valid scores. The first
four moments in the $r$ direction identify the two ordered roots of
$t^2-\beta t-\alpha$ and their weights by a nonsingular two-by-two solve.
The next two mixed measurements identify both $s_i$ by the same solve
and division by $w_i$. There are eight identifiable real parameters
including the offsets. Every ordinary label is polynomial in them.
At algebraically independent parameters each fixed list of seven or fewer
labels has locally maximal Jacobian rank and hence a positive-dimensional
fiber. Apply this to the actual list on that input. Equality of those
answers forces the same adaptive transcript. This proves the lower bound
as in the [five-measurement argument](connections.md).

For the order bound put the branch rates and offsets equal to zero.
Take path rates $(-1,1)$ with weights $(1/2,1/2)$ versus rates
$(-1/2,2)$ with weights $(4/5,1/5)$. The first three path moments
are $1,0,1$ in both cases. The fourth moments are $0$ and $3/2$.
A branching connected subtree has zero coefficient. All answers through
order five therefore agree, and the six-site path distinguishes them.

## What changed during learning

The [training plan](law-plan.md) and [frozen evaluation](law-freeze.md)
precede the corresponding experiments. The [run record](law-replay.md)
documents a serialization fix. A training example is a whole profile
of ten ordinary values, of which the first nine are used for the rule.
The learner sees no roots of a recurrence or operator entries. The generator sampled two different path rates without
replacement and separately two different branch rates without replacement.
Both modes vary. This qualifies the plan's description of independent
draws. The choice of shape coordinates and homogeneous degrees is human supplied.

The [equation learner](../algofoundry/laws.py) starts with the 77 unit
vectors for 56 cubic and 21 quadratic monomials. A new example $(x,y)$
intersects its current space with the hyperplane orthogonal to
$(x^{(3)},-y x^{(2)})$, using every unordered monomial once.
It keeps an integer basis and deploys a ratio only when one direction
remains and its denominator is nonzero. Otherwise it measures.
After 75 profiles two directions remain. The 76th selects the six terms
of $Q$, unchanged through profile 160. The [raw-score fit](../results/laws/summary.json)
requires 155 profiles in its 156-coordinate space and keeps 63 nonzero
coefficients. The smaller and shuffled fits end with no nonzero relation.
Replaying sixteen examples leaves 61 dimensions.

Every saved basis has been checked against its full prefix, with a
nonzero diagonal minor for independence and an independent modular
rank lower bound for the data. The raw and connected learners are
exact linear fits over nonlinear features. The policy is a separate
seven-weight logistic model updated on 1,024 tasks at five seeds.
The policy receives no information about the next candidate outcome.

## Frozen panel

All 96 target scores satisfying the six planned regimes were recovered
at eight labels by checkpoint 76 and the final model. Checkpoint 75
took exactly the same first eight measurements on each case and needed
more. The direct fit took 888 labels in total, the final fit 768. Both
were correct at their extended budgets. The classical formula, the final
fit with either fixed order and the fully fitted raw model with the
known change of variables all matched 96/96. The raw rule without a
coordinate change reached 48/96 under the cap. The ordering policy alone
saved no labels. The advantage is conditional on what each method was
given. No learned control outperformed the analytic formula.

The [test traces](../results/law-output/summary.json) contain 2,280
method-task outcomes. The [independent checker](../verification/law_results.py)
tests 25 ordinary unrooted trees through order seven, enough by the
[sharp order theorem](radius.md), and five further questions on eight
vertices, including four nonempty mark sets. It also checks every
teacher label. Across all 114 tasks the final model made 156 formula
calls on [149 different input directions](../results/law-inputs.json).
None was even a scalar multiple of a training tuple.

**Failure.** All 16 unrestricted stress cases failed at order six.
Of the two predetermined difficult examples one was exact and one
failed at order seven. They agree through six vertices. For both,
$h=(1,0)$, the pairing is Euclidean and $X$ swaps the coordinates.
One has zero product and satisfies the promise. The other uses
$(x*y)_2=x_2y_2$ with zero first coordinate and violates it. The
extra vertex exposes a term invisible to the eight-label learner.
Direct acquisition succeeds on all 114. The extra promise cannot be
deduced from an apparently consistent completion.

The ordering policy averaged 126.6 correct sixth probes before training
and 167 after, out of 256 on the source distribution. A smaller-magnitude
rule reached 166 and the exact training posterior 237. The trained
policy scored zero on 256 reversed cases. The [prefix overlap audit](../results/law-overlap.json)
separates repeats. On the 221 source-distribution rows with triples absent from training the final
policy reached 141 and the posterior 206. Rows can repeat. No independence assumption
about repeated tests or checkpoints enters these counts.

[Training](../results/law-cost.json) took 11.92 CPU seconds including
controls. The [recovered test](../results/law-costs/) records 58.47 CPU
seconds over the individual cases and policy evaluation. Worker elapsed
times were 385 and 1,938 seconds on a busy machine. These measurements
exclude development, generation outside the timed loops, failed runs
and subsequent audits. The acquisition corpus used 1,600 ordinary
measurements for the expressions and 7,168 for the policy, reused across
methods and seeds. The saving of 120 target labels alone cannot amortize
these costs.

The [bounded review](../reviews/law-review.md) identified a gap in
the verification of the detached coordinate. We reproduced a spurious
program that passed all five edit examples and gave 50 instead of zero
on a fully marked three-vertex path. The [regression test](../tests/test_law_certificates.py)
and stronger algebra checks reject it. The strengthened validation still
passes all 194 task-specific distinct programs in the original experiment.

## Could the jump be an artifact?

The [retrospective audit](sparsity-plan.md) constructed two distinct
directions fitting all 75 profiles without poles. They gave different
values at the first prediction on each of the 114 targets. However
among seven lines obtained by cancelling nonzero coordinates, one has
support six and all others support 76. Every remaining direction has
full support. Favoring sparsity already suffices at 75.

In a [second retrospective test](../verification/law_intervention.py)
we put the alternative directly in the deployed learner, holding the
teacher, policy and all metadata fixed, then put the released weights
back. The eight measurements and first prediction inputs agreed on every
task. All 114 first predictions changed. No alternative program was
exact. The algebra check rejected 42 before equivalence testing. Restoring
the weights [recovered all 114 traces](../results/law-intervention.json),
including 97 exact answers across the full panel. This identifies an
effect of specific coefficients, conditional on the supplied machinery.

We then gave a discrete search the benefit of hindsight. Allow at most
six nonzero coefficients in the same dictionary, each plus or minus one.
There are 7,914,250,729 settings up to overall sign. Split a support
after its third index, store all 597,058 signed halves of sizes one to
three, and perform 292,600 opposite-sum searches with a positive first
sign. Enforce increasing indices across the split and check short
supports separately. Verify exact residuals and reject a denominator
zero on any observed row. This covers every setting once, without
evaluating every full vector.

Only one survivor remained on the [planned eight-profile search](../results/sparsity.json).
The executable used [0.31 CPU seconds](../results/sparsity-cost.json)
excluding compilation and input preparation. In a further
[exploratory prefix scan](../results/sparse-prefix.json), four profiles
left 45 valid directions. Five gave 13 zero residuals but only one
pole-free direction. Every survivor on a longer prefix must survive
the shorter prefix, so five is the exact threshold for **this ordered
sample and restricted class**. Neither this extra assumption nor the
prefix scan was part of the learner. The result falsifies any claim
that learning the recurrence intrinsically needs 76 examples.
