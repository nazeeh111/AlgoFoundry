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

## When evidence changes a learned measurement order

[TeachingOrder.lean](TeachingOrder.lean) is a separate development
for [the 30-record intervention](../docs/teaching-order.md). It uses
the same Lean version and requires only the standard library.
From the repository root run

```sh
sh tools/check-proof-map.sh
sh tools/check-teaching-order.sh
python3 -I verification/order_lean.py
```

The first two commands reconstruct the finite numerical evidence.
The third accepts `--lean /path/to/lean`. It checks eight general
implications and generates a second module with five arithmetic
declarations using the released certificates. All thirteen declarations
use at most `propext` and `Quot.sound`. A negative test replaces
the 29 accompanying records with 28. Lean must reject the strict
inequalities because a training tie remains.

* `interval` and `canonical` propagate optimum costs, the inclusion
  of optimizer sets, and a fixed tie order from the two endpoints
  of a monotone interval.
* `oneRow`, `attainable` and `discount` prove the unit-price capped
  relaxation for a list of candidate examples. `teachingFloor`
  uses the strict improvement needed to rule out an undesired
  optimum, even if that optimum only ties.
* `repaired` takes as hypotheses the three bounds on program
  classes, tightness on the selected examples, and the old-cost
  extremum at an upper library. It proves optimality and membership
  of every retrained winner in the original set. `transfer` carries
  any common old upper bound over to deployment.
* [The bridge](../verification/order_lean.py) reads the two independently
  checked numerical reports. It checks the two lower-bound arithmetic
  steps and the three regions' strict inequalities at the stated size.
  It checks the inventory of theorems and axiom dependencies as well.

The physical sensors, proof generation, selected examples, optimizer,
classifier of initial actions and the finite dynamic programs are
outside the Lean kernel. These are conditional proofs. The
[numerical verifier](../verification/teaching_order.py) checks
the finite inputs by an independent computation.

## Exact selection of a Rice parameter

[Rice.lean](Rice.lean) proves the two continuation equivalences used
in the [streaming study](../docs/rice-space.md). A block has a fixed
length and symbol width. The Lean parameter `b` denotes the largest
candidate shift, so the symbol width here is `b+1`. Run
`python3 -I verification/rice_lean.py --lean path/to/lean` with
the 4.19.0 toolchain. Use `sh tools/check-rice.sh` separately for the
state cardinalities, rankers and native checks.

* `correct` shows that the first shift where the gain from raising
  the parameter no longer exceeds the block length is a minimizer
  with the smallest shift among all minimizers.
* `capacity` and `realize` bound and attain each possible amount
  of suffix information at one comparison. `merge` checks the
  coordinatewise combination of two clipped summaries given valid
  block capacities.
* `leastStates` proves equivalence on every possible suffix if and
  only if the clipped prefix differences agree. `jointStates` adds
  observation of the payload length. It requires exactly one more
  equality, the quotient sum at the zero-padded optimum.

The checker inspects all 24 printed declarations and allows only
propositional extensionality, classical choice and quotient soundness.
A negative test must fail for the larger parameter on a price tie.
The proofs do not verify the Python counting recurrence, asymptotics,
specific finite counts, native bit packing or timing experiments.

## Dyadic tiles

[Tiles.lean](Tiles.lean) proves an arithmetic implication used in the
[layout bound](../docs/dyadic-tiles.md). Successive pairs of columns
carry their actual and vertically rounded heights. The first lemmas
prove an alternating sum identity and two padding inequalities.
The result named `staircase` converts the geometric hypotheses at the
first departure from an optimum into the integer inequality
$8G^2\le B J^2$. Here $G$ and $J$ count occupied greedy and optimal
tiles, and $B$ limits allocated slots.

The interpretation of the column pairs, existence of that departure,
geometric estimates on row counts and remaining slack, sharper
odd- and even-bit constants, and the witnesses are written proofs.
The separate checker verifies the stated dependencies of all eleven
Lean declarations using version 4.19.0. From the repository root run
`python3 -I verification/tile_lean.py --lean /path/to/lean`.
