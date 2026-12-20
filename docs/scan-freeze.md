# Frozen inverse search on the graph family

Use the full first commit containing this file as the seed. This freezes
the [design](scan-target-plan.md), the numerical source fits, the
[compiled generator](../kernels/scan_search.cpp), [driver](../algofoundry/scan_search.py)
and [graph builder](../algofoundry/scan_hosts.py). Training and the
source-only control tests are public. For calibration we checked the
supplied histograms `[1,−2,1]` in one and two modules. Generic raw
search gave minimum tree orders 9 and 21. No optimization, random draw
or target search was run before this freeze. These two counts are
development evidence.

For each k=2 through 14, run one worker. Enumerate the seven width
budgets in increasing order. Within a latent width enumerate
lexicographically. Ordered checkpoints at 1, 10, 100, 1,000, 10,000,
100,000 and 960,799 attempts are diagnostic. The primary endpoint is
the smallest number of vertices per module at the full budget. If no
candidate is valid the arm fails, with no imputation. The first six k
values can reuse training orders and are reported separately from
orders above seven.

- The inverse compiler supports the actual selected transitions. A
  constant local output has no unique preimage. The absolute-value
  checkpoint has none at the first site because for initial state zero
  and output minus one there are three inputs, for smaller outputs two,
  and for all other outputs none. The linear checkpoints solve each
  equation exactly. An output on a saturation boundary has multiple
  preimages. Inverse generation never checks the pass cap.
- Identical coefficients and saturation limits share a run. The analytic
  competitor expands the binomial stencil on each latent array. Require
  the two unrestricted trajectories to agree after ignoring method name.
- The direct control draws entries one through r uniformly from the seven
  small integers by reduction of a 64-bit pseudorandom word modulo seven
  and sets index zero to make the sum vanish. The adaptive optimizer has
  the true analytic stencil. It retains up to 24 validated latent vectors
  per width, starts with an impulse and Pascal coefficients, and uses
  tournaments, coordinate changes, reflection, crossover and restarts.
  It may reach entries of magnitude 32. Each has a different deterministic
  stream per k from the freeze identifier. There is no seed sweep.
- The unequal-step baseline enumerates all integer partitions of r into
  k positive parts and multiplies the corresponding finite differences.
  It and the single impulse are cheaper, unmatched hand controls. Log
  CPU and elapsed time for each launched solver and the full driver,
  with compilation and graph checks separate. A resumed run must match
  the input digest and retains only complete case files. An outcome
  change or a failed attempt will be disclosed.

For each k construct every **distinct globally best** direction across
the methods at one, two and three modules. Evaluate signed amplitudes
using ordinary rooted maps on a quotient checked against every vertex.
Also evaluate full-graph counts up to 256 vertices per host. Apply the
generic span search without quotients up to 40 vertices per host, and
on checked quotient representations for every one-module case and
all cases through k=4. Store all graph digests and compact witnesses.
Independently test construction, orientation, degree, endpoint padding,
witness order and exact objective. No result is a proof of optimality
over arbitrary graphs.
