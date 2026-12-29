# How often should the model get its way?

A model trained to select a calibration chooses step 7 on an
[integer diffusion problem](boundary-signal.md). It is right on
this instrument. A compatible instrument with different hidden rows
can make that choice cost three unnecessary reads. The best
deterministic worst-case limit is two.

**Keep the recommendation two times out of three.** Choose step 19
the other third of the time. The worst expected shortfall is now two
reads. No policy meeting that limit can choose step 7 more often.
The draw happens once during design. There is still only one purchase.

[Try the slider](../demo/boundary/) ·
[Algorithm](../algofoundry/response_projection.py) ·
[Independent certificate checker](../verification/response_projection.py) ·
[All 22 policies](../results/response/projection.csv) ·
[Exact rational certificates](../results/response/projection.zlib)

## What the guarantee means

Fix the terminal row and the single-calibration compiler of the
[prospective experiment](response-plan.md). The instrument can have
any integer lower triangular response with diagonal one. It is fixed
before our private random choice. The comparator knows all row prices.
Regret is the number of extra site reads needed by the returned program
relative to the best program in this class. A regret limit bounds the
expectation over the single private draw for **each** possible instrument.
Individual draws can be worse. Observing the draw before choosing the
hidden rows would invalidate the guarantee.

The [price interval proof](response-regret.md) gives a free cost $F$,
independently attainable intervals $[L_i,U_i]$ after opening each live
row $i$, and three integers

$$
 g_i=F-L_i,\qquad d_i=F-U_i\in\{0,1\},\qquad a_i=U_i-L_i>0.
$$

These are the possible saving, guaranteed saving and uncertainty width.
A distribution $q$ on the live rows has worst expected regret

$$
 R(q)=\max_i(g_i-a_iq_i)-\sum_jd_jq_j .
$$

Let $p$ be any proposed policy. The problem is to minimize the total
variation distance $\tfrac12\sum_i|q_i-p_i|$ subject to $R(q)\le r$.
For a deterministic proposal at $i$, this distance is exactly the
probability of overriding it. For a random proposal it is the smallest
disagreement probability achievable by coupling the two laws. Match
their common mass on each row, then redistribute the unmatched part.

## The 20-step curve

The free cost is four and no row guarantees a saving. Potential savings
at times 7, 18 and 19 are 2, 2 and 3. All other live times have potential
saving one. For $1.5\le r\le3$ the optimal probabilities are

$$
 q_{19}=1-r/3,\quad q_{18}=\max(0,1-r/2),\quad
 q_7=1-q_{18}-q_{19}.
$$

The first two are mandatory minimum masses. Giving everything else
to step 7 makes it as likely as possible. A smaller limit than 1.5
would require more than unit mass across these three rows. In the
actual diffusion problem, only step 7 improves the four-read program
and saves two reads. Thus the same law also minimizes expected reads
on this particular problem. The example below gives the full tradeoff
at three settings.

| Worst expected extra reads | Step 7 | Step 18 | Step 19 | Expected reads on diffusion |
|---:|---:|---:|---:|---:|
| 1.5 | 1/4 | 1/4 | 1/2 | 3.5 |
| 2 | 2/3 | 0 | 1/3 | 8/3 |
| 3 | 1 | 0 | 0 | 2 |

## A solver for arbitrary proposed probabilities

**Proposition.** With $m>0$ live rows, a closest policy or a proof
of infeasibility can be obtained in $O(m)$ rational operations
and $O(m)$ space after the intervals are known. No trials are needed
to compute the change. There is a simple exact optimality certificate.

Split the rows into groups $G_k$ with $d_i=k$. Set $s=q(G_1)$ and
$S=p(G_1)$. Their required totals are $T_0(s)=1-s$ and $T_1(s)=s$.
Write $[x]_+=\max(x,0)$. At fixed $s$ the regret inequalities require

$$
 q_i\ge m_i(s)=[g_i-r-s]_+/a_i .
$$

The necessary and sufficient feasibility conditions are

$$
 \sum_{i\in G_k}m_i(s)\le T_k(s),\qquad k=0,1,
$$

with zero mass for an empty group and $0\le s\le1$. The feasible
values form an interval by convexity. All $g_i$ are integers, so
there is at most one distinct breakpoint of the lower bounds in
the open unit interval. Intersect the linear inequalities on the
one or two resulting segments. If no segment survives, no law meets
the requested regret limit.

Now set $\beta_i=g_i-r-a_ip_i$ and
$D_k(s)=\sum_{i\in G_k}[\beta_i-s]_+/a_i$.
The minimum change at this $s$ is

$$
 H(s)=\max(D_0(s),S-s)+\max(D_1(s),s-S).
$$

To see this, count increases of probability, whose total equals
variation distance. Within each group they must cover the mandatory
increases and any growth in that group's total. Start each coordinate
at $\max(p_i,m_i)$. If the group has excess mass, remove it from
coordinates above their mandatory minima. If it has a deficit,
distribute the remaining mass within the group. This attains both
lower bounds. The implementation removes excess in proportion to
the available slack. A deficit goes to the row with the largest original
probability, breaking ties by greater possible saving and later time.

The function $H$ is convex and nonincreasing through $S$. Beyond $S$
it remains nonincreasing up to the first crossing $c$ of
$s-S\ge D_1(s)$. At and after that crossing it equals $D_0(s)+s-S$.
A minimum of this last expression on the nonnegative line occurs
at a weighted threshold $h$. Choose $h\ge0$ with

$$
 \sum_{i\in G_0:\beta_i>h}1/a_i\le 1,\qquad
 \sum_{i\in G_0:\beta_i\ge h}1/a_i\ge1
 \quad\text{if }h>0 .
$$

The first inequality also applies at zero. These conditions are
exactly the signs of the right and left derivatives. Choose
$\max(c,h)$ clipped to the feasible interval. When the minimum
is flat either endpoint suffices.

### Finding both thresholds in linear time

For $h$ select the weighted upper quantile of weight one, using zero
if there is insufficient positive weight. For $c$ solve

$$
 c=S+\sum_{i\in G_1}[\beta_i-c]_+/a_i .
$$

At a median of the remaining breakpoints, test whether the left
side is smaller than the right. If so, the root is higher and every
breakpoint at or below the median can be discarded. Otherwise the
root is at or below the median. The terms at or above the median
are then linear at the root and can be folded into an accumulated
constant and slope. For the quantile, compare the target weight
with the weights above and at the median. Retain just the relevant
side with its adjusted target, or return the pivot on a crossing.

Each step keeps at most half the remaining entries. The code
selects a median in worst-case linear time by grouping in fives
and recursively selecting the median of their medians, following
[Blum, Floyd, Pratt, Rivest and Tarjan](https://people.csail.mit.edu/rivest/pubs/BFPRT73.pdf).
At least $3m/10-O(1)$ elements lie on each weak side of this pivot.
The geometric sum of the threshold passes is linear. Preparing the
intervals, fitting the proposal, drawing a sample and constructing an
independent certificate are separate. Exact fraction sizes and bit
complexity can grow.

## An independent certificate

Use any multipliers $\lambda_i\ge0$, with total $M$, and put
$v_i=Md_i+\lambda_i a_i$. For **every** feasible law $x$ the weighted
regret inequalities imply

$$
 \sum_i x_i v_i\ge\sum_i\lambda_i(g_i-r).
$$

Set $b=\max_i v_i-1$ and $w_i=\max(v_i,b)$. The values $w_i$ lie in
an interval of width at most one and only increase the left side.
Moving one unit of mass can increase the average of $w$ by at most one.
Consequently every feasible $x$ satisfies

$$
 \operatorname{TV}(x,p)
 \ \ge\ \sum_i\lambda_i(g_i-r)-\sum_i p_i w_i.
$$

The checker verifies nonnegativity, normalization, the actual regret
and exact equality with this lower bound. It can certify a solution
without knowing how it was optimized. Clipping matters when an
originally positive coordinate falls to zero. The first implementation
of the certificate generator incorrectly constrained payoffs at
unused coordinates. Additional tests found this error and a spurious
bound when $G_1$ was empty. Both were corrected before tabulation.

A witness can be found by linear programming duality. Here the
[witness generator](../verification/response_projection.py) searches
two dimensions. For a changed law with positive distance, impose
$\lambda_i=0$ on slack regret inequalities. Payoffs on increased
coordinates must be $b+1$. They are $b$ on decreased coordinates
still positive and at most $b$ on dropped coordinates. Unchanged
positive coordinates have payoff in $[b,b+1]$. An unchanged zero
needs only the upper bound. These are the equality conditions for
the preceding argument. For fixed $b$ and $b-M$ they bound each
$\lambda_i$ separately. Intersect these bounds with nonnegativity
and check that their sums bracket $M$. Split on the sign of $b-M$
to make the conditions linear. The saved multipliers are checked
directly, independently of this search.

## How much did the protection cost?

This **post hoc** analysis uses the complete exposed 256-case primary
panel. It changes no registered comparison. For each instrument set
$r$ to the best worst-case regret of a deterministic row choice.
A deterministic fallback keeps any original recommendation meeting
that bound. Otherwise it chooses a deterministic minimax row, breaking
ties by larger possible saving and then later time. The new rule
instead moves as little probability as possible at exactly that bound.

| Rule | Sum of worst expected gaps | Expected overrides | Expected reads on actual cases |
|:---|---:|---:|---:|
| Final model | 2,804 | 0 | 2,924 |
| Deterministic fallback | 2,737 | 67 | 2,965 |
| Closest randomized law | 2,737 | 7.693 | 2,927.790 |
| Always choose deterministic minimax | 2,737 | — | 3,035 |
| Always choose randomized minimax | 2,206.329 | — | 3,032.543 |

The read totals are exact expectations rounded for display. Each
instrument still receives at most one purchase. The worst gaps allow
a different adverse completion on each instrument. The nominal costs
are evaluated on the observed matrices. The final model's closest
law lost on ten cases and gained on three relative to the unmodified
model. The effect depended on family. On layers, deterministic fallback
spent 1,091 reads, beating the randomized rule's 1,105.466. On series
it spent 864 versus 815.693. Minimizing changes is useful when the
original recommendation is worth keeping. It does not minimize actual
cost for every instrument.

The same protection applies to all 22 policies. With it, the
paths-only fit still beats the final fit at 2,895.032 reads. The
shift rule spends 2,920.326. This finding gives no support to a
claim of cumulative learning. The budget is matched in purchases.
Computing a law and a proof incurs additional processing cost.

## Reproduce

```sh
sh tools/check-response-projection.sh
```

The [simulator](../bench/response_projection.py) computes 1,191 distinct
instrument and recommendation pairs across the 214 instruments with
a possible purchase. Six instruments have a row that guarantees a
saving. It forms policies from the intervals and proposals before
looking at observed prices. A separate [archive check](../verification/response_guarantees.py)
evaluates all 110 comparison rows including the family breakdown.
To verify the original table of candidate prices from scratch, run
[the primary checks](response-results.md) as well.

The archived zlib stream contains UTF-8 JSON. The first object holds
counts. Each entry in the following list contains the case ID, best
deterministic row and limit, minimax value, a pair of optimal game
laws and one entry per distinct proposed row. These last entries
contain the proposal, revised law and multipliers. Sparse vectors
are triples of row, numerator and denominator.

The broader goal relates to [randomized minimax regret](https://arxiv.org/abs/1401.7043)
and [algorithms that balance prediction quality against worst-case cost](https://papers.neurips.cc/paper_files/paper/2020/hash/5bd844f11fa520d54fa5edec06ea2507-Abstract.html).
Here we exploit an integer interval structure to minimize the
probability moved at a specified bound. The guarantee and the
projection algorithm were derived mathematically after the trial.
No claim of literature priority is made.
