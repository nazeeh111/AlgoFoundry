# Review of the retained-state result

A fresh reviewer read packet
`74268f427fb247bb023ac1ad7afb683573bc2c1368a318c1170260ceb1a918ee`.
The review used the specified documents, code and computational records.
It did not include literature priority or execution of the native and
formal programs.

The reviewer independently recomputed all 65 layer sizes by propagating
paths forward and counting which paths admit a smaller translated
representative. Both peak counts agreed. The review also checked 920
width increments, 1,375 state round trips and 38,145 merge results on
small inputs.

Two findings changed the implementation.

1. **Retention ends before the last output.** The original profile
   took the maximum over all layers. For two inputs of two bits the
   joint counts are 1, 4 and 7. Remembering the first symbol takes
   only two bits. The receiver may emit the answer on the last
   arrival. The profile and independent checker now take the maximum
   over nonterminal layers, recording the terminal count separately.
   The 64-symbol result is unchanged because both maxima occur at
   position 32.
2. **Return-field order.** The Python public answer used the opposite
   pair order from the formal and C++ interfaces. It now returns
   parameter followed by bit count. The input [3] has answer (1,3).
   Internally a minimizer may sort pairs in cost-first order.

[Regression tests](../tests/test_rice_space.py) cover both findings.
The [native checker](../verification/rice_words.cpp) exercises all
one-symbol 16-bit inputs, including 3, against independent direct
evaluation. It also reports the physical sizes of the public tables.
The [formal checker](../verification/rice_lean.py) tests the public
theorems and rejects a deliberately incorrect tie-breaking example.
