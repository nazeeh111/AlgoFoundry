# Can an early exit preserve the speed of ordinary propagation?

The first [restricted-query study](edits-eval.md) found a useful division
of labor. On 65,536 nodes at eight cuts, full scanning took 115 to 533
microseconds of median CPU time. The static index took 5.75 to 14.72.
Ordinary incremental propagation took less than 1.4 microseconds in
four families, but more than 195 on brooms and paths. At n/4 cuts
the scan won on all six. These results motivated a follow-up.
This dispatch rule is designed by hand. It is not another learning claim.

Keep the original measurements. Use new batches drawn from this commit's
full revision as a random seed. Test the six families again at 65,536
vertices. Include two additional families on 65,535 vertices. Each is
a comb with a spine of n/3 vertices. Attach two more vertices to each
spine site. In the long-propagation family attach the vertices in
series, so that an intact side path has no available root. In the
mixed family choose independently at each site between the series case
and attaching two leaves, with equal probability. They are adversarial
and favorable cases by design. Do not treat the timings as a general
distribution. Use 64 queries each at 1, 2, 8 and 32 cuts, and eight
queries at floor(n/4), using uniformly sampled distinct edges. Count
the preprocessing cost, timing and storage of the repeatable index.

Use these fixed rules. A singleton goes to the precomputed index.
Use a full scan if n is at most 8k times the bit length of k, where k
is the number of cuts. Otherwise try direct propagation. After 4k
distinct dirty-node visits, restore scratch state and restart in the
sparse index if work remains. Report which route actually finished.
The expected benefit is to approach the better algorithm in each
regime while bounding update work on long sensitive branches. An
additional O(n) mutable workspace is allowed per active worker.

Compare with the same scan, incremental and sparse routines on the
same inputs. Include a stronger incremental control which jumps across
every unary chain using alternating cancellation, stopping at intervening
cuts. That method should be strong on paths. It cannot skip internal
spine vertices with side branches. Include singleton lookup. Use
independently verified answers, warm-up, at least nine interleaved
rounds, one CPU thread, CPU and elapsed time and all raw rounds.
Keep each paired comparison even if slower. No parameter search
over the new timings or retrospective replacement of the original
results is allowed in this comparison.
