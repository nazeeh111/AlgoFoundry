# A graph construction from a signed histogram

The first graph pair in [the paper](../paper/experiments/experiments.pdf)
uses two-way branching. Here we derive a different family from a
counting problem, before graph testing. The construction is analytic.
The graph search will vary the integer histograms using a learned scan.
The original maximum-degree-three result stands separately.

## From a box comparison to a graph

Let $x=(x_0,\ldots,x_r)$ be a nonzero signed integer histogram of sum
zero. Put $g_0=\sum_{x_j>0}x_j$. Write $k$ for the first nonzero degree in
$p(1+y)$ where $p(z)=\sum_j x_j z^j$. Suppose $k\ge2$. The [four
learned scanners](scan-source.md) compute this $k$ on any such input.
Require $r$ to divide $j x_j$ for every $j$. This is a sufficient
wiring condition. A common positive scale enforces it and preserves
the first nonzero degree.

### Balancing the relay degrees

Equal signed moments do not imply equal relay degrees. If one
group of a relay has more neighbors in the next layer, a constant
input can already create a signal. Without correcting for this, the
proposed repeated construction in the [initial plan](scan-plan.md)
need not satisfy the claimed bound.

Let $u_j=\max(x_j,0)$, $v_j=\max(-x_j,0)$. We require that the sum
of the two populations have mean $r/2$. Their common size is initially
$g_0$. Put
$$ \delta=\frac{\sum_j j|x_j|}{r}-g_0. $$
This is an integer by divisibility. Add $|\delta|$ copies to **each**
population at index zero if $\delta>0$ and at index $r$ if $\delta<0$.
Continue to denote the padded arrays by $u,v$. They have common size
$g=g_0+|\delta|$, difference $x$, and $\sum j(u_j+v_j)=gr$.
Together with the first moment equality, each signed group now has
type sum $gr/2$. Divisibility is preserved. No smaller common addition
works. One shared copy at index $j$ changes the imbalance $r\delta$
by $2j-r$, of absolute value at most $r$. In particular after the
smallest common scaling and this padding, the module size is minimal
for this signed direction under these wiring conditions.

### Wiring

Use $m\ge1$ modules, an initial set $L$ of $r$ vertices and two terminal
vertices $E$. A module consists of a middle layer $A_i$ with $2g$
vertices and an output layer $B_i$ of two groups of $r$ vertices,
one positive and one negative. The vertices in $A_i$ have types
$j=0,\ldots,r$, with $u_j$ positive copies and $v_j$ negative copies.
Each vertex in $A_i$ is adjacent to every vertex of the output
group of its own sign. For $i>1$, a vertex of type $j$ also has
$j$ neighbors in the positive group of $B_{i-1}$ and $r-j$ in its
negative group. In $A_1$ give it only the $j$ incoming neighbors
from $L$.

For a set of $c$ copies of one type and sign, and one incoming
group of size $r$, use $d=j$ or $d=r-j$ neighbors per vertex as
prescribed. Number the copies starting at zero. Connect copy $a$
to the consecutive residues $ad,\ldots,ad+d-1$ modulo $r$. This
gives each vertex in the group exactly $dc/r$ neighbors of that
type and sign. In the aligned graph each terminal vertex is adjacent
to one full group of $B_m$. In the other graph exchange one neighbor
from each group. Every vertex in $B_m$ has one terminal edge.

The graphs are simple and bipartite, and have identical degree
sequences. Both signs have positive total type sum strictly below
$gr$. Thus each sign attaches to $L$ and to both groups of each
preceding relay. Within a sign all middle vertices share output
neighbors. Balanced wiring covers every incoming vertex. The graphs
are connected. Their common order is
$$ n=r+2+m(2g+2r). $$
No vertex has degree greater than $\max(2r,2g,g+1)$. An interior
relay vertex sees $g$ neighbors on each side by centering. The
number of vertices outside the repeated modules is $r+2$.

## Exact order and degree for centered profiles

Put
$$ t_1=1,\qquad b_i=kt_i+1,\qquad t_{i+1}=b_i+1. $$
Let $\Delta=\sum_j x_j j^k=k!\,[y^k]p(1+y)$, nonzero. Write
$\gamma_1=1$ and $\gamma_{i+1}=\Delta\gamma_i^k$.

**Theorem.** For the two graphs above with the centering equation,
the smallest tree distinguishing their ordinary homomorphism counts
has order $2t_{m+1}+1$. One such tree has maximum degree $k+1$ and a
positive difference, aligned minus exchanged, of
$2(r-1)\gamma_{m+1}^2$. No tree of maximum degree at most $k$
distinguishes them, regardless of order.

For a rooted input tree, count homomorphisms conditional on each root
image. Use all ones at a leaf, multiplication by the adjacency matrix
along an edge, and coordinatewise multiplication for gluing roots.
Permit either graph on each edge of the same input. Balanced wiring
implies all values on $L$ agree, and throughout each nonterminal
$B_i$ they agree within each sign. Within a middle layer, vertices with
the same **sign and type** have equal values. This follows inductively
even for a mixture of terminal wirings, since a middle vertex sees the
entire output group of its sign. Padding can place both signs at one
index. They can differ there once the outgoing relay splits. The
stronger assertion below holds across signs only at the stated costs.
An [independent review](../reviews/scan-disposition.md) gives a
counterexample to the stronger unrestricted assertion.

Below cost $b_i$ in edges the vector on $B_i$ is constant over both
signs. Below $kt_i$ on $A_i$ it is a polynomial in the type $j$ of
degree at most the integer part of cost divided by $t_i$. Below
$b_m+1$ it is constant on $E$. These three assertions hold by joint
induction on the input expression. For products, costs and degree bounds
add. In an edge extension to $A_i$ the contribution from the outgoing
relay is constant at the required costs. The incoming term is affine
in $j$. Its slope vanishes before cost $t_i$, since both incoming
groups agree until $b_{i-1}$. In the first module the term from $L$
is linear and $t_1=1$.

At $B_i$ a difference from $A_i$ requires a nonzero signed polynomial
sum. Every degree below $k$ vanishes by the definition of $k$, since
the polynomials $\binom{j}{q}$ form a triangular basis. The incoming
polynomial has degree below $k$ when its cost is below $kt_i$.
Backward contributions from $A_{i+1}$ arrive at the relevant costs
only as constants across the two groups by centering and the
threshold $t_{i+1}$. At $B_m$ neither terminal wiring can affect a
constant signal from $E$. At $E$ the two rows give equal counts on
any constant from $B_m$. This proves the three assertions.

Change the terminal wiring one source edge at a time. Across a
changed edge only the blocks between $B_m$ and $E$ differ. All row
and column sums of their difference vanish. The two rooted pieces
therefore need at least $b_m$ and $b_m+1$ edges in some order, in
addition to the changed edge. This yields $2t_{m+1}+1$ vertices.

To attain this order, begin with one rooted edge. On $A_1$ its value
is $j+r$. At step $i$ take $k$ copies of the current rooted tree,
identify their roots, and add two consecutive new parents. Before
this step the vector on $A_i$ is affine with slope $\gamma_i$ and
cost $t_i$. The $k$-th power followed by one extension creates a
difference $\Delta\gamma_i^k$ between the two groups in $B_i$.
All lower terms cancel. The backward contribution is constant at that
cost. The next extension gives the claimed slope on $A_{i+1}$ if
$i<m$. At the final extension the two hosts differ only on $E$,
since earlier uses of the varying incidence have acted on constants.
If the two previous group values are $p,q$, compare $(rp,rq)$ to
$((r-1)p+q,p+(r-1)q)$. Identifying the roots of two copies and summing
the squares gives $2(r-1)(p-q)^2$. The root had one incident edge
each time before taking copies, so the degree is at most $k+1$.

Finally split any source edge of a tree of maximum degree at most
$k$. Every rooted piece then has at most $k-1$ children per vertex.
By induction without a cost bound, all relay and terminal values
are constant on their whole layers and each middle value is a
polynomial of degree below $k$. Indeed each incoming branch at a
middle vertex is affine in $j$, including possible constant backward
signals, and at most $k-1$ factors are multiplied. Across an interior
relay, either the next layer is constant (as all its incoming groups
agree) or the previous middle-layer signal cancels by its signed
moments. In particular $A_{i+1}$ for $1\le i<m$ is constant for this
induction, since both neighboring relays are constant. The terminal
edge comparison is zero in every term. This proves the degree
obstruction for all finite sizes.

## A supplied example and scope

For $x_j=(-1)^j\binom{k}{j}$ with $r=k$, divisibility follows
from $j\binom{k}{j}=k\binom{k-1}{j-1}$. Centering follows from
symmetry of the absolute coefficients. This gives $2^k+2k$ vertices
per module. At $k=2$ it is a degree-four construction with
$8m+4$ vertices per host and smallest distinguishing order
$6\cdot2^m-3$. At $k=3$ it requires 14 vertices per module and
maximum host degree at most eight. The input-degree hierarchy has
precedents in [Grohe, Rattan and Seppelt](https://arxiv.org/abs/2111.11313)
and [Roberson](https://arxiv.org/abs/2206.10321). Equal-power
identities are classical. The claims here concern this explicit
family, the simultaneous order and degree thresholds, and the
measured use of trained weights to find compact examples.
