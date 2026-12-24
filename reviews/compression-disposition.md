# Uniform approximation and certificate cost

The Stack+ reviewer `compression_review` worked from the packet
in a fresh context with `fork_turns=none`. This is a bounded internal
review, independent of the implementation context. The mathematical
claim and its limitation to an objective oracle in higher degree
were retained. The reader's own controls and the project tests
are separate checks.

**C1. Accepted and repaired.** Before forming an integer gain,
the reader now requires depth at most the smaller of $2N+10$ and
$3\,\mathrm{bitlength}(N)+11$. The last section of
[the derivation](../docs/compressed-objective.md) proves the second
bound by evaluating the orthogonal expansion at site one and
rounding the real optimum. It also bounds the rational sizes from
the breakpoint and its median ordinate. The parser accepts only
bounded integer or integer-ratio text. It checks the two fields
against those bounds and rejects exponent syntax before arithmetic.
The CLI has an adjustable numerical precision budget. Numeric p
is an explicit cost parameter. The new tests include the reviewer's
high-depth modification, hostile exponents and a huge requested
precision with an inadequate truncation. The proof inequalities,
filter generator and evaluation schedule are unchanged.

The original timed panel began at
`e45294a858c0f571e1fb55659a42301f5cb588f5`. Its input records and
timings retain the original reader digest. Reproduction verifies
the generator hashes, carries this one reader change explicitly
and rechecks every proof with the corrected reader.
