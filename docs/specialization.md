# Compiling the frozen policy into a finite decision table

The AF3 input is the incidence graph between residual entries and distinct
sets of entries consumed by matching proposals. Equal matchings up to the
set of consumed entries share a score. On a grid each distinct such set
consists of the four bonds of a complete face. The two orientations have
the same consumed set. By the packing lemma the only change after choosing
a face is deletion of it and all its current neighbors. This statement
requires no assumptions on the parameters.

All action embeddings therefore start equal. Each of the four bond nodes
belonging to a face has one or two incident actions. After the first round
the action representation depends only on its degree d in the conflict
graph. In the second round an incident bond receives this representation
and optionally the representation of one neighboring face. Mean aggregation
over the four bonds thus depends only on the sorted list of those neighbor
degrees. This list also determines d by its length. Neighbor degrees lie
between one and four, giving at most 1+4+10+20+35=70 signatures. Some
need not be realizable.

To compute a score for a signature, attach new neighbors to the indicated
bonds of a central face, and attach enough leaves to each neighbor to give
it the specified degree. This realizes the local incidence pattern without
reference to any test grid. A direct network evaluation on this representative
supplies the table entry. Priority uses the score rounded to one millionth
and the sorted pair of source identifiers for ties. Native inference must
allow the whole frontier and deterministic argmax. Score equality is a
real-arithmetic statement. Numerical agreement of the two implementations
is checked separately.

Only faces within two edges of a deleted face can change score. With a
binary heap and lazy invalidation, the compiler in algofoundry/specialize.py
requires O(q log(q+1)) priority work for q complete faces, plus input
processing and emission. The fixed degree bounds the number of heap entries
added after each deletion by a constant. The table is derived only from
weights. It is not an external database of solved problems.

## Machine arithmetic

Fixed weights are checked using src/table.cpp with contraction disabled.
In each of four ordered bond slots, value zero means private, and a
nonzero four-bit mask describes which bonds of the adjacent face are shared.
An adjacent face must have at least one shared bond. The center mask is
determined by the nonzero slots. All 16^4 choices suffice, including
impossible neighborhoods. The first-round sum at each bond contains one
or two identical initial vectors. In round two there are at most two
vectors at a bond, so their order cannot affect ordinary finite addition.
The four summands entering a face can have different magnitudes. The
checker evaluates them in slot order and rejects if any rounded logit
differs within a signature. Finally, it compares all 70 exported entries
with an independent NumPy evaluation. Without this check the shortcut has
no bit-level promise for arbitrary weights or floating-point environments.
