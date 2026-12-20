# The exact largest experiment at a given rank

**Question.** Two additive forest scores have marked connection rank at
most $m+2$. If they disagree, how large a tree might we have to ask
about? The test is an ordinary scalar evaluation on a single finite
unrooted tree. The number of tests needed to find the right tree is a
different problem.

Use the [marked semantics and quotient algebra](connections.md). In
particular $F$ is invariant under isomorphism, has real values and sums
over components. The only information on a marked edge is a request for
a finite difference with respect to its deletion.

**Theorem.** For $m\ge1$, put
$$
L_0=0,\qquad L_m=\max_{1\le j\le m}j(1+L_{m-j}),\qquad
D_m=\max_{1\le j\le m}(2j+1)(1+L_{m-j}).
$$

The exact worst-case order of a smallest distinguishing tree is
$D_m+1$. The first six orders are 4, 7, 11, 16, 26 and 36. Marked
queries cannot reduce the maximum necessary order. The growth rate is
$\Theta(3^{m/3})$. No sign, positivity, bounded-degree or nondegeneracy
assumptions on the teacher are required. Rank zero gives only the zero
score. A nonzero score has rank at least two. For a promise of rank at
most two the sharp order is two.

## 1. From differences to a smaller algebra

For a tree $T$ containing an edge let $C(T)=J(T,E(T))$. Subset
inversion and additivity give
$$
F(T)=a|V(T)|+\sum_{\varnothing\ne S\subseteq E(T),\,S\text{ connected}} C(S).
$$
Here $a$ is the one-vertex score and $C(S)$ uses just the endpoints
of $S$. To see this, expand the function of retained edge sets into
multilinear coefficients. Its coefficient on $S$ is the alternating
sum of the values on subsets of $S$. A term on a disconnected set
of edges vanishes because an edge outside each contributing component
cancels it. The coefficient on a connected edge set is the displayed
full difference. Thus a smallest tree with different ordinary answers
is also a smallest tree with different coefficients, and conversely.
The same expansion gives every mixed difference by retaining the
monomials that contain all the marks.

Remove the two orthogonal-complement directions as in
[the gluing calculation](connections.md). More explicitly, the unit $e$
and detached score $c$ span a nondegenerate plane. Let $W$ be its
orthogonal complement, with nonsingular symmetric pairing $B$.
Its dimension is at most $m$. Use the zero space for the zero score.
Write $h\in W$ for the residual of the one-edge extension and put
$b=F(P_2)-2a$. For $x,y\in W$ the full product and ordinary extension
are
$$
xy=B(x,y)c+x*y,\qquad Ux=B(h,x)c+Xx.
$$
Here $*$ is a commutative associative product with invariant pairing,
meaning $B(x*y,z)=B(x,y*z)$, and $X$ is self-adjoint. Indeed the
discarded $c$ parts annihilate $W$, and associativity and symmetry
descend from the full algebra. The other identities are
$$
Ue=e+(a+b)c+h,\quad Uc=c,\quad
Me=bc+h,\quad Mc=0,\quad Mx=Ux.
$$

Conversely any such $W,B,h,*,X$ and $a,b$ define a valid rank at most
$\dim W+2$ score. Adjoin $e,c$ with $e$ a unit, $c^2=cW=0$,
$\lambda(e)=a,\lambda(c)=1,\lambda(W)=0$. Invariance proves
associativity on $W$ for the lifted product. The identities make $U$
and $M$ self-adjoint in the form $\lambda(xy)$. They obey the difference
identity, and therefore evaluate the intended unrooted score and all
its marked differences. This statement requires no reachability or
minimality of the particular realization.

The coefficient of a single edge is $b$. For a larger tree root at any
internal vertex. A leaf branch sends $h$. An internal branch multiplies
its child messages using $*$ and then applies $X$. At the chosen root,
split the incident branches into two nonempty groups and pair their two
products under $B$. This computes $C$ because all edges use $M$.
Discarding a $c$ part before the final pairing cannot affect it. The
answer is invariant under every choice of split or internal root.

A **word** is a nonempty product of branches. A branch is $h$ of
weight one or $Xw$ of weight $1+|w|$ for a word $w$. Product weights
add. Every word describes a rooted tree whose weight is its number
of edges. Every pair of words therefore gives an observable scalar at
their combined weight. Words span $W$ in the quotient. Indeed their
span contains $h$ and is closed under multiplication and $X$. Together
with $e,c$ it contains all reachable marked trees.

## 2. A basis with bounded weights

Call a word essential if its vector is outside the span of words of
strictly smaller weight. This condition allows dependence on other
words of equal weight. A subword of an essential word is essential
because substitution is linear in each separate occurrence. For an
essential word of weight $s$ let $i$ be the dimension of the span of
words of weight at most $s$.

**Lemma.** $s\le L_i$.

Write the word as a product of $j$ branches and order them with a
heaviest one first, of weight $w$. The $j$ successive nonempty prefix
products are essential, with strictly increasing weights at least $w$.
Thus words of weight below $w$ span at most $i-j$ dimensions. If
$w>1$, the first branch is $Xv$ with $v$ essential of weight $w-1$.
Induction on $i$ gives $w\le1+L_{i-j}$. For $w=1$ this inequality is
automatic. Consequently $s\le jw\le L_i$. The recurrence makes
$L_i$ strictly increasing by taking $j=1$. This proves the lemma and
shows that the words of weight at most $L_m$ span each residual space.

## 3. A smallest disagreement

Suppose the two teachers first differ at a tree with $N>D_m$ edges.
They agree on the one-vertex and one-edge parameters. Since $D_m>2L_m$,
the Gram matrices on all words of weight at most $L_m$ agree.
Those words span both spaces. Nondegeneracy means that a relation
among these vectors holds exactly when it pairs to zero with every
spanning vector. Thus there is one isometry taking the vectors of
each short word in one space to their namesakes in the other. Positive
definiteness is unnecessary.

The isometry also identifies every word of weight at most $N/2$, by
pairing it against the short words. The combined weight is strictly
less than $N$. At any internal vertex of the minimal disagreement,
the product of **any** nonempty subset of branches of weight at most
$N/2$ is therefore essential. Otherwise a common shorter linear
combination substituted there would express the discrepancy as a
combination of smaller discrepancies. There is at least one remaining
branch.

Choose a centroid in the vertex sense, so every component off it has
at most $(N+1)/2$ vertices. The incident branch weights count just those
vertices. For odd $N$, a branch of weight $(N+1)/2$ could exceed
$N/2$. In that case the edge to this branch splits the tree into two
parts of exactly $(N+1)/2$ vertices. The products at its two ends
have weight $(N-1)/2$ each. The full coefficient is $B(u,Xv)$.
Each vector is a common combination of words of weight at most $L_m$,
and $2L_m+1\le D_m<N$. This rules out the equal split. The end
products are nonempty since $N>D_m\ge3$.

Now every incident weight is at most $N/2$. Order them as
$w=w_1\ge w_2\ge\cdots\ge w_k$. Let $j$ be the largest index for
which the sum of the first $j$ is at most $N/2$. Their successive
products give $j$ distinct essential weights at least $w$. Therefore
$w\le1+L_{m-j}$ by the lemma applied below $w$.
If $N\le(2j+1)w$, then $N\le D_m$ as claimed.

Otherwise $k\ge2j+2$ and $N<2(j+1)w$. We exhibit $j+1$ distinct
essential weights at least $w$.

* If the largest branch and the $j$ smallest together weigh at most
  $N/2$, start with that largest branch and append the others.
* Otherwise the $j$ smallest weigh more than $N/2-w>(j-1/2)w$.
  Every one of them exceeds $w/2$. The $j+1$ smallest together
  weigh at most $N/2$ by averaging. Starting with two of them, the
  successive products through all $j+1$ yield $j$ distinct essential
  weights strictly greater than $w$. Include the largest branch by
  itself for the remaining weight.

It follows that $j+1\le m$ and $w\le1+L_{m-j-1}$. Hence
$N<2(j+1)w<D_m+1$, a contradiction. This proves the upper bound.

## 4. Matching examples at every dimension

Expand an optimizing composition $(q_1,\ldots,q_t)$ by taking the
maximizing block of $D_m$ last and recursively taking maximizing
blocks of the preceding $L$ in reverse. Thus
$$
p_1=1,\qquad p_{i+1}=1+q_i p_i,\qquad D_m=(2q_t+1)p_t.
$$
Use an orthogonal direct sum of blocks with basis
$x_{i,1},\ldots,x_{i,q_i}$. Within a block the Gram matrix is
antidiagonal with ones, and multiplication adds indices, giving zero
on overflow. The sole modification is in the last block. There,
overflow gives $\theta x_{t,j+k-q_t}$ for inputs of indices $j,k$.
Take $\theta=0$ and $\theta=1$ for the two teachers. Multiplication
between blocks is zero.

This is a commutative associative algebra. Within a block it is the
ideal generated by $z$ in the polynomial quotient by
$z^{q+1}-\theta z$, using $\theta=0$ outside the last block.
Pairing a product with a third vector gives one at index sum $q+1$,
$\theta$ at $2q+1$ and zero otherwise. This proves invariance,
including $q=1$. Put $a=b=0$, $h=x_{1,1}$. Let $X$ send each last
basis vector of a block to the sum of first basis vectors of the
neighboring blocks on the chain, and every other vector to zero.
The antidiagonal pairing makes $X$ self-adjoint.

The full coefficient now counts labelings of internal vertices by
block indices. Adjacent internal vertices have consecutive labels.
A vertex touching a leaf must have label one. An internal vertex with
label $i$ needs degree $q_i+1$. With $\theta=1$ only, a last-block
vertex may instead have degree $1+kq_t$, $k\ge2$. To verify this,
expand the contraction using the rank-one terms of $X$ and its dual
under $B$. Every incident factor at a vertex is the first basis
vector of its assigned block. Pairing their products tests precisely
the stated degree condition. All contributing terms have weight one.

Any new labeling needs a last-block vertex of degree at least
$2q_t+1$. Every incident branch there has weight at least $p_t$.
For this last fact work by structural induction from the leaves.
A branch ending immediately at a leaf enters label one. A branch
entering label $i$ via a neighbor of label $j$ has at least $q_j$
child branches, each of size at least $p_j$. For $j=i-1$ this gives
$1+q_jp_j=p_i$. For $j=i+1$ the bound is even larger since the $p$
sequence is strictly increasing. Hence a difference needs at least
$D_m$ edges.

To achieve equality, attach $2q_t+1$ minimal branches at a central
vertex of label $t$. Each descends one block at a time, using $q_i$
children at label $i$, and then single leaf edges. This is the
required test. Component additivity and subset inversion show that
no smaller marked forest distinguishes the teachers either.

Finally $L_m$ is the maximum sum of suffix products of a composition
of $m$. Since $j\le3^{j/3}$ for every positive integer $j$, that sum
is bounded by a geometric series ending at $3^{m/3}$. Taking repeated
blocks of size three gives the opposite bound up to constant factors.
The inequalities $2L_m<D_m\le3L_m$ finish the growth analysis.

## 5. Finding an actual smallest test

[Weighted span search](../algofoundry/distinguish.py) takes explicit
numeric presentations of two scores. It maintains a basis of *paired*
vectors ordered by the number of edges needed to generate them. Start
with the pair of units. From each new independent pair, generate its
extension and its products with all previously accepted pairs,
including itself. Products with the unit need not be queued. The first
accepted vector with different outputs is returned as an expression
with shared subtrees. Exhaustion proves equivalence.

For correctness, every expression of cost $s$ lies in the span of
accepted vectors of cost at most $s$ after processing that cost.
Use structural induction, removing unit factors. Operator application
is linear and multiplication is bilinear. Combining the operand spans
therefore suffices. A rejected candidate is already spanned at no
higher cost. Every input tree is such an expression. The search tests
$O(k^2)$ candidates and the shared expression uses at most $k$ nodes,
for $k$ the sum of the two state widths. Dense bilinear products take
$O(k^3)$ field operations each. No polynomial bound on the bit lengths
of arbitrary intermediate rational values is implied.

The search is related to the equivalence procedure of [Marušić and
Worrell](https://jmlr.org/papers/v16/marusic15a.html), who study
multiplicity tree automata, exponential counterexamples and their
compressed representations. The claim here concerns exact smallest
order for this restricted unrooted, additive class. General finite
connection-rank techniques predate this work.
