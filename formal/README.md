# From one comparison to optimality on every finite forest

The kernel checks one exact transfer implication with
[Lean 4.19.0](https://lean-lang.org/doc/reference/latest/releases/v4.19.0/)
and its standard library. From the checkout root use

    python3 -I verification/lean.py

To select a particular installed compiler, pass `--lean /path/to/lean`.
The script keeps the compiled modules under a fresh `build/proof-*` directory.
Use `--out` to specify another empty destination. It checks the numerical
argmax of the published weight groups, checks that ten logits were copied,
compiles three modules and inspects ten declarations with `#print axioms`.
It generates a fourth module from the JSON fields. Lean checks equality
of the encoders and readouts, the two observed profiles, calibration and
the exact optimality statement for each deployed charge table. Changing
the anchor bit can still yield a valid proof. The verifier compiles that
alternative and requires its correspondence check to fail. A neighboring
false fork equality must also fail. No network or third-party Lean package
is used by the proofs.

* [Forest.lean](Forest.lean) defines a forest by first child and next
  sibling. A matching is specified structurally. Inside a component a
  node may use a child edge or the edge to its parent, but never both.
  Siblings may use the shared parent at most once. Optimality includes
  attainment and a bound on **every** such matching. The lemma `calibrate`
  takes a useful transition and a single total on a three-site path.
* [Contrast.lean](Contrast.lean) defines how a link relays a bit and how
  the two endpoints of a five- or six-edge link contribute proposals.
  If any fixed function of the resulting profile separates masks 6 and
  10, `comparison_to_optimum` gives the optimality conclusion once the
  counter is calibrated. `first_converse` and `misleading` cover two
  spurious pairs and the first encoder. This covers the two-junction
  construction. The [all-skeleton proof](../docs/edits.md) is a
  separate mathematical argument.
* [Accept.lean](Accept.lean) instantiates the result with the actual
  decoded operations from supervised, second-round and compact
  training. It proves that the XOR alternative passes the chain
  observation and fails at a fork.

The accepted declarations use only `propext` and `Quot.sound`, or no
axioms. The theorem statement concerns the specified finite state
grammar, comparison patterns, charge rule and forest matching semantics.
The JSON parser, Python gradient optimization, correspondence between
masks and source matrices, geometric triangulation, reduction from
addition circuits, native code and performance observations are not
formalized. Those components have separate executable checks.

## Certifying all optima under missing observations

[Audit.lean](Audit.lean) is independent of the forest development.
It formalizes the stopping rule and the counting argument for the
[minimum evidence study](../docs/minimum-log.md). Run the optional
check from the repository root with the same Lean release.

    python3 -I verification/audit_lean.py

The input consists of fixed first and retry paths, a function that
assigns failure bits and a set of disclosed observations. A successful
first attempt hides the retry. The same observation can occur at
arbitrarily many weights. For each fit, the retained and omitted task
lists are separate parameters. A sufficient log fixes the whole set
of minimizers, its cost, and each omitted loss at every minimizer.

* `exactStop` proves sufficiency and necessity of checking all the
  optimistic minimizers for complete trajectories, assuming only that
  an optimistic minimum is attained.
* `retained` forces the trajectories of every true minimizer.
  `rival` requires a strict integer gap at every losing weight.
* `upper` justifies granting a failure on each label whose success
  has not been established, to bound what a competing log could do.
* `combine` sums weighted rival demands against local allowances.
  `minimumSize` derives 1,272 from the stated demand, local surplus
  bounds, price and base count. Relaxing the summed allowance by
  three units admits an arithmetic counterexample. The runner checks
  that this change breaks the proof.

The six declarations depend only on `propext` and, for five of them,
`Quot.sound`. Lean does not read the trajectories or enumerate the
640 fits. The [separate reader](../verification/minimum_log.py)
checks those data, derives the 870 compulsory winning labels and
verifies the numerical inequalities used in the last theorem.
