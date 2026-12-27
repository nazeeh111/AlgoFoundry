# Review of the dyadic layout bound

A fresh same-family reader checked the written proof, both search
implementations, finite enumeration, test suite and recorded results.
The seven-file packet had digest
`99f068e665c8732e7c3adf1e7ae1ac08276c600f3f5b34618d3ec272d5e8ff35`.
The reader reported no counterexample or substantive gap.

The reader separately used row bit masks and recursive branching at
every tie. The reported aggregate counts agreed on 65,535 subsets of
the four-by-four grid and 184,755 lower sets of the ten-by-ten grid.
The review also checked 46 witnesses by direct coordinates. The reader
did not execute our binaries. Its finite checks and proof review do
not establish bibliographic priority.

Two clarifications followed. Exponents are nonnegative integers.
The equality counter in the [output](../results/tiles/bounds.txt)
refers only to the square-root bound on lower sets. The argument
now gives the additional substitution in the even-bit case and
accounts for all smaller capacities.

The later [Lean file](../formal/Tiles.lean) proves the alternating
sum identity on adjacent column pairs and the arithmetic bound
conditional on explicit geometric facts. The reader reviewed the
written mathematics before this extra formal check.
