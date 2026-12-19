# When can two computations still share work?

Let an entry (r,c,p) mean that output r contains input c shifted by the
integer vector p. All entries have coefficient one and there are no repeated
triples. A shift acts by reading at site x+p. An implementation has input
arrays, two-input addition gates with arbitrary integer shifts on both
operands, and freely shifted outputs. A translation on the left operand can
be moved to the uses of the result. Cost is the number of gates per site
on the infinite lattice. Equality holds for every integer input. We may
drop unused gates. Expanding the gate DAG into output trees gives exactly
one leaf per entry, since a second copy cannot cancel. Within an output,
distinct subtrees without an ancestor relation have disjoint leaves.

## Contractions and accounting

A forward pair consists of (r,a,p),(r,b,p+d). Its key is (a,b,d), modulo
swapping a,b and negating d. Orient by increasing symbol, then by positive
lexicographic displacement for equal symbols. A group of h disjoint pairs
with this key can be replaced by h entries (r,f,p), introducing a fresh input
f equal to a plus shifted b. For a reverse contraction transpose the row and
column labels, perform the replacement, and transpose back. The fresh output
g contributes to output a with zero offset and to b with offset d. The
displacement sign follows directly by substitution. This is a matrix
transpose over a commutative polynomial semiring, without reflecting space.

For E remaining entries, m original outputs, F forward contractions and
R reverse contractions the current direct completion costs

    F + E + 2R - (m+R) = E - m + F + R.

Evaluate the F input definitions in creation order. Reduce the m+R output
accumulators in reverse creation order, scattering two contributions for each
reverse definition. Every accumulator has an operand at its reduction, even
if only an incoming scatter. At creation a fresh output is nonempty. A
contraction leaves at least one input or a pending contribution in every
affected accumulator. A size-h step saves h-1 in either direction.

## Witnesses and inheritance

Call four distinct entries a witness if they form two disjoint pairs of
the same forward key. Equivalently they form two disjoint pairs with a
common reverse key by pairing corresponding endpoints across the original
pairs. Form an undirected hypergraph on entries using these four-sets. A
group may have intersecting occurrences. Only occurrences with a disjoint
partner participate. For a fixed key, occurrences have degree at most two
at every vertex and form directed paths. Different labels give disjoint
edges, and equal labels give paths along a nonzero displacement. Thus if
there are four or more occurrences each has a partner. With three, test
the other two. Two intersecting occurrences alone give no contraction.
The connected components can therefore be found without listing every
four-set. Eligible occurrences of the same key lie in one component. Two
such occurrences intersect or form a witness together.

After a forward contraction erase the second endpoint of each selected
pair, retaining the first with a new label. Any child witness lifts to a
parent witness by forgetting the new label, restoring it to a and keeping
the same coordinates. The retained entries are distinct even after this
map as they are a subset of the parent entries. The analogous statement
holds in the other direction. No new component can join two old ones.
More precisely a child key with two disjoint occurrences descends from
one old key with two disjoint occurrences. In the same orientation an old
group splits by the two flags for whether its endpoints were recolored.
If just its first endpoint was recolored, swap the endpoints to orient the
new key. In the opposite orientation, keep a pair only if both endpoints
have the same recoloring flag, as it needs a common context. The resulting
pairs share the original key. Recompute disjointness and canonical order
inside each group. This gives the same active groups as enumerating pairs
anew. It avoids rescanning dead pairs, with no worst-case speedup implied.

## Lower bound independent of the search policy

Even with only forward contractions, allowing *arbitrary* disjoint subsets
of occurrences suffices to attain the circuit optimum. In the expanded
output forest, process in topological order every gate occurring at least
twice. Both its children must be inputs or gates occurring at least twice,
and occurrences of a gate are disjoint because the DAG is acyclic. Their
current children are therefore an admissible size-h contraction. The
remaining gates occur exactly once and can be replaced by a direct
completion with the same total cost. This argument need not preserve the
depth. It does not imply completeness of a particular shortlist, or of
choosing maximum matchings.

By inheritance, a contraction of size at least two takes place entirely in
one original component. A component with e entries cannot shrink by more
than half per step. After t steps in it the final entry count k satisfies
e <= k 2^t. Hence t+k >= 1+ceil(log2 e), since k <= 2^(k-1) for positive
integers k. The saving on this component is at most

    e - 1 - ceil(log2 e).

Singletons contribute zero. Subtracting the sum of these caps from the
direct cost gives a lower bound for every legal circuit, even if a different
algorithm produced it. One can also solve each original component separately
on its occupied rows and combine the partial outputs. No component needs to
use a label invented in another component. In particular, the optimum
saving is the sum of component optimum savings, relative to the direct cost
in each case.

The lower bound concerns exact additions. Overlapping operands could be
valid for a maximum, but such a circuit is outside the lower-bound claim.
A disjoint addition program can still be reused for any commutative
semigroup on the same inputs.

## Counting conventions

The profile field named witnesses counts disjoint **pair descriptions**,
including separate directions and pairings. Its value is four on a
one-by-one support at 0, 1, 2, 3 with both directions, and two on a zero-shift
two-by-two rectangle. Both have just one distinct four-set. Only connectivity
affects the component bound. The incremental update keeps the direction
set fixed. If a caller changes it, the solver now rebuilds the frontier.
