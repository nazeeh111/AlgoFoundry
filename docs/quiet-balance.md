# What does one vote teach a greedy solver?

The search starts with 75 possible sets of requirements. After
one particular rejection, reply 280, it has 20 left. At this second
decision the untrained solver tries to cut the count to at most 12.
The trained move can leave 13. Accepting a larger immediate remainder
saves a call in the worst case because the remaining problems are
easier to separate.

The [model](../model/quiet-balance.md) learns how to distribute
150 votes among 75 explanations. Shifting one vote is the **smallest
possible change** to the uniform distribution that can reduce the
worst case from eight proposals to seven. The improvement holds for
all allowed instrument sizes. It is possible to lose four calls on
a particular instrument.

[Training](../bench/balance_fit.py) ·
[Weights](../model/quiet-balance.json) ·
[Proof checker](../verification/quiet_balance.py) ·
[All real weights at the threshold](../verification/balance_face.py) ·
[Arithmetic classification](../verification/balance_sources.py)

This is an exploratory follow-up to the [paper](../paper/seven/).
The earlier experiment failed its superiority criterion. We developed
the learning rule after examining that result and the game. The new
proofs concern worst cases, including instruments built to expose
greedy mistakes. They supply no prospective win.

## The problem and the algorithm

Use the [same signal model and oracle](quiet-game.md). One marked
event and at least three other labeled events go to separate or
shared sites. There are at least as many sites as events. Each site
can emit any symbol allowed for its subset, independently given
the routing. Empty sites emit quiet. Each nonempty subset has some
nonquiet reading no other subset can emit. The instrument must always
permit finding the mark. All of this is promised to the solver.

A binary profile records whether a symbol has a possible marked
or unmarked cause of size one, two or three, in that order by size.
A program proposes six coefficients. To pass, it must strictly
rank the marked site above each nonquiet rival on every pair with
at most four events in total. The program library is the 14,896
primitive integer vectors in $[-2,2]^6$. Each paid test returns
acceptance or one failed profile difference. Acceptance counts.
Proving the library infeasible is also a valid stop.

Six mandatory comparisons reduce the action set to 644. The
[envelope construction](quiet-game.md) associates to each candidate
a set of comparisons that might occur if it were correct. There
are 75 maximal sets $F_j$. Every feasible instrument has **all** its
requirements in at least one such set. We keep the envelopes that
contain all earlier replies. At a rejection $d$, the current set
$S$ becomes $S\cap V_d$, where $V_d=\{j:d\in F_j\}$. An empty set
proves infeasibility.

For a positive distribution $p$ on envelopes, the risk of a proposal
$w$ is the largest remaining mass after a possible rejection,

$$
R_p(w,S)=\max_{d:\,w\cdot d\le0}p(S\cap V_d).
$$

Take an empty maximum as zero. Choose the least risk, breaking
ties by program order. A program that represents an envelope in
$S$ must strictly reduce the remaining mass on any rejection.
Thus the greedy rule also reduces it and cannot stall.

A **program ID** is the zero-based rank in the full library by
increasing sum of absolute values, then lexicographically by
$(-a,b,-c,d,-e,f)$ for vector $(a,b,c,d,e,f)$. An **envelope index**
is the position from 0 through 74 after sorting maximal sets by
their earliest generating program. A **reply code** is the base-three
integer formed by adding one to each entry of a difference, first
coordinate most significant. These are separate number systems.

## Why uniform greed costs eight

The unique first minimizer is program 14512 with worst remainder
30. Every other program leaves at least 32 in its worst case.
Reply 280 leaves 20. Now the unique minimizing program is 11312.
If it receives reply 579, a verifier can force five more rejections
on **actual instruments**, even against an unrestricted continuation.
This forces eight paid proposals. It rules out every tie rule for
uniform greed, since the first two moves are forced.

[The lower certificate](../results/routed/balance-proof.zlib)
uses 35 feasible four-event instruments, 101 internal nodes and 212
paths after the specified prefix. Each edge is a rejection present
at all descendant leaves. At every branch no remaining candidate
satisfies all its replies. If the solver repeats an earlier error,
the verifier returns the earliest failed reply and stays at the
node. A proposal outside the 644 can be rejected on a mandatory
private comparison shared by every instrument. Complete the list
of distinct replies to a total order on any remaining leaf. This
single order reproduces the whole interaction. The private-symbol
extension to larger sizes is the same as in the paper.

For the opposite direction, try every possible greedy minimizer
at every reachable state and every possible failure with nonempty
support. The recursion reaches 1,132 states and has depth eight.
The simplicity tie rule alone reaches 874. A rejection outside
the supported comparisons ends the search immediately.

## The exact threshold

The total variation distance between distributions $p,u$ is
$\frac12\sum_j |p_j-u_j|$. Equivalently it is the largest change
in mass of any subset. Write $u$ for uniform. Every proposal's
risk can change by at most this distance, since it is a maximum
of such masses. A gap of $1/75$ therefore cannot close at distance
less than $1/150$. The first two forced moves above persist at
every smaller distance along this branch. At exactly $1/150$ the first
move still cannot change.

For the second move, these are all the candidates with uniform
worst remainder at most 13. Only one alternative precedes 11312.

| Program | Vector or role | Worst remainder |
|:---|:---|---:|
| 8444 | $(2,-2,1,-2,1,0)$ | 13 |
| 11312 | $(2,-2,2,-2,1,0)$ | 12 |
| 11317 | Later in the tie order | 13 |
| 11953 | Later in the tie order | 13 |
| 13552 | Later in the tie order | 13 |

The maximizing children of 11312 and 8444 are unique as sets.
Write $X=V_{280}\cap V_{579}$ and $Y=V_{280}\cap V_{316}$ for these
sets of sizes 12 and 13 respectively. The next largest children
of either have size at most ten. In units of $1/150$, closing the
gap requires both moving one unit into $X$ and taking one out
of $Y$. Every gain must lie in $X\setminus Y$, every loss in
$Y\setminus X$.

| Support | Envelope indices |
|:---|:---|
| Gains | 2, 5, 6, 16, 27, 40 |
| Losses | 10, 17, 20, 26, 28, 32, 53 |

Start with two votes each. Distribute a total of one vote among
the gains and subtract a total of one vote from the losses. Both
moves now have worst mass 25 and the earlier program 8444 wins.

### Which mixtures work?

Let $b_i$ be the amount removed from index $i$ in votes. These
nonnegative quantities sum to one. All real distributions at the
threshold that attain seven calls have the supports just given
and satisfy at least one of the following inequalities,

$$
b_{20}\ge b_{28}+b_{53}
\qquad\text{or}\qquad
b_{32}\ge b_{10}+b_{53}.
$$

These conditions are also sufficient. The proportions on the gain
side do not matter. Thus **36 of the 5,550 directed one-vote moves**
work. There are six possible recipients, and any of six donors other
than 53. The [finite results](../results/routed/balance.json) also
verify those 42 pairs directly, including all six failures.

**Proof of the continuous statement.** On this product of two
simplices each child mass is an affine function. If a child contains
$r$ envelopes its mass lies in $[2r-1,2r+1]$. Only a program's
largest children by count can affect its maximum. Keep their terms,
dropping terms dominated everywhere by another term of that same
program. To discard a later program it suffices that an earlier one
has each of its remaining terms bounded above by some term of
the later program everywhere. A later program can eliminate an earlier
one by the analogous strict comparison. Each term comparison is
affine and can be checked at the 42 vertices. Checking only the
winning programs at vertices would be insufficient.

The [continuous checker](../verification/balance_face.py) applies
these sufficient elimination tests and then allows any remaining
choice at each step. This overestimates the depth because choices
at different nodes may need incompatible priors. Fix the forced
second action after 280 as above. All allowed paths now fit in
eight calls. All fit in seven if we choose 8432 at the nine-envelope
state $V_{401}\cap V_{316}$. This latter bound checks 980 states.
At that state the only possible minimizers and their exact risks are

$$
\begin{aligned}
8432 &: 10-\min(b_{20}+b_{32},\,b_{28}+b_{32}+b_{53}),\\
11316 &: 10-\min(b_{10}+b_{20}+b_{53},\,b_{28}+b_{32}+b_{53}).
\end{aligned}
$$

Program 8432 wins ties. The two inequalities above are precisely
the condition for it to be chosen.

When both fail, the verifier can force replies 401, 316, 388, 247.
The second proposal can be either 8548 or 14513 and both fail
316. The third must be 11316, the fourth 5249. The four remaining
envelopes have indices 10, 28, 32, 53. On every nonempty subset
of these four the only possible moves are its own representatives.
For each possible last survivor there is a [real instrument](../results/routed/balance-face.json)
supporting that prefix and a reply that removes just each of the
other three representatives. Return such a reply for each proposal.
Equivalently simulate the deterministic choices with singleton
deletions, then take the instrument for the last survivor and order
its replies accordingly. Seven rejections force an eighth call.
The full lower bound of seven for unrestricted policies comes from
the [original game](quiet-game.md).

Two consequences illustrate how sharp this boundary is.

* Transfer one vote to 16 from either 10 or 28. Both choices work.
  **Every strict mixture fails** because both right sides become
  positive while both left sides are zero.
* With independent uniform simplex measures on the two supports,
  the relative volume of the successful region is $5/12$. Normalize
  seven independent unit exponentials to generate the donor simplex.
  The common scale cancels. Each of the two events has probability
  $(1/2)^2=1/4$ and their intersection has probability
  $(1/2)^2(1/3)=1/12$ by conditioning on the three right-side
  variables. The union has measure $1/4+1/4-1/12$. This is relative
  volume on the product, not a probability over physical sensors.

## The earlier example can reject the eventual winner

The [fitter](../bench/balance_fit.py) learns on two blocks of the
signed arithmetic course. Every success increments a counter for
the corresponding representative. Give one extra vote to the
best late solver. Among the other solvers, find those with the
most early successes. Take one vote from the best late performer
among these challengers. Break ties by simplicity.

| Envelope | Program | Earlier hits of 28 | Later hits of 226 |
|---:|---:|---:|---:|
| 16 | 8444 | 25 | 214 |
| 39 | 11344 | 23 | 208 |
| 67 | 14512 | 21 | 208 |
| 64 | 13648 | 21 | 205 |
| 26 | 11312 | 28 | 202 |

The released model transfers from 26 to 16, attaining seven.
Without early evidence it transfers from 39 to 16, costing eight.
Taking the top two by pooled counts also picks 16 and 39.
This compares specific rules. A counter split by block can recover
the trained choice from stored data later.

Consider **every subset** of the 28 early training examples,
including the empty subset. Index 26 remains perfect. A single
example on which 39 fails also eliminates its two higher-ranked
alternatives ahead of 26 in the late ordering. Here are exactly
the five such examples in the course,

$$
 (2,1,4),\ (2,4,1),\ (3,1,1),\ (4,2,3),\ (4,3,2).
$$

Any one suffices, with no other requirement. In their absence 39
wins the challenger comparison. Thus $2^{28}-2^{23}=260{,}046{,}848$
subsets recover seven. The effect of earlier experience here can
be stored in **one bit**. The example $(3,1,1)$ even rejects the
eventual winner 8444. Its role is to identify a rival.

The [arithmetic census](quiet-sources.md) extends this result
to arbitrary positive real magnitudes and gives a four-comparison
certificate for the learned recipient.

## An exact downside

On feasible tasks, if the earlier and later models face the same
fixed priority order, including the learned challenger can cost
or save at most **four** calls. Both extremes occur. These are
comparisons between the late-only and two-block greedy policies.

They start identically. If one solves on its first call so does
the other. When one solves on call two, every rejection of the
other must be passed by that winning program. The checker keeps
only these possible rejections after the common reply and finds
a maximum of six submissions for either remaining search, counting
the first call. The only other possible gap above four is eight
against three. Over all 142 maximal late-only paths of length
eight in the relaxation, any possible second rejection of the
two-block solver has to occupy a common envelope with those seven
replies and be passed by the eighth program. On every such branch
the third program fails at least one of the seven replies. This
excludes a three-call solution.

[Actual paired searches](../results/routed/balance-use.json) give
two versus six submissions on witness 13 and seven versus three
on witness 61, using zero-based book indices in the original
lower certificate. All four accepted programs are executed on
every legal four-site history of the corresponding instrument.

On the 212 paths of the new lower certificate the two-block model
takes 1,016 submissions and the late-only control 1,211. The
paths share books and deliberately attack the uniform strategy.
On the 42 already exposed primary tasks both total **64** and
only one proposal sequence changes. All four variants, including
uniform and pooled, use 192 calls across the 128 exposed instruments
and pass the 561 deployment arrays. A smaller worst case gives
no automatic improvement on typical inputs.

## Context and reproduction

Balancing remaining possibilities is related to
[generalized binary search](https://arxiv.org/abs/0910.4397).
Here one proposal can trigger several truthful failures and a
candidate can satisfy many specifications. Overlapping good
answers also occur in [active learning for decision making](https://arxiv.org/abs/1402.5886).
[Prior misspecification](https://arxiv.org/abs/1603.09050) concerns
how a changed prior affects active learning guarantees. We optimize
the exact worst-case stopping depth of a fixed synthesis rule.
The weights are engineering choices and learned statistics. They
do not estimate a true distribution over the envelopes.

From the project root, use Python 3.12 and the standard library.

```sh
sh tools/check-quiet-balance.sh
```

This reconstructs the source updates, both universal proposal
certificates, the new obstruction, all 42 possible boundary
vertices, continuous inequalities, arithmetic classification,
paired extremes and actual deployment decisions. No test data
are used by the fitter or the deployed solver.
