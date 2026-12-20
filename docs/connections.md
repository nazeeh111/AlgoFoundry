# Can five small trees determine every joint effect?

Let $F$ be a real-valued, isomorphism-invariant function of finite
unrooted forests. Require additivity over components. An edge may be
marked. For a forest $T$ and a set $D$ of marks write

$$J(T,D)=\sum_{X\subseteq D}(-1)^{|X|}F(T-X).$$

A singleton mark gives the loss after one cut. A pair measures the departure
from adding two such losses, with a negative sign for a harmful pair of
individually harmless cuts. Empty marks give $F$ itself. Marks spanning
components give zero by cancellation.

Form a matrix indexed by all finite **rooted** trees with arbitrary
edge marks. Its entry at $s,t$ is $J$ on their union with the two roots
identified. Call the rank $R$, the supremum over finite submatrices.
The ordinary matrix uses only unmarked trees. Denote its rank by $r$.
These ranks concern linear combinations of observable contexts, without
any bound on the precision of one scalar or on tree degree.

## A characterization

**Theorem.** If $R\leq 3$, the five values on paths $P_1$ through
$P_4$ and the four-site star $K_{1,3}$ determine $F$ and every marked
answer. For measurements $f_i=F(P_i)$ and $g=F(K_{1,3})$, put

$$a=f_1,\qquad b=f_2-2f_1,\qquad d=f_3-2f_2+f_1.$$

If $d=0$, then $F(T)=a|V(T)|+b|E(T)|$. Otherwise put

$$r_0=(f_4-2f_3+f_2)/d,\qquad s_0=(g-3f_3+3f_2-f_1)/d.$$

For every forest,

$$
F(T)=a|V(T)|+b|E(T)|
+d\sum_{S\subseteq T}r_0^{m(S)-l(S)} s_0^{l(S)-2}. \tag{1}
$$

Here the sum is over connected edge subsets with at least two edges,
$m$ counts edges and $l$ counts leaves of the induced subtree. Use
$0^0=1$. Conversely, arbitrary real coefficients in (1) give $R\leq 3$.
For $d\ne 0$ equality holds. Each of the five observations is necessary
in this teaching set. More generally a deterministic learner guaranteed
to identify every real-valued member from scalar values on ordinary
unweighted finite trees needs at least five queries in the worst case.

The two-variable subtree enumerator is classical. See
[Chaudhary and Gordon](https://webbox.lafayette.edu/~gordong/pubs/TPFT.pdf)
and [Martin, Morin and Wagner](https://jeremymartinmath.github.io/papers/CSFTree.pdf).
Equation (1) uses its coefficients with a normalization and separate
terms for the two smallest sizes. The issue here is a converse from
observable rank and the resulting acquisition cost.

## Proof through observable states

Identify formal finite real combinations of rooted marked trees if they
give identical rows. On this quotient, gluing roots is a commutative
associative product with unit $e$ (one vertex). It is well defined since
gluing another context is itself a context. Write $\lambda$ for evaluation
against $e$ and $B(x,y)=\lambda(xy)$. This form is nondegenerate by
construction. Adding a new root by an ordinary edge defines a linear
operator $U$, and adding it by a marked edge defines $M$. Both descend
to the quotient since moving the new edge to the opposite argument
does not change the unrooted tree. In particular both are self-adjoint.
The dimensions used here are the ranks of these row spaces.

Suppose $F$ is nonzero. Some ordinary tree $t$ has nonzero value.
Let $p(x)$ be one for unmarked trees and zero otherwise, initially
extended linearly to formal combinations. Deleting the new edge splits
the arguments. Additivity and cancellation imply

$$B((U-M)x,y)=p(x)\lambda(y)+\lambda(x)p(y).$$

Consequently $c=((U-M)t-e)/F(t)$ represents $p$, so $p$ descends too.
We have $p(e)=1$, $p(c)=0$, $\lambda(c)=1$, $U c=c$, $x c=p(x)c$
and $c^2=0$. The product law follows by testing against every context
and using multiplicativity of $p$. In particular

$$M x= U x-p(x)e-\lambda(x)c.\tag{2}$$

The span of $e,c$ is nondegenerate with Gram determinant $-1$. Write

$$h=Ue-e-(f_2-f_1)c.$$

Then $p(h)=\lambda(h)=0$ and $B(h,h)=d$. For $R\le3$, the orthogonal
complement of $e,c$ is nondegenerate of dimension at most one. If $d=0$
we have $h=0$. Products, $U$ and $M$ then preserve the two-dimensional
span, which yields the vertex and edge expression above. The zero
function satisfies the same expression directly.

Otherwise $e,c,h$ form a basis. Multiplicativity, self-adjointness
and evaluation on $P_4$ and $K_{1,3}$ give

$$h^2=d c+s_0 h,\quad Ue=e+(a+b)c+h,\quad Uh=d c+r_0 h.$$

Indeed $B(h,Uh)=f_4-2f_3+f_2$ and
$B(h,h^2)=g-3f_3+3f_2-f_1$. This determines the entire program.
Conversely these products are associative for every choice of the five
coefficients. The only products to check beyond the unit are powers of
$h$ and products with $c$, where $ch=c^2=0$. The form has determinant
$-d$, $U$ is self-adjoint and so is (2). Thus transferring a root across
any edge preserves the answer. Formula (2) implements subtraction of
the disconnected contribution, so induction in the number of marks
gives the required alternating sum.

For the expansion, let $x(T)$ be the coefficient of $h$ on an ordinary
tree. An incoming branch with child tree $A$ contributes
$1+r_0 x(A)$ to this coordinate. When merging branches, two coordinates
combine by $x+y+s_0xy$. Equivalently a nonempty subset of $j$ incoming
branches contributes $s_0^{j-1}$ times the product of its branch
coordinates. At a vertex the additional score beyond its one-branch
terms is the sum over subsets of size $j\ge2$ of $d s_0^{j-2}$ times
those products. This follows by induction from $h^2$.

For each selected subtree with at least two edges, root the calculation
at an internal vertex of that subtree. The two-or-more chosen branches
at that root produce its factor $d$. Each nonpendant selected edge
continues into child branches and produces $r_0$. At an internal vertex
of selected degree $q$ the remaining factor is $s_0^{q-2}$, including
at the chosen root. Their exponents sum to $l-2$ by the degree sum.
For clarity, rerooting here can be justified term by term by giving each
edge its own variable $z$ and replacing $U$ by $U+(z-1)M$. This operator
is still self-adjoint. Its incoming $h$ coordinate and the incremental
edge contribution are multiplied by $z$. Induction now counts subsets
of edges, and the coefficient of each distinct monomial is invariant
under a change of root. Single edges have coefficient $b$ and the
constant is $a|V|$. This proves (1) including its converse. In the
nondegenerate case the formal $c$ is reachable by its construction
above and $h$ is reachable from $Ue$, so the three dimensions are
observable and necessary.

## Why four measurements cannot suffice

The five displayed observations can take arbitrary real values subject
only to $d\ne0$ in the three-dimensional case. Varying any one of the
five slightly leaves the other four fixed and gives another valid model.
For the stronger adaptive lower bound select five algebraically independent
real parameters $(a,b,d,r_0,s_0)$ over the rationals. For any list of
at most four ordinary trees the observation map in these coordinates is
polynomial with integer coefficients. Its Jacobian at this point has
maximal rank for that list. Any nonzero minor polynomial is nonzero
there. Hence the rank is constant in a neighborhood and at most four.
By the constant rank theorem the observation fiber has local dimension
at least one. Apply this argument to the actual list queried on that
input. All nearby alternatives in the fiber give exactly the same
adaptive transcript and at least one differs in the five determining
values. This lower bound concerns exact real parameters, not an arbitrary
finite catalogue or an oracle answering a batch of questions at once.

## How much can the rank grow?

Let $H$ be the ordinary gluing matrix and suppose $F\ne0$ with $r$
finite. By (2) the full row space is spanned by ordinary rooted trees
and $c$. That span is closed under products and both edge operators.
Its form on these generators is

$$\begin{pmatrix}H&\mathbf 1\\ \mathbf 1^\top&0\end{pmatrix}.$$

Thus $r\le R\le r+2$. If the constant column does not belong to the
column space of $H$, the rank rises by two. Otherwise write
$Hu=\mathbf 1$ with finitely supported $u$. The rise is zero for
$\mathbf 1^\top u=0$ and one otherwise. To see this, choose a finite
nonsingular principal block spanning the rows (a basis in the ordinary
quotient). Eliminate it symmetrically. The residual ordinary block is
zero. A nonzero residual column of ones yields rank two and a zero one
leaves at most the last diagonal entry $-\mathbf 1^\top u$. In the
zero-function case both ranks are zero.

All three increases occur. Matching has $R=3$ and an ordinary invertible
three-by-three path block. Counting components has ordinary rank one
and full rank two. For $F(T)=2^{|V(T)|}$ on trees, extended by summing
over components, $H$ has rank one and no constant column in its span.
The full rank is three. Ordinary rank alone can be misleading. For
example the sum $2^n+3^n+4^n$ on $n$-vertex trees, added across
components, has ordinary rank three and full rank five. Its columns
are spanned by three independent geometric sequences, excluding the
constant sequence. It has $d\ne0$ and therefore admits a different
full-rank-three extension of the same five measurements.

## Consequence for matching

Let $F$ be maximum matching size. On adding a vertex to the top of a
rooted tree the additional saving is one exactly when the old root can
be left unmatched by an optimum. Its bit is one if no child sends one.
In the coordinates above, $x$ is one minus that bit. The merge is OR,
raising the root flips $x$ and the new matching size is the old one
plus $1-x$. This realizes $a=0,b=1,d=r_0=s_0=-1$. In (1) every
nonempty connected edge subset has weight $(-1)^{m+1}$.

For nonempty marks in one component only connected supersets survive
the alternating sum. Each includes the minimal connecting subtree $K$.
The remaining edges are chosen independently as attached subtrees.
For each branch entering $K$, the signed factor is one minus the bit
sent by that branch. This follows by expanding the product recursively
from the leaves. Hence $J$ is zero when a branch sends one. Otherwise
it is $(-1)^{|V(K)|}$. This also explains why marking an extra edge
inside the same connecting subtree does not change the answer.

For two edges, let $a_i$ be the singleton loss and $d_{ij}$ the loss
when both are cut. Then $J_{ij}=a_i+a_j-d_{ij}$. Deleting one edge
changes the optimum by zero or one, so mixed singleton labels imply
zero interaction. Two zeros can only produce zero or minus one. Two
ones can only produce zero or plus one. Thus the row sums separate both
signs and give separate counts after division by two. All remaining
bins follow from the number of singleton ones.

The code in [interaction.py](../algofoundry/interaction.py) computes all
rows times arbitrary weights. Substitute $U+t w_f M$ at edge $f$, with
$t^2=0$. On either side of edge $e$ compute the ordinary vector and its
linear term, then use $B(x,M y)$ across $e$. Its constant is $J_e$ and
its linear term is $\sum_{f\ne e} w_f J_{ef}$. Two sweeps and prefix and
suffix products compute both orientations without division, even when
an incoming factor is zero. At fixed dimension this takes $O(n)$ ring
operations and storage, including arbitrary degrees. Listing the dense
matrix would require quadratic output. Exact rational bit costs depend
on the input and the chosen statistic.

## Numerical representation

The exact theorem uses real parameters. The training and inference code
uses rational data. In the version 1 weights the field `rank` stores
the chosen representation width. It is not an estimate of the unknown
target's minimal rank. A two-coordinate fit can represent the zero
function of rank zero. A three-coordinate fit to distance sums misses
a fourth direction. The Python interpreter accepts a topologically
numbered forest including the empty input. Its value is then zero and
its row lists are empty. The native specialization requires at least
one vertex, enforces explicit integer limits and accepts only the
bounded Boolean case of the projected maps.

In the native program, for $x$ the coordinate along $h$, composition
and extension become $x+y+s_0xy$ and $1+r_0x$. The cross-edge scalar
is $b+d(x+y+r_0xy)$. The exporter verifies these projected identities on
all basis pairs, including the absence of the detached score coordinate
from the answer. Integer first derivatives are supported without
division. The linear control uses the original matching recursion with
counts of active neighbors and two signed totals per vertex. Both
use two traversals of a topological parent array. Their differences
in practical cost are implementation effects.
