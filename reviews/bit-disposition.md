# Precision result review and replay

The [internal review](bit-review.md) used a fresh context and
a 19-file packet. It found no mathematical counterexample. Two
findings were accepted.

1. The first packet used a single concrete grid in addition to
   summaries. The expanded snapshot
   `8f26df88c85cf699e6cdf702820c70c04dfed6b5f53aa5b789130f805234eca1`
   includes the real certificates, all 20 input records, the prior
   fixed-gain case and a record of its independent enumeration.
   From a new directory, the lead built the rectangular C++ checker
   from snapshot bytes and used only snapshot inputs for the bit
   replay. It verified all 999,882 interpolation supports and
   276,369,817 integer candidates. The Gaussian arithmetic and the
   explicit degree-eight dual and factored witness also passed.
   The earlier fixed-gain feasibility calculation is separately
   covered by the complete independent 99-case verification.
2. The limit at a critical scale is taken over pairs of widths and
   powers of two. The proof now names the subsequence and exhibits
   such a sequence for every positive limiting scale. The exponent
   statement itself is for every sufficiently large integer width.

This records a bounded reading and a subsequent computational check.
No external peer review is claimed.
