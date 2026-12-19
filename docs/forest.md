# A finite decision procedure for a policy on arbitrarily large trees

Consider a linear family of four-entry witnesses in which each entry
belongs to at most two witnesses. Each remaining face is an action with
four incident entries. Conflicts form a simple graph of maximum degree four.
By the packing theorem the program saves exactly its independent-set size.
On a forest, when does every maximum-score choice, with arbitrary ties,
always attain the optimum? The score is a fixed integer function of the
sorted degrees of the neighbors in the *current* conflict graph.

## A local error with global consequences

Root a tree at a potential choice. Write I and O for the maximum sizes
with and without a branch root, respectively, computed in its subtree.
The inclusion advantage is

    I - O = 1 - sum over children of max(0, I_child - O_child).

It never exceeds one, so each child transmits just one bit, equal to one
exactly if its inclusion advantage is positive. A nonroot sends one if all
child bits vanish. Forcing the root is strictly suboptimal exactly when
at least two incoming bits are one. A tied inclusion advantage is safe.
If no tree admits a maximum-score unsafe root, induction on the remaining
forest proves exactness at every step. Conversely one such tree refutes
the guarantee. An isolated vertex is always safe.

## Which surroundings can keep a bad root on top?

The branch state (p,d,b) records the parent's full degree, this vertex's
full degree, and the bit sent to the parent. Both degrees are in 1 through
4. Scores at the branch root need p but do not need any other information
above the cut. For each of 32 states let B be the least achievable maximum
score within a finite branch. Use a sentinel one above the largest table
entry for impossible states. For each unordered multiset of d-1 child types
(c_i,b_i), with b determined as above, relax

    B(p,d,b) = min over options of
       max{ score(sort(p,c_1,...)), B(d,c_1,b_1), ..., B(d,c_{d-1},b_{d-1}) }.

Initialize at the sentinel and iterate synchronously. Pass t gives the
minimum over branches of height at most t vertices. Repeating a state on a
path is unnecessary in a minimum-order minimizer. Replacing the ancestor
branch by the descendant preserves the child bit and degree seen by the
parent, the parent degree seen by the branch, and cannot increase the peak.
Thus 32 passes and a stability check suffice. The finite score alphabet
ensures an attainable minimizer for any feasible state.

For every root degree d and multiset of d child types with at least two
positive bits, compare the largest child B with the root score. If it is
strictly greater in all cases, the policy is universally exact. A checker
needs only branch lower bounds satisfying the local inequalities and the
strict root tests. If the test fails, fix any violating root score as a
threshold and minimize branch size under that threshold by the same recurrence
with additive costs. Taking the smallest witness over the violating options
returns a minimum-order counterexample. Exactness means maximum cardinality,
not maximality or uniqueness.

## Realizability and scope

A tree with r vertices of degree at most four can be built from a root
four-cycle. Glue each child cycle on an unused edge of the parent's cycle,
creating a length-three path between its endpoints through two new vertices.
The new path can belong to a new four-cycle only via that old edge. Induction
therefore gives exactly r four-cycles, each incident pair sharing one edge.
There are r+1 vertices of each color and 3r+1 bonds. These are the inputs,
outputs and entries of a matrix task with direct cost 2r. Numbering the two
root input columns first makes that face win every top-score tie.

This construction need not embed as a planar pixel mask with unit grid
coordinates. It realizes every obstruction as a concrete aggregation problem.
The theorem covers the certified table with full access to the current
choices. It makes no claim about arbitrary graph classes, noisy scores,
shortlists or the learned policy outside this regime. The classical rule
that takes a leaf or isolated vertex already solves forests exactly. The
question here is whether experience produced an ordering that can be proved
to share this guarantee.

## A simpler characterization

An independent review yielded a shorter criterion. For k=2,3,4 take the
maximum M_k over all signatures of length k and all signatures of length
at least two containing no 1. Universal safety is equivalent to

    M_k < score([k])   for each k=2,3,4.

If these hold, every nonleaf adjacent to a leaf loses to such a leaf.
Every other nonleaf loses to every leaf in its component. The policy
therefore implements the classical leaf-or-isolate rule on forests.

Conversely, suppose an inequality fails. Take a root with a maximizing
signature. Give each neighbor of degree c exactly c-1 further children,
each of degree k with k-1 new leaves. Any leaf adjacent to the root can
occur only if the root degree is k. All leaves thus see degree k. Each
nonleaf has degree k or no leaf neighbor, so none outranks the root.
Every neighbor sends one because every added child of degree k sends
zero. The root is unsafe and ties are adversarial. This construction
needs at most 1+4+12k, hence at most 53 vertices. The independent script
verification/structures.py checks this criterion against each fixed point.
