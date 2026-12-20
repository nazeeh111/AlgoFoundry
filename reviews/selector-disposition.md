# Review of the learned selector

An internal Stack+ reviewer read packet
17fd68b3773244be25f2e7dcd41db13fd4178626a05bb6e0d37a8f9730220d40
with fork_turns set to none. The final return is preserved in
selector-review.md. This review covers the original study. The pair
proposed by the reviewer has separate computational checks.

* S1 accepted. We registered an additional fitting comparison at
  7bed8f0969a94b2a425b85b5159980c5cece6b6a before fitting the pair.
  The original generator, independent enumerator, scalar realizations,
  768 programs and 25 training trajectories support the new result.
  Both joint orders recovered a correct setting in five of five runs.
  We keep this separate from the original prospective evaluation.
* S2 accepted. The manuscript and documentation distinguish a single
  learned transition system from the two applications of its output.
  They state the information implicit in a negative answer and identify
  the final OR operation as supplied.
* S3 accepted. The independent verifier now obtains link lengths by
  traversing the matrices, finds even components by search and runs
  an augmenting-path matching. The baseline uses leaf deletion.
  The verifier compares the two results and the exact label criterion.
