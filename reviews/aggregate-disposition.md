# Review of the learned final operation

A fresh Stack+ reviewer with fork_turns set to none examined packet
bca508beaf72a9d228980cfcb4fb5fc3861c0a4acee98ce5c56578366e543d67.
The original response is in aggregate-review.md. The trial's full
matrices, computation of optima and 6,720 updates have a separate
standard-library replay in verification/aggregate.py.

* A1 accepted. The first printed row incorrectly gave ten where
  eighteen one-bit arrivals are required. Corrected the two columns
  in docs/fold.md and the paper. The new tests/test_manuscript.py
  compares all sixteen triples directly against the recorded tallies
  and checks both row totals. The underlying data, architecture and
  proof conclusion were unaffected.
* A2 accepted. A separate search uses the trained, shared grammar.
  The four-junction chain has 48 identifying pairs and the nominated
  masks leave two shared settings but twelve unrestricted ones. The
  four-versus-five scope is explicit in both the paper and docs/fold.md.
  No fitting or release checkpoint was changed in response.
