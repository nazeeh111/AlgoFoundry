# Which experiments would change the best attainable cost?

In the [coding test](air-results.md), an agent that simulated 10,601
hypothetical failures needed 67 fewer real trials than the frozen
priority model. We can predict the **exact change in optimum cost**
under any one additional rejection by counting only two levels of
the current objective. We can also score how widely the decision is
shared among the current optimizers. This is an input to further
learning. It does not give the complete replacement program.

[Reference selector](../algofoundry/committee.py) ·
[Exhaustive small tests](../tests/test_committee.py) ·
[What the query can reveal](trial-certificates.md)

## Count the possible replacements

A policy selects two ordered tests on each row. A test ID belongs
to just that row. Let $D$ denote the disclosed failures. We price
every policy $h$ optimistically, with all other results treated as
successes. Write its cost as $L_D(h)$, the total number of failures
through the first success or exhaustion on each row. Write
$m=\min_h L_D(h)$. An as yet unbought test $x$ can raise a given
policy's cost by zero, one or two units. Call this increase $d_x(h)$.

In each row the current offer is the first test if it is outside
$D$, the second if only the first is in $D$, and absent if both
are in $D$. An offer can be the same already bought success as in
another fit. The selector removes exactly those successes before
paying for anything. The following counts use the potential offers
before that removal.

* $V$ and $W$ count policies costing $m$ and $m+1$.
* $A_x$ and $B_x$ count policies at those respective levels offering $x$.
* $T_x$ counts policies at the minimum offering $x$ first with
  their second test already in $D$.

**Proposition.** For every unbought test $x$,

$$
 \min_h L_{D\cup\{x\}}(h)-m =
 [A_x=V]+[T_x=V\ \text{and}\ B_x=W].
$$

*Proof.* A policy's contribution increases precisely when it offers
$x$. It increases by two precisely when the offer is first and the
second is an already known failure. The old minimum is still
attainable exactly when at least one minimizing policy escapes the
increase. If none does, the only ways to attain $m+1$ are a
minimizer increasing by one or an old $m+1$ policy escaping any
increase. No higher level can improve. An old minimizer always
remains within two units. This proves the formula, including $W=0$.

The equality tests refer to integer counts. Rounded shares need
never decide whether an intervention is forced. An optimizer can
change even if the minimum cost stays fixed. A model using these
counts can therefore behave differently from the agent that examines
the changed programs.

## Compute the counts without enumerating pairs of actions

Collapse actions that return the same vector of ordered pairs on
the whole batch. Keep the earliest parameter in the declared order.
Give one vote to every constant action and one to every triple of
a legal cut and actions for its left and right side. Distinct triples
can induce identical behavior. This is an explicit choice of measure.
It affects the shares. Positive multiplicities do not affect either
test of unanimity.

For a cut $c$ and side $S$, let $L_{c,S}(a)$ be the contribution
of action $a$ on that side. A left action contributes exactly as
many copies at level $z$ as there are right actions costing
$z-L_{c,\mathrm{left}}(a)$. The symmetric formula applies on the
right. Thus we can count occurrences of every offer by summing
over individual actions at $z=m,m+1$. Each side needs only its
own minimum and the multiplicity one step above it. For $n$ rows,
$u$ cuts and $a$ actions, dense arrays take $O(n(u+1)a)$ work
and $O((n+u+1)a)$ cells. There is no loop over the $a^2$ pairs.
The number of possible failure subsets visited by training can
still be exponential.

The feature vector contains the 16 earlier incidence features and
ten new measurements. These include $A_x/V$, $(A_x+B_x)/(V+W)$,
the two exact equality flags, retry and two-unit shares, which
position is currently being priced, and two symmetric disagreement
scores. Fractions are floored in ten-thousandths. The policy score
is a sum of integer multiples of single entries or products, with
each product divided by 10,000 and rounded down. A constant first
entry of 10,000 lets one representation express both kinds of term.

## Check the proposition

Run `python3 -m unittest -v tests.test_committee` from the repository
root with the verification dependencies installed. The enumeration
visits every subset of nine possible failures and constructs all
constant and split programs explicitly. Each offered test is also
checked by an ordinary refit after adding just that failure. The
fixtures realize all three possible changes. Another test checks
the older priority loop and the exact stopping decision, including
single-row schedules with no legal cut.

The counts use no undisclosed outcome. They weight programs by how
they use a pending proposal. This differs from predicting the
proposal's outcome from a committee of classifiers. The wider
ideas of [query by committee](https://cris.huji.ac.il/en/publications/query-by-committee/)
and [differential inference](https://arxiv.org/abs/1301.3847) predate
this construction. Any benefit of changing the learned priorities
requires its own comparison on new inputs.
