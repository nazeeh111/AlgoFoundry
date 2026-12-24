# Which examples matter when thousands of weights tie?

Fix a set of candidate policies. Each gets one attempt and one retry.
On case $i$ let $d_i(p)\in\{0,1,2\}$ count failed attempts, stopping
on success. Write $D(p)=\sum_i d_i(p)$ and $L=\min_p D(p)$. For $n$
examples let

$$
  m_i=\min_p [D(p)-d_i(p)],\qquad
  \Delta_i=L-m_i,\qquad G=\sum_i\Delta_i-L.
$$

The [deletion algorithm](trace-fit.md) computes every $m_i$ and the
distribution of $d_i$ over every minimizing weight pair for each
deletion. The following identities explain what can be inferred from
those numbers. They are deterministic and need no independence or
probability assumptions. The identity for the total gap applies to
any additive loss with attained minima.

### Some sensitivity is inevitable

For a full minimizer $p$, the gap by which it misses the new optimum
after removing $i$ is

$$
  g_i(p) = D(p)-d_i(p)-m_i = \Delta_i-d_i(p) \ge 0 .
$$

**Every full minimizer has the same sum of gaps $G$.** Sum the
display and use $D(p)=L$. Thus $G=0$ exactly when every full optimizer
remains optimal after every deletion. If $G>0$, no tie-breaking rule
can preserve optimality after all of them. The lexicographic optimizer
can still change upon deletion with zero gap. An additional weight
pair can join a tie ahead of it.

For any choice of optimal refits $p_{-i}$, the true omitted-case loss
is $d_i(p_{-i})=\Delta_i+D(p_{-i})-L$. Therefore

$$
  \sum_i d_i(p_{-i})-L
   = G+\sum_i [D(p_{-i})-L].
$$

Both terms on the right are nonnegative. The second is the total cost
of leaving the full set of minimizers. Reporting the best possible
omitted score requires hindsight. The procedure also reports the
actual deterministic choice and the uniform-weight mean among ties.

### How often can an optimizer lose?

Here $0\le\Delta_i\le2$. Let $J=\{i:\Delta_i=2\}$ and let $F_J(p)$
be the number of initial failures on $J$. The number $K(p)$ of
deletions making $p$ strictly suboptimal satisfies

$$
  K(p)=G-|J|+F_J(p).
$$

Indeed $g_i$ is zero, one or two. The gap is two precisely for $i$
in $J$ with $d_i(p)=0$. Each such instance contributes one more to the
sum of gaps than to $K(p)$. It follows that
$\lceil G/2\rceil\le K(p)\le G$. If a single attempt is allowed, the
loss is binary and $K(p)=G$ exactly.

A [single sweep](../algofoundry/influence.py) with primary field $D$
and secondary field $F_J$ returns the minimum, maximum and uniform
mean of $K$ over all full minimizers. The secondary field uses just
the first-failure strips on $J$. As long as the optimal runs are
settled, these summaries are exact even when many other paths have
never been tested.

### Where the argument stops

The candidate set and each case's score as a function of the
weights must stay fixed when a loss is removed. In a learner that
proposes new directions from its own failures, a different example
stream can change those directions. In that setting the identities
still apply to a fixed final pair of directions. To find out what
happens to the **complete learning procedure**, one must also examine
what it learns from the altered history.
