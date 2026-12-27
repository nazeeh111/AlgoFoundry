# Sharp bounds for greedy dyadic blocking of two-dimensional arrays

[Read the paper](tiles.pdf) · [LaTeX with vector figures](arxiv.zip) ·
[Reproduction archive](source.zip) · [Commands](checks.txt) ·
[Proof review](../../reviews/tile-bound.md)

For a staircase of 111 cells with a budget of 128 slots, doubling
width first costs 62 entries. Doubling height first costs 63. Yet the
first move becomes stuck, while the second can reach 16 entries.
The paper determines how large this gap can be for every power-of-two
capacity, with and without ties. An exact search follows the boundary
of the layouts that fit.

This is a mathematical result from investigating a baseline used in
algorithm discovery. The derivation is separate from training. The
entry counts do not predict sparse kernel runtime.

Run `python3 -m algofoundry.dyadic_tiles 8` for the example. Run with
`128` to see a factor of 64. Use `--square` for an even number of bits.
The [formal component](../../formal/Tiles.lean) proves the column-pair
identity and the main arithmetic implication conditional on the geometric
bounds in the paper. The remaining arguments are written proofs.
