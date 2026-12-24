# When three individually solvable predictions cannot share a policy

The [original experiment](marginal-results.md) found one obstruction
to a required rounding decision. There was still room for a different
explanation of the other misses. A good choice can be available in
isolation yet incompatible with what the same weights must do on
another task. Here are three examples where this happens for **every**
mixture in the proposed class. A learned switch after a single
threshold resolves the conflict on these examples. It performs
poorly across the larger study.

This is a retrospective study. I selected the triangle of incompatible
cases after the 180-case test and chose the candidate clocks in light
of that result. The engine learns the distributions and cutoff from
the three signals. Treat the resulting rule as an existence witness.
The old panel is exposed. There is no new test family in this analysis.

## A tight separation

Fix the original [binary actions and observations](adjacent-model.md).
At each pivot the nearer integer is 0, its alternative is 1, and the
last coordinate is always rounded to nearest. The pivot order on each
case is fixed from its covariance. The policy receives the certified
minimum fractional depth. It gets no solution coefficients.

| Case | Signal | Samples | Depth | Sole successful path | Cost | Next cost |
|---|---|---:|---:|---|---:|---:|
| A | [Cycle, degree 10](../results/marginal-panel/cycle-10-06-standard.json) | 21 | 6 | `11010` | 6,470 | 6,490 |
| B | [Shifted surface, degree 4](../results/marginal-panel/surface-04-05-shift.json) | 20 | 0 | `1000` | 155 | 157 |
| C | [Shifted surface, degree 5](../results/marginal-panel/surface-05-08-shift.json) | 29 | 1 | `1011110` | 1,020 | 1,022 |

The [reader](../verification/remaining.py) verifies the real duals
and minimum-depth proofs and prices all $32+16+128=176$ paths.
It independently solves the rational conditioning equations on the
successful paths. Integer comparisons round square roots to the same
seven places. Each entry below refers to the required decision **on**
the successful path. On an earlier wrong decision the case is already
lost.

Let $L_c(z)$ be the score for branch $c$ at one mixture component
$z\in\mathbb R^3_{\ge0}$. For each site i let $h_i$ be the absolute
reading, $g_i$ the signed excess and $q_i$ the triple of predicted
error magnitudes from the [observation model](adjacent-model.md).
They all depend on the branch. Put

$$
 L_c(z)=\sum_i [g_i+(q_i^\top z-h_i)_+],
 \qquad M_e(z)=L_{1-c_e}(z)-L_{c_e}(z).
$$

Here $c_e$ is the required action at event e. Let $P$ be a single
law of z with finite first moments. Every finite mixture is permitted.
A necessary condition for each decision is
$\mathbb E_P M_e\ge -5\cdot10^{-7}$, accounting for the tie convention.
For a far action the actual test is strictly above $5\cdot10^{-7}$.

**Claim.** A single fixed law can solve at most one of A, B, C.
Even an arbitrary law for each elapsed step cannot solve A and B
together. One switch based on how many coordinates are left suffices
to solve all three. Among single thresholds on this integer count,
the split between three and four is forced.

**Proof.** Use one-based steps. The table bounds the maximum over
all z of the weighted average of the two required advantages.
For example, the first row maximizes $(7M_{A2}+M_{B2})/8$.

| Events | Weights | Vertices | Exact maximum |
|---|---:|---:|---:|
| A2, B2 | 7, 1 | 258 | $-5262596369279/57402032000000$ |
| B2, C1 | 3, 5 | 526 | $-339/320000$ |
| A2, C6 | 7, 4 | 342 | $-82641/110000000$ |

Every maximum is less than $-0.00075$. For a row, subdivide the
octant by the hinge planes of the required costs, which occur with
negative coefficients. On each cell the sum is convex. The final
slope along a ray is the sum of the corresponding signed linear
slopes because all hinge normals and recession vectors are
nonnegative. The [certificate](../results/remaining-limit.json)
checks that all three coordinate slopes are nonpositive. Convexity
therefore gives no increase along any recession ray. Each cell is
pointed, so its maximum occurs at a vertex. The reader intersects
triples of the planes and coordinate faces and evaluates the rational
values. Taking expectations of any one row rules out meeting both
necessary inequalities. This also allows small score errors. An
absolute perturbation **of each score difference** below $0.00074$
cannot close the gap, provided the observations stay fixed.

A2 and B2 are both second actions. They leave respectively four
and three coordinates after the current choice, counting the last
automatic one. Thus a single integer cutoff must split these counts.
The following short construction attains the bound. For three or
fewer remaining coordinates take the single atom
$(1,1,5000)/10000$. Otherwise use

| Atom times 10,000 | Mass |
|---|---:|
| $(100000,1,1)$ | $10/29$ |
| $(180000,1,1)$ | $1/29$ |
| $(1220000,1,1)$ | $18/29$ |

The exact reader checks all 16 required decisions, with minimum
unrounded advantage above $0.00076$. Every entry and mass is positive.
A component can be repeated with its mass split to realize a law
with exactly eight components. This establishes the count-one lower
and upper bounds for switches. Providing three different stationary
laws and an unrestricted per-case selector is a different resource.
A selector for whole cases needs at least three experts if the
three cases are each solvable by a stationary law. The next numerical
checks concern the two-law sequential rule.

## Fitting from failures

Run these commands from the project root with Python 3.12 and
`requirements-verify.txt` installed. The proof reader alone uses
only the standard library.

```sh
python3 -m algofoundry.remaining --out build/remaining
diff -qr results/remaining build/remaining
cmp build/remaining/rules.json model/remaining.json
python3 -I verification/remaining.py --out build/remaining-limit.json
cmp build/remaining-limit.json results/remaining-limit.json
python3 -m bench.remaining_panel --out build/remaining-panel.json
cmp build/remaining-panel.json results/remaining-panel.json
python3 -I verification/remaining_panel.py --out build/remaining-verified.json
cmp build/remaining-verified.json results/remaining-verified.json
```

The [trainer](../algofoundry/remaining.py) takes the [three
specifications](../examples/remaining.json) and depths. It enumerates
its own candidates to find a successful path, requiring uniqueness
for this experiment. The successful path gives a set of sign
requirements. It retains these observations when fitting the next
example. A failed fit on two events with a verified upper strategy
rules out any proposed context that merges them. It tries a constant
rule, then cuts on elapsed and remaining counts. For each surviving
group it fits a distribution. It takes the first strict solution.
The fitted [rational weights](../model/remaining.json) require no case
labels or archived paths at inference. They differ from the shorter
construction above, which was selected by hand after seeing the data.

| Example added | Cost before | Cost after | Rule after | Fits all examples so far |
|---|---:|---:|---|---:|
| A | — | 6,470 | Constant, three components | 1/1 |
| B | 167 | 155 | Two groups at three, two and three components | 2/2 |
| C | 1,030 | 1,020 | Two groups at three, two and four components | 3/3 |

The smallest fitted advantage exceeds $0.0024$. The [history](../results/remaining/stages.json)
records measured costs, changes to the weights and cuts, failed
contexts and optimization traces. Prior examples were replayed.
There was no improvement on B or C sufficient to solve either before
training on it. The structural result does not establish that
learning will choose good coefficients for unfamiliar signals.

### Try to disprove a practical advantage

Apply each policy on the same [180 archived problems](../results/marginal-panel/)
with one completed proposal at the supplied gain. The three selected
examples are included. The first three fits improve on the training
cases but the final fit loses substantially elsewhere. The two
separate laws and their swap test the effect of routing.

| Policy | Cycles | Surfaces | Total | Training examples |
|---|---:|---:|---:|---:|
| After A | 37 | 34 | 71 | 1 |
| After A and B | 48 | 49 | 97 | 2 |
| After all three | 47 | 51 | 98 | 3 |
| Early law everywhere | 25 | 27 | 52 | 0 |
| Late law everywhere | 55 | 73 | 128 | 1 |
| Swap early and late | 33 | 42 | 75 | 0 |
| Short manual rule | 48 | 52 | 100 | 3 |
| Original 32 weights | 57 | 75 | 132 | 0 |

The last fit rescues ten and loses 44 relative to the original model.
Excluding the three examples used in this study, the second and third
fits each solve 95 of the other 177 cases. See the [individual
proposals](../results/remaining-panel.json) and their [independent
replay](../verification/remaining_panel.py). The [training and trace
generation](../results/remaining-cost.json) took 0.98 process seconds.
The [retrospective evaluation](../results/remaining-panel-cost.json)
took 6.03, including 1.76 shared setup, 0.41 for the new rule and
0.26 for the original actor. These are single measurements on a
shared CPU. They omit the exploratory choice of cases and clocks,
the original collection of reference proofs and independent checks.

## A finite problem with no a priori limit on coefficients

The model above needs a subroutine for deciding if the same weights
can make a specified list of choices. The following reduction is
for a **given** set of successful paths. A set of alternative paths
per problem adds a disjunction. The theorem makes no claim about
the cost of discovering those paths.

Multiply all inputs by $10^7$ and include the signed half-unit (five
in this scale) in each comparison. A desired action gives one test
$f_i(z)$ whose expectation must be positive for a far action and
nonnegative for a near one. Write m such comparisons in the form

$$
 f_i(z)=c_i+\sum_\ell s_{i\ell}(q_\ell^\top z-h_\ell)_+,
 \qquad z\in\mathbb R^3_{\ge0}.
$$

Offsets and signed multiplicities are integers, and each normal and
threshold is nonnegative and integral. This section allows zero
coefficients. A strict fit can be perturbed to positive coefficients.
A weak fit requiring zeros need not correspond to finite softplus
parameters. The result concerns unrestricted mixture size.

### A linear feasibility test including ties

**Proposition.** Simultaneous realizability by a common probability
law with finite first moments, with any prescribed strict and weak
tests, reduces to a single rational linear program with one variable
per arrangement vertex and three more for the unbounded directions.
If feasible, a finite rational solution exists. For a fixed number
of features this has polynomial input size.

**Construction.** Use homogeneous coordinates
$v=(x,d)$, where $x\in\mathbb Z_{\ge0}^3$ and d is a positive integer.
List each nonnegative vertex of the arrangement of the hinge planes
and coordinate faces once, in primitive integral coordinates. This
includes the origin. A hinge with zero threshold is linear throughout
the octant and creates no extra cut. Write

$$
 G_i(x,d)=c_i d+\sum_\ell s_{i\ell}(q_\ell^\top x-h_\ell d)_+,\qquad
 u_j=(e_j,0).
$$

A vertex v is eligible for direction j when
$q_\ell^\top x\ge h_\ell d$ for **every** hinge with $q_{\ell j}>0$.
Denote that set by $V_j$. Use nonnegative variables $a_v$ for
vertices and $t_j$ for directions. Put

$$
 A_i=\sum_v a_v G_i(v)+\sum_{j=1}^3t_jG_i(u_j).
$$

Let $r=m+4$, let H be the largest absolute entry of G on the listed
vertices and directions, or one if larger, and put $B=r!H^r$.
Test the inequalities

$$
 \sum_v a_v\ge1,\qquad A_i\ge\mathbf1_{\{i\ {\rm strict}\}},
 \qquad t_j\le B\sum_{v\in V_j} a_v .
$$

**Why the directions need eligible mass.** Every cell is a pointed
polyhedron. Its recession cone consists of the nonnegative directions
zero on coordinates that could increase an inactive hinge. Indeed an
inactive row requires $q_\ell^\top w\le0$ on a recession direction w.
By nonnegativity this forces $w_j=0$ for every positive coefficient
of that row. Active inequalities impose no further restriction.
Thus the cone is generated by a subset of the coordinate directions.
All vertices of this cell are eligible for those directions.

Assign boundaries to a cell containing them. For a law with finite
first moments, replace each positive-mass part in a cell by its
conditional mean. This preserves all expected comparisons by
affinity on the closed cell. Decompose each such point into a convex
combination of the vertices of its cell and a nonnegative sum of
the allowed directions. In homogeneous notation this gives the
displayed $A_i$ with $\sum_v d_v a_v=1$. Any direction used has
positive total eligible vertex coefficient.

**Why the bound B works.** For existence only, fix the set J of
directions used in that decomposition and delete the other directions.
Replace the last three constraints by
$\sum_{v\in V_j}a_v\ge1$ for $j\in J$. A common positive rescaling
makes every required strict inequality, total coefficient and
positive eligible sum at least one. This auxiliary polyhedron is
nonempty and pointed. Add slack variables and take a basic feasible
solution. There are at most r constraints, all matrix and right-hand
side entries have magnitude at most H, and all are integral. By
Cramer's rule each basic variable is a quotient of determinants.
The denominator is a nonzero integer. Each numerator has magnitude
at most B by the determinant expansion. Thus $t_j\le B$ for each
j in J, so this solution satisfies the original displayed program.
The algorithm does not have to guess J.

**Recovering a finite model.** Given a solution, assign each positive
$t_j$ to one eligible v with $a_v>0$. At a positive-mass vertex use
one atom

$$
 z_v=\frac{a_vx_v+\sum_{j\ {\rm assigned\ to}\ v}t_je_j}{a_vd_v}
 \quad\hbox{with mass proportional to }a_vd_v.
$$

All hinges affected by the added directions are already active or at
equality. This realizes $A_i/\sum_v d_v a_v$ exactly. The number of
columns is at most the number of triples of planes plus three.
Vertex coordinates are minors of order at most three. The bit length
of B is $O(r\log(rH))$. Rational linear feasibility gives polynomial
bit complexity for the decision problem. A basic feasible solution
of the displayed program uses at most r positive vertex coefficients.
For any other fixed dimension d replace the triples by d-tuples and r
by $m+d+1$. The code specializes to dimension three.

**An edge case.** Require
$\mathbb E[(z-1)_+-z]\ge0$ and $\mathbb Ez>1$, with $z\ge0$.
The first test forces $z=0$ almost surely. An origin atom plus a
free direction would incorrectly pass the second test. Mass $2/n$
at n and the rest at zero approaches feasibility but never attains
it. The only eligible vertex for the positive direction is 1,
so the activation constraint prevents this error.

### Two implementations

[`finite_fit`](../algofoundry/decision_laws.py) enumerates all
vertices and uses an equivalent simplex normalization. The auxiliary
basic solution just exhibited has total mass in the variables
$\sum a+\sum t\le Q=rB$. Divide by that total, so the weights of
the columns sum to one, and require each right-hand side one to be
at least $1/Q$ instead. Scaling back by Q gives the converse.
The resulting inequalities are tested by a finite matrix game.

For strict decisions [`fit`](../algofoundry/decision_laws.py) usually
needs many fewer columns. Normalize each vertex or direction by its
coordinate sum. Start with the origin, the coordinate breakpoints and
nonzero direction columns. A matrix game chooses a distribution over
columns maximizing its worst expected comparison, and gives an
adversarial distribution over comparisons. A strictly positive value
suffices. Multiply each active homogeneous point by an increasing
common scale and replace every zero coordinate by one. All normalized
affine pieces are continuous in the four coordinates. Undo the
column normalization and weight each atom by its new final
coordinate, then normalize the law. For large enough scale all signs
remain strict. The implementation doubles until the rational tests
pass. No infinite coefficient is returned.

For a nonpositive value, evaluate the weighted combination of
comparisons chosen by the adversary. The direction columns rule out
positive growth at infinity. As in the three-case proof, intersect
only the planes of its negative terms with one another and with the
coordinate faces. On each cell the combination is convex. A positive
vertex permits another column and cannot have been in the solved
game. There are finitely many vertices. If the maximum over finite
vertices is strictly negative, the group is impossible even with
weak inequalities. At zero, the fast test reports a boundary case.
Use the complete test for exact tie feasibility. No boundary case
is needed to exclude the simpler rules in this three-case result.

Both functions use fraction-free simplex pivots with Bland's rule
and check the two payoff inequalities for every solved finite game.
The polynomial claim is about the **reduction** and the existence
of polynomial algorithms for rational linear programming. Simplex
pivot counts need not be polynomial.

### Relation to prior work

The [convex training formulation of Pilanci and Ergen](https://proceedings.mlr.press/v119/pilanci20a.html)
already uses hyperplane arrangements for two-layer rectifier networks.
[Peña, Vera and Zuluaga](https://optimization-online.org/wp-content/uploads/2006/07/1429.pdf)
use polyhedral cells for expectations of positive parts of linear
forms. Their Claim 4 discusses truncation, atomic distributions
and attainment. General [disjunctive formulations](https://juan-pablo-vielma.github.io/publications/Mixed-Integer-Linear-Programming-Formulation-Techniques.pdf)
also warn of closure issues for unbounded sets. The result here
specializes to nonnegative normals and common mixture coefficients.
The eligibility calculation gives just one extra column and one
activation inequality per coordinate. The empirical contribution
is a checkable separation between two ways of indexing decisions
in an actual learned search. We make no claim of priority for
convex training, piecewise-linear optimization or time-varying
policies in general.
