# Does the compiler need to know the answer?

The first joint-restriction index accepts only two proved matching
programs. We want to remove this source of prior knowledge. We propose a
compiler for a forest of arbitrary Boolean state machines. A vertex maps
its number of current children and number of incoming ones to one bit
in constant time. Its scalar contribution is a vertex-specific function
of the bit. The input is static except for a batch of disabled edges.
A detached subtree still contributes at all its vertices.

## Analytical design before testing

Whenever a changed child affects a parent, that parent must toggle.
Precompute the first ancestor where one toggle stalls, and prefix
sums of the contribution change on toggling each bit. Combine edits at
forks of the virtual tree on cut children. Give each cut precedence over
its child's outgoing message. Its parent may need a different number of
children, so handle the first step of a cut explicitly. All subsequent
open-path effects are either absent or deterministic toggles. At a fork
we need the old bit of the child on a specific path. Use the successor
of the rightmost minimum in a DFS tour interval. This should remove
the need to mark and sort parents. Test ordered-input linear evaluation
and sorting arbitrary child lists once.

This is a human-designed compilation hypothesis after the previous
measurements. Neither the learning experiment nor its weights will be
changed by the new tests. The most important check is that **incorrect**
programs are reproduced exactly. A shortcut substituting a matching
algorithm cannot pass it.

## Tests

1. Run the new compiler with all 96 charge programs on all 2,970
   registered inputs already used in the transfer study. Require agreement
   with every saved integer prediction, independently checked by bit slicing.
   Include erroneous answers. Record operation and discrepancy counts.
2. Also test general local Boolean functions and signed state costs, with
   overlapping, nested and repeated cuts, singletons, empty batches and
   disconnected components. Compare against an ordinary per-node traversal.
   Check rejection of invalid IDs and unordered input to the ordered method.
3. On a path, consider an abstract comparison model in which cut keys are
   opaque except for relative order and parity. Investigate the need to sort
   using alternation of colors in a sorted sequence, including all short
   label orders. Do not extend a comparison lower bound to arbitrary
   operations on integer addresses.
4. Use the full revision containing this plan to seed fresh timings. At
   65,536 vertices use paths, binary heaps, Prüfer trees and recursive
   trees, plus the earlier Series and Mixed constructions at 65,535.
   Sample 64 sets each at 2, 8, 32 and 128 cuts from the same population
   as the previous comparison. Compare the old specialized index, the
   general compiler including sorting and the general compiler receiving
   ordered lists. Give the ordinary incremental and unary-chain comparators
   the original unsorted lists. Charge and report the ordering assumption.
   Use the same learned rule, verify every timed answer separately, and
   interleave at least nine rounds after warm-up. Distinguish process time,
   wall time, fixed payloads, scratch and setup. Report all conditions.
   Equality of predictions and the complexity statements are primary.
   No timing superiority is assumed.
