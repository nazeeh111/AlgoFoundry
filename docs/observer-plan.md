# What would it take to overcome the obstruction?

The cyclic extension found an unavoidable pair of signatures, (2,3) and
(2,2,2), even after training. The two counterexamples have the same
unrooted form. This experiment asks the synthesis engine to choose a
binary observation. Its input vocabulary is supplied by the authors.

Restrict the new bit to degree-two actions on a cycle of the *current*
conflict graph. Search the following finite features, in this order.
First test bare membership, then parity of cycle length, then whether a
specified subset of degrees occurs zero, one or at least two times on that
cycle. Test degree sets {2}, {3}, {4}, {2,3}, {2,4}, {3,4}, {2,3,4}, in
that order. Keep the first sufficient feature. Record failed candidates.
A cycle with only one junction is a motivated candidate, since a cactus
with no leaf and more than one block has an end cycle. The hypothesis
space and proof method are human-designed.

For each feature, repeatedly eliminate all signatures with no counterexample
against the remaining alphabet. A stall must produce a finite closed list
of obstructions. A complete elimination gives a priority order. Use the
frozen neural scores for within-layer ties only. Check the output independently.
This is algorithm synthesis under a deliberate representation change.
It is exploratory and is not new evidence about the original pure
weight-transfer comparison. No superiority to a specialized dynamic program
is predicted.
