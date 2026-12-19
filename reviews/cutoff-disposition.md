# Sharp cutoff review

A Stack+ mathematical reviewer with a fresh context read packet
cc3062d4a6ee8c9810d451b97a2371e32ee0da1010b1ff79dc0c0eb75c09eaf7.
The report preserves the reviewer's observations in cutoff-review.md.

* R16 accepted. Every check uses strict inequality. The root must lose
  to another score. The wording now explicitly excludes a unique winner.
  The regression test constructs the stated table and confirms the unique
  maximum at the 27-vertex example, with costs 48, 38 and 39.
* R17 accepted. State explicitly that the verifier reconstructs adjacency
  from the incidence rows and enumerates cycles.

The proof concerns cardinality in the conflict graph, unweighted sharing
with both-row commitment, a full frontier and recomputed signatures under
all ties. The subsequent transfer study was outside this review.
