# A cost-preserving bridge between two synthesis problems

Let A be an m by n matrix with entries zero or one, no empty rows or
columns, and E ones. Let C(A) be the fewest binary additions in a straight
line program for the m sums of the indicated inputs. Inputs, copies and
fan-out are free. No other operations are permitted. For a nonempty set
of integer taps T, let C(T) be the fewest binary additions per site in a
translation-invariant shift-add program for the sum of X(t+p) over p in T,
with free integer translations. Both problems use exact integer data for
all inputs. The cost is independent of word size and all programs are
acyclic.

## Construction and claim

For k labels numbered 0 through k-1 set

    u_k(i) = (2k²+1)i + i².

All nonzero ordered differences are unique. Indeed equality of two such
differences gives equality of their linear parts since the difference of
the square differences has magnitude less than 2k²+1. Then the index
differences and the differences of squares agree. Dividing by the nonzero
index difference determines the sum of indices, hence both indices.

Put a_c = u_n(c), b_r = u_m(r), L = 2 max_c a_c + 1. Form the scalar
support

    T = {a_c + L b_r  |  A_rc = 1}.

It contains E distinct taps and the largest is O(n³ m³). A difference of
two taps specifies both the a-difference and the b-difference uniquely.
This follows from 2 max a < L. Thus a nonzero displacement occurring
twice must either change only the row or change only the column. If both
changed, their two ordered label pairs would determine a single pair of
entries.

**Claim.** C(T) = C(A) + m - 1. Equivalently the optimal savings from
direct addition agree. The scalar optimum can be pulled back to a matrix
algorithm. This is not a claim of equality of runtimes or of the scores of
two heuristics with different shortlists.

## Proof

In the easy direction substitute X(t+a_c) for input c of a matrix circuit.
Shift each resulting row by L b_r and add the m outputs. This costs
C(A)+m-1.

Conversely expand a scalar program into a single expression tree.
Every tap occurs exactly once. If an addition gate occurs at least twice,
its two occurrences are disjoint, nonempty translates of a set of at
least two taps. The displacement between corresponding leaves appears at
least twice. If it changes only rows, uniqueness of the ordered row pair
forces *every* leaf of the first occurrence into the same row, and all
leaves of the second into another row, preserving column labels. The same
argument works with rows and columns exchanged. A set of at least two
distinct entries cannot be both in one row and in one column. Therefore
all occurrences of a shared gate have the same type and the same varying
labels. Every non-leaf descendant of such a gate is itself shared and
has the same type.

Collapse the maximal shared subtrees of the expanded tree, meaning those
with no shared proper ancestor. Together with the uncovered singletons
they partition the E entries into B blocks. Let F and R count distinct
shared gates of row type and column type respectively. The remaining
binary tree has B-1 internal nodes, each used once. The original live
program has F+R+B-1 gates.

Use the F row-type gates in topological order to form sums of matrix
inputs. Each block rooted at one of these gates contributes its sum
to the specified output. A singleton contributes its input. For each
column-type block send its single matrix input to an accumulator of its
root gate. Process the R column-type gates in reverse topological order.
Reduce all contributions to that gate and send the sum to its two
children, interpreting a leaf as a matrix output. This distributive
operation is correct because every entering value is needed once at
each descendant output. Each original incidence belongs to one block.
Every accumulator receives at least one term. Every output is nonempty.
The number of contributing terms is B+2R, distributed across R+m
accumulators. In addition to F gates, they cost B+2R-(R+m) additions.
The total is F+R+B-m, exactly m-1 fewer gates than the live scalar
program. Dead gates can be discarded. This proves the equality.

## Consequences and limits

A four-cycle of the matrix gives a translated parallelogram in the scalar
taps. Conversely every scalar four-entry witness comes from a four-cycle,
by unique differences. In the linear-intersection regime of
[the packing theorem](packing.md), a greedy step deletes one witness
and all its neighbors from the conflict graph. The quotient by identical
consumed entry sets is then the same on either representation. This last
fact does not assert transfer on arbitrary unseen programs. The encoding
is a constructed example of how structural leakage could arise, and is
excluded from training and scored generalization data in the original AF3
experiment. Later, the [bounded](three-filters.md) and [real-valued](two-filters.md)
priority studies deliberately train separate models on encoded filters.
The tests there address structural composition under a known reduction.

The matrix cost is also unchanged by allowing free integer shifts between
matrix operations when every target has zero offset. Substituting constant
arrays in any shifted circuit yields an unshifted circuit with the same
number of additions. The converse is immediate.

## Decision complexity

For a finite simple graph without isolated vertices, use a column for each
vertex and one additional column z. For each edge uv request z+u+v.
If there are m edges and the minimum vertex cover size is tau, the optimal
matrix cost is m+tau. A cover supplies the pair z+u for each selected
vertex u and one final sum per edge. Conversely the distinct triples need
m distinct gates. Each contains a two-element sum as its final proper
subexpression. Select u for each used pair z+u, and one endpoint for each
used edge pair u+v. The latter pair is specific to that edge. This gives a
vertex cover no larger than the number of pair gates. The standard
vertex-cover reduction for ensemble computation thus transfers to the
scalar problem with 3m taps and threshold 2m+k-1 for a cover of size k.

The decision problem for a listed, nonempty one-dimensional integer
support is in NP. A direct solution uses at most E-1 gates. Normalize the
minimum tap of each live gate to zero by moving translations to uses.
Every live gate occurs translated inside the target, so its diameter is
bounded by the target diameter. In these coordinates both child shifts
are nonnegative and at most that diameter. The output shift is the target
minimum. Verify by explicit addition of tagged supports, rejecting overlaps
and any intermediate larger than E. This proves NP-completeness even for
polynomially bounded nonnegative taps. This model uses translations of
independent samples. The argument does not address constant multiplication
by arithmetic bit shifts, carries or subtraction.
