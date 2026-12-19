# Training lock

Freeze the following before generating the held-out masks. All configurations
use one CPU worker. The main artifact is the final checkpoint of seed 101.
The other four seeds measure sensitivity. No seed will be replaced on
performance grounds.

* Use only one-dimensional single-output single-input filters. Use the fixed
  256 dense, 864 sparse and 384 echo tasks in algofoundry/experiment.py.
  Canonicalization removes translation and reflection duplicates.
* At each nontrivial state, try up to 12 eligible contractions. Complete
  each by frozen argmax of the entering checkpoint. The next state follows
  that policy with probability .5, a minimum-cost continuation with .3 and
  a uniform eligible draw with .2. Exclude equal-cost decisions from updates.
  Replay all phases so far, optimizing listwise cross-entropy with Adam.
  Reset optimizer moments between phases. No test-time gradient or retrieval.
* Use seeds 101, 211, 307, 401 and 503 in order. Keep initial, dense, sparse
  and echo checkpoints. Save full counterfactual training records. Test
  random cost permutation, matched updates with the first batch repeated,
  all accumulated data in a single final fit from initialization, and matched
  updates with the last batch alone. All ablations condition on the same
  main-policy experience and need not reproduce their own behavioral states.
* Earlier development involved spatial examples, disk and jagged shapes,
  small untrained grid fixtures, random scalar filters and network probes
  on abstract neighborhoods. The final split must not score any of them.
  Grid structure was known at design time. This is a model-level holdout.
