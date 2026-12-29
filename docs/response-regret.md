# How much can one calibration tell us?

The [two-site program](boundary-signal.md) is optimal for an exact
boundary evolution. That result uses the evolution law. The search
policy sees only the terminal coefficients before it buys a row.
How much does that distinction matter?

Keep the terminal row for step 20. Consider two other instruments.
Both obey the same triangular contract as the [trained policy](../model/response.md).

* In the first, replace only row 19 by the first 20 entries of
  $-10B_{20}$ reduced modulo 17. Its last entry is one because
  $B_{20,19}=39$. Step 7 is unchanged. The policy sees exactly the
  same coefficients before and after its purchase. Its two-site
  program remains correct. Yet $10Y_{20}+Y_{19}$ now reduces to
  $10 Z_{20}$ modulo 17, which gives a **one-site** solution.
* In the second, also replace row 7 by $(1,0,0,0,0,0,0,1)$. Trying
  step 7 now leaves the original four reads in place. The one-site
  solution remains hidden at step 19.

Both instruments can realize every legal signal trajectory, by
triangular inversion. Neither is required to obey the physical
evolution. The gap of three reads is the worst possible here. A
randomized policy can cut the worst expected gap to exactly **1.5**.

[Solver](../algofoundry/response_regret.py) ·
[Tests with direct enumeration](../tests/test_response_regret.py)

```sh
python3 -B -m algofoundry.response_regret
python3 -B -m unittest discover -s tests -p 'test_response_regret.py' -v
```

This analysis was developed after sealing the [transfer protocol](response-plan.md).
It makes no changes to the registered scores or decision criteria.

## Every hidden price interval is exact

Use the same class of programs. The free cost $F$ is the best read
count using the terminal row alone or mixing it with the known row
at time zero. As in the scored panel, this row is supplied for free.
The original development function `response_search.search` counts a
request for it as a purchase. At cap 11 with terminal row $(19,1)$,
that function needs two reads on a zero budget. The free convention
gives one read since $4\cdot19+1=77$ is divisible by 11.

A purchase reveals a whole earlier coefficient row.
Return the cheapest program known so far. Every mixed program uses a
purchased or known row. Its price is the number of nonzero weights
after reduction. All rows have diagonal one and arbitrary integer
prefixes. We assume no relation between different prefixes.

For time $t>0$ and an allowed prime $p$, let $l_{pt}$ be the number
of nonzero terminal entries after $t$ modulo $p$, plus one if no
admissible scale $u$ cancels the entry at $t$. The test for a scale
is that both $u$ and $2u$ have distance greater than two from the
nearest multiple of $p$. The mixed filter is $uB_n+B_t$ modulo $p$.
Let $L_t=\min_p l_{pt}$. Keep just **live** times, those with $L_t<F$.

**Exact range.** For each live time the possible costs of the returned
program are all integers in

$$
 [L_t,U_t],\qquad U_t=\min(F,L_t+t).
$$

Every combination of such costs across times is attainable. Moreover
$F-1\le U_t\le F$.

The lower bound counts positions that must survive. A prime attaining
it can have at most $t$ more entries in the prefix. To realize cost
$L_t+h$, force the first $h$ prefix entries to remain nonzero for
every admissible scale, separately for each prime. Set the earlier
entry to zero if the terminal entry is nonzero and to one otherwise.
For the remaining prefix set the earlier entry to $-uB_{ni}$ with
a legal scale achieving $l_{pt}$. This gives exactly $l_{pt}+h$
at that prime. The Chinese remainder theorem combines the prescriptions
into ordinary integer entries. Each row can be constructed independently.
Finally the support of the exact terminal row modulo each candidate
prime is at least $F$ and at most $l_{pt}+t+1$. This proves the last
inequality. Row zero has no unknown prefix, explaining why the same
lower bound directly gives its price.

For example, the terminal row $(1,19,1,1)$ and cap 11 give $F=4$.
Times 1 and 2 both have lower bound 2. Their upper bounds are 3 and 4.
Even an adversary cannot make the first time cost four reads.

## Why feedback cannot improve the worst case

Fix a budget $b$ of purchases. The adversary sees the policy and
chooses the instrument **before** any private randomness is drawn.
Regret is the returned price minus the optimum using all earlier rows.
A zero budget gives the free cost. If there are no live rows the
regret is zero. Extra observations can always be ignored.

Choose a random set $S$ of at most $b$ live times in advance. Put
$U(S)=\min(\{F\}\cup\{U_i:i\in S\})$ and let $[x]_+=\max(x,0)$.
Its worst expected regret is

$$
 \max_j\;\mathbb E\left[\mathbf{1}_{j\notin S}[U(S)-L_j]_+\right].
$$

In any fixed completion choose an optimal time $j$. Observing it
removes all regret. Otherwise the displayed quantity inside the
expectation bounds the gap. If the free prior is optimal the gap is
zero. In the opposite direction, fix one completion with all prices
at their upper ends. For each $j$ change only row $j$ to its lower
end. Every set missing $j$ incurs at least the corresponding term.
This proves equality.

Now run any **adaptive** policy on the same all-upper completion and
let $S$ be its random set of purchases. Couple its private randomness
on the completion changing only $j$. Whenever $S$ misses $j$, every
coefficient observed by the policy is identical in the two runs.
The same lower bound therefore holds for the adaptive policy.
Sampling its all-upper set in advance achieves that bound or better.
Consequently adaptivity cannot reduce minimax regret in this model.
It can still help on a structured distribution or reduce the number
of purchases needed for a certificate.

## An exact one-purchase algorithm

Write $g_i=F-L_i$ for potential savings, $d_i=F-U_i$ for guaranteed
savings and $a_i=g_i-d_i=U_i-L_i$. Each $d_i$ is zero or one. The
width $a_i$ is positive since $i>0$ and $L_i<F$. For a distribution
$q$ on the live rows the preceding expression simplifies to

$$
 R(q)=\max_j(g_j-a_jq_j)-\sum_i d_i q_i .
$$

Indeed $U_i-L_j=g_j-d_i\ge0$ whenever $i\ne j$. For one purchase,
fix an upper bound $z$ on every $g_j-a_jq_j$. Feasibility requires
and suffices that the mandatory masses
$m_j(z)=[g_j-z]_+/a_j$ sum to at most one. Sort by decreasing $g$.
The smallest feasible $z_0$ is the maximum, over nonempty prefixes $P$,
of

$$
 \frac{\sum_{j\in P}g_j/a_j-1}{\sum_{j\in P}1/a_j}.
$$

This follows because the positive summands in the mass constraint
form a prefix. If all guarantees vanish, $z_0$ is the answer.
Otherwise put all leftover mass on any row with $d_i=1$. Minimize

$$
 z-1+\sum_{j:d_j=0}m_j(z),\qquad z\ge z_0 .
$$

The slope as $z$ decreases from above all gains starts at one and
drops by $1/a_j$ at each ordinary row's gain. Stop at the first gain
where that cumulative drop reaches one, or at $z_0$ if reached first.

### How to verify optimality without trusting the optimization

The adversary mixes the single-row changes described above with
probabilities $y_j$. Any policy then incurs expected regret at least

$$
 \sum_j g_jy_j-\max_i(d_i+a_i y_i).
$$

For a cap $v\ge\max_i d_i$ on this maximum, fill mass from the largest
gain down, with capacities $(v-d_i)/a_i$. This is optimal at fixed cap
by exchange. Between changes of the last filled row the resulting
bound is affine. It suffices to test the feasible endpoint
$v=\max_i d_i$ when available and every admissible prefix breakpoint

$$
 v=\frac{1+\sum_{i\in P}d_i/a_i}{\sum_{i\in P}1/a_i}.
$$

At a prefix breakpoint every row of the prefix is full. Both scans
take linear time after sorting with exact rational arithmetic. These
are operation counts. Rational numerators and denominators can grow.
The checker verifies both distributions and exact equality of the
upper and lower values. The one-purchase finite game also gives
equality by minimax duality.

For the step-20 terminal row the solver returns the following masses.
Other times receive zero. The price on the actual boundary instrument
includes the four-read fallback.

| Time | Possible price | Actual price | Policy probability | Probability of changing that row |
|---:|---:|---:|---:|---:|
| 7 | 2 to 4 | 2 | 1/4 | 3/8 |
| 18 | 2 to 4 | 4 | 1/4 | 3/8 |
| 19 | 1 to 4 | 4 | 1/2 | 1/4 |

The learned rule wins on the actual evolution with two reads versus
3.5 in expectation. Its worst regret is three. Every deterministic
choice has worst regret at least two, attained by time 19. The
randomized value is 1.5. These numbers measure **different** objectives.

## Scope and prior work

The game belongs to a long line of work on
[randomized minimax regret](https://arxiv.org/abs/1401.7043) and
[choosing a set of solutions before costs are known](https://ideas.repec.org/a/spr/mathme/v92y2020i2d10.1007_s00186-020-00712-y.html).
Related models study the number of [query rounds for exact answers](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.STACS.2021.27)
and the [expected cost of approximate minimization](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ICALP.2025.8)
under known independent distributions. Here the interval structure
is derived from actual integer programs. A hidden row may change
arbitrarily while all other observations stay identical. The proof
depends on that property, which can fail for a known physical process.
No priority claim is made for the underlying decision game.
