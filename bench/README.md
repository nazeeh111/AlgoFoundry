# End-to-end reductions on a fixed plan

Run `python3 -m bench.run --out build/bench` after `make` from the repository
root. This regenerates plans from the nine external masks in the sealed
evaluation, builds the kernel and records time per half-sweep. The coordinates
are real land/ocean geometry. Fields are deterministic synthetic data.
Every output is checked on zero, maximal, small-alphabet and random inputs.
Only the random field is timed. Indices are permuted by the locked protocol.
Different locality, code generation and hardware can change the result.

All five plans use one C++17 indirect gather loop with arity-specialized
row reductions and balanced four-way reduction. They differ in which
two-input results are computed in advance and read twice. There is one
shuffled warm-up round and 11 interleaved shuffled rounds. Each measurement
repeats the half-sweep max(4, floor(40000 / edges)) times, collecting a value
after each pass. No timing of discovery, allocation, sorting, plan input
or validation. Scratch bytes mean live temporary field storage needed by
that plan. To avoid allocation effects the harness preallocates room for E
temporaries for every plan including direct. The timings are CPU and wall
time ratios of separate medians. Single machine, single thread, high load.

The two operations are independent addition of 32 unsigned lanes modulo
2^32, and the largest eight elements of multiset union. The second combines
two descending lists, keeping multiplicities and taking the left side first
on ties. It is associative since discarding items below rank eight cannot
affect the top eight of the union with another multiset. The reference sorts
the entire concatenation. The lower bound in the paper is for unrestricted
integer inputs and addition-only circuits. It does not imply optimality in
a machine model with overflow or access to comparison, SIMD or multiway
selection. This experiment isolates the effect of schedules within one
implementation.

## Falsification run

After seeing the binary-merge result, we added a stronger direct routine
for rows of three or four sorted lists. Keep the two maxima for two pairs
and refresh only the winning pair. A missing fourth input contributes zeros,
which cannot alter the eight largest unsigned values of three full lists.
This fused tournament is used for the residual rows of every plan.
For comparability, the sum routine is identical. Each round now repeats
max(8, floor(640000 / edges)) times, with 11 recorded rounds. The combines
column still counts equivalent binary operations in the original schedule,
not comparisons in the tournament.

    python3 -m bench.run --extended --out build/extended

The initial binary run is archived at commit 261eb29. There are no
timing-based exclusions in either run. Compare within an invocation.

## Changing fields

The stronger comparison reversed the regional result. To test the effect
of repeating the same field, interleave both kernels and all five plans,
changing the input every sweep. For each of 11 rounds after warm-up draw
a fresh stream of sorted lists, using between 4 and 96 fields per stream.
The same stream goes to every implementation and plan. Each output in
every measured sweep is checked against the concatenation-and-sort
reference, outside timing. Compare both kernel pairs and the fastest
of their median CPU times for each plan. Smaller comparisons use shorter
timed intervals. This is a diagnostic, with no model changes.

    python3 -m bench.stream --out build/stream
