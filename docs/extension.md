# An extra direction

A rank-three model is a definite promise, not an estimate justified
by observing a few small trees. The [review challenges](../reviews/interaction-review.md)
make this distinction concrete.

* Count all stars with two or more edges. Alternatively count just
  those with two or three. These statistics agree on every forest of
  maximum degree at most three, including every path. Their answers on
  the star with four leaves are 11 and 10.
* Count paths having exactly three edges. The first three path totals
  are zero. A rule that stops after finding a zero quadratic residual
  returns the identically zero statistic.
* For the sum of all within-component distances the first five
  measurements give a three-coordinate model predicting 41/2 on a
  five-site path. The actual sum is 20.

## Ten measurements suffice under a rank-four promise

Use the [algebra](connections.md) and the [residual space](radius.md).
Let $e$ denote the unit and $c$ the detached score. Let $x=Ue$ be a
single edge, $z=Ux$ a path rooted at its end, and $y=x^2$ a path
rooted in the middle. The residual space $W$ has dimension at most two.
The first five measurements give $a,b,d$ as before and also
$$u=B(h,Xh),\qquad v=B(h,h*h),$$
where $B(h,h)=d$. These are exactly the coefficients on the four-site
path and four-site star.

If $d=u=v=0$ then $h=0$. Otherwise a nonzero isotropic $h$ would
have its own line as orthogonal complement in a nondegenerate plane.
Both $Xh$ and $h*h$ would lie on that line, so it would generate all
of $W$, contradicting nondegeneracy. Thus a zero first residual
requires the two separate linear tests. If $d=0$ and one of $u,v$ is
nonzero, the corresponding second vector is independent even before
its own norm is known.

For $d\ne0$ test the Gram determinant for adjoining either $z$ or
$y$ to $(e,c,x)$. Its only new scalar is $F(P_5)$ or the four-leaf
star respectively. A singular result implies that the new vector
is already in the span. The missing complement has dimension at most
one and is nondegenerate. If both tests are singular no new direction
can be generated. If the first test fails, compute the cross moment
$B(z,y)$ from the initial projection, so that probing the other
direction does not cost an additional scalar overall.

With a basis, the maps are computed by linear solves. For each root
product, measure its pairing with every basis context. The same applies
to each extension. Pairing with $c$ is known from presence alone. The
marked operator is fixed by deletion. A basis with fourth element $z$
requires, before deductions, the following ten ordinary trees.

* The six paths on one through six vertices.
* The four three-armed trees with length patterns 111, 112, 122, 222.

With $y$ as fourth element the corresponding ten are the stars with
zero through six leaves, the four-site path, the 112 tree and the
tree consisting of two adjacent centers each with two leaves.
The two-leaf star is the three-site path.

For either fourth element $w$, compute
$B(x^2,w^2)=B(xw,xw)$. If the coordinates of $x^2$ include a nonzero
coefficient of $w$, this gives the last moment $B(w,w^2)$ without
querying it. Every other term occurs in smaller products. This
always works with $w=y$. If a preliminary unsuccessful direction
was queried, its inference of $B(z,y)$ saves one scalar in exchange.
Hence either probe order takes **at most ten** ordinary labels.
Every queried tree has at most seven vertices. The general order
theorem implies that the maximum size cannot be reduced.

## A separate lower bound of nine scalar labels

Consider a real residual plane with diagonal metric
$\operatorname{diag}(d,f)$, $df\ne0$, $h=(1,0)$ and $k=(0,1)$.
Let $Xh=rh+k$ and $Xk=(f/d)h+tk$. This is self-adjoint. Choose
three arbitrary cubic entries
$$A=B(h*h,h),\quad B_1=B(h*h,k),\quad C=B(h*k,k)$$
with $B_1\ne0$. The fourth $E=B(k*k,k)$ is uniquely determined by
$$AC/d+B_1 E/f=B_1^2/d+C^2/f.$$
This is precisely the one nontrivial associativity check, since
the invariant cubic tensor already enforces all symmetries. With
$a,b$ there are nine free real coordinates. They are identifiable.
$h$ is the first residual, $k=Xh-rh$, and the coefficients are
pairings or rational combinations of pairings of words. The size-five
path determinant is nonzero in this family.

Every ordinary tree value is rational in the nine coordinates,
with denominators nonzero on this open chart. At a tuple algebraically
independent over the rationals the Jacobian of any fixed list of
eight such observations has maximal rank for that list. Its local
fiber therefore has positive dimension. As in the rank-three proof,
fix the actual transcript on that tuple. The same labels trigger the
same next queries on nearby alternatives. A deterministic learner
guaranteed correct under the rank-four promise therefore requires
at least nine observations in the worst case. This is not a claim
that the upper bound of ten is tight.
