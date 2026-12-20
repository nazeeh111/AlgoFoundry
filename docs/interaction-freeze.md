# Larger evaluation of the five-measurement learner

The [first plan](interaction-plan.md) preceded fitting. The release
containing this file freezes the fit outputs, learner, compiler and
input generators before running the following larger tests. Use the
40-character commit that first added this file as the random seed.
Synthetic shifts and timings use the separate size domains defined
in [interaction_inputs.py](../algofoundry/interaction_inputs.py).

The development measurements were paths of orders one through four and
a four-site star. The distance sum gave 20 on a five-site path where
the fit gave 41/2. A separate repair refit used 19 measurements. The
small cases and lake regression have already been seen. All 3,899
rooted shape and mark combinations per task through order seven and
the 568 lake regression records are included. Rooted shapes are
unlabeled, not uniform random labeled trees. Different mark assignments
are counted even when a symmetry exchanges them. Reruns repeat all
fits and the independent arithmetic checks.

## New shifted cases

Use nine families and sizes 31 and 127. Six existing shapes are
supplemented by stars, a spine with random bristles and disconnected
parts of a uniformly labeled tree. Permute labels, shuffle edges and
use three root choices, reversing sibling order on the second. Make
seven sets of physical marks per case. Use zero, one, two, three, five,
half and all edges. Reuse marks across orientations. These give 378
evaluations of each task and arm, including 126 distinct generated
physical cases before accounting for any symmetries. Report counts
and orientation failures. No random-sample significance test is planned.

Use the frozen width-three fit for all five tasks. For distance also
report the separately frozen four-coordinate repair, without discarding
the failed fit. Execute the earlier two-coordinate fit, retraining,
ordinary-edge substitution, a cyclic exchange of marked maps and the
ordinary path reconstruction with direct marked supervision. The
exchange is a destructive check, not an independently optimized
baseline. Enumerating all three unrooted path probes with their
two- and three-way gluings takes ten ordinary queries in this
implementation. Fitting its symmetric marked matrix takes six more
scalar answers, here implemented with two oracle evaluations per
answer. This particular classical control is not claimed optimal.
A formula with the same rank promise can reconstruct the same answer
from the same five observations. All runs use a single forward
evaluation per question. Report earlier learning costs separately.

For independent verification use minimum covers or the signed hull
test for matching, connected subtree coefficients for expected matching
and the mixture, and explicit endpoint paths for pair quantities.
Use exact scalar arithmetic. The analytic expectations are equality
for the four low-rank targets and the expanded distance model, with
test failures for the other distance fit. No superiority is assumed.

## Timing and work

Use the same nine families at 128, 1,024, 8,192, 65,536 and
262,144 vertices. For each input generate signed integer weights from
minus 97 to 97, setting root weights to zero. Compute all first effects
and the product by the distinct-edge matrix. Include validation,
allocation and numerical work, excluding input construction, compiler
build, output printing and answer checks. Retain one warm-up and
eleven interleaved measured blocks per method. Record per-block CPU
and elapsed nanoseconds and counts. Report medians separately.

Compare the generated projection with direct matching counts on all
45 cases. For the two smallest sizes, also recover columns explicitly
by rerunning the singleton algorithm once per edge. This is quadratic
and uses only linear storage. Verify all timed answers outside the
clocks and independently reproduce the saved row digests. The
relevant comparison is with the linear baseline. A gain over the
quadratic algorithm alone is insufficient evidence for a timing lead.

This is an execution-cost study. All input families and the
architecture are human choices. Exact rational wall times can differ
greatly from machine integer times. Do not attribute the derivation
of the projection, the choice of rank assumption or the two-sweep
compiler to gradient descent.
