# Can a tie reverse a transfer result?

**Yes, for both lookups.** On the 1,815 balanced-only paths,
two historical lookups costing precisely 4,497 on their training
sample and using exactly 218 threshold cuts achieve **3,699**
and **4,256**. Both are optimal on the training sample even
against arbitrary adaptive decision trees with the same read access.
Their costs bracket those of every optimal one-comparison program,
which range only from 3,706 to 3,709.

This is a deliberately retrospective test. The two extremes are
chosen with knowledge of **all** of the other sample. Neither is
a deployment result. The question is what training optimality
and the minimum number of thresholds can certify about transfer.
The [simpler experiment](read-memory.md) moves only cuts within
the fitted gaps. Here all orders, training partitions and legal
integer thresholds are allowed.

| Training | Evaluation | Canonical lookup | Same orders and partition | All smallest optimal lookups | All optimal one-comparison fits |
|---|---|---:|---:|---:|---:|
| Historical | Balanced only | 3,843 | 3,769–3,963 | **3,699–4,256** | 3,706–3,709 |
| Balanced | Historical only | 4,231 | 4,129–4,394 | **3,927–4,885** | 3,932–3,956 |

The ranges give attained endpoints. Not every intermediate integer
need be attainable. The two complete schedules have the same 639
tasks and 345 common paths. The comparison after removing the shared
paths concerns 553 or 634 tasks and the actual path frequencies within
each sample. The [matched comparison](read-memory.md) checks 548
common tasks for the canonical fits. The present calculation concerns
the raw path-weighted totals.

## Exact extrema without enumerating whole tables

Fix the source first index. The [lower certificates](read-memory.md)
force index 2 and give an attained bound $b_v$ for each value group
$v$ on the source. Sort the union of distinct source and evaluation
values. Ties go together. Any relevant threshold can be represented
by a gap in this merged sequence. Changes entirely outside these
values have no effect.

For an interval of values, compute the cheapest common suffix on
the source after index 2. Propagate the lowest and highest evaluation
costs **among those source minimizers** in the same subset recurrence.
At acquired set $S$, a transition buys one index. It adds the numbers
of unfinished source and evaluation paths in the interval. Both counts
are differences of two precomputed cumulative sums at $S$. Minimize
source first. When source costs tie, retain both extremes of the
second cost and their witness transitions. The full mask terminates
even on a path that never had a proof. Include the initial read on
all records.

An interval is admissible exactly when its minimum is the sum of
the $b_v$ in it. Every source-optimal table must have this property
on every interval, since no other interval can compensate a deficit.
Any subinterval of an admissible interval is also admissible. Its
records inherit the common order and can never do better than the
sum of their own lower bounds.

### Locate the possible cuts

Suppose $K$ intervals are necessary and sufficient. No interval
can be empty of source records, since removing that interval
would preserve the source cost with a smaller table. The longest
admissible leading interval is the latest possible first endpoint.
Repeat from there to give the latest possible second endpoint, and
so on. Inductively, any other cover that reaches farther at step
$i$ could have its last interval truncated on the left to extend
the greedy cover farther. This contradicts maximality. Symmetrically,
the reverse greedy scan gives the earliest possible endpoints.
Both scans require $K$ intervals.

Retain every gap between those two bounds at each position. Start
at gap zero and end at the number of distinct values. For consecutive
layers, join two increasing gaps if the interval they delimit is
admissible and contains training records. Weight this edge by its
pair of conditional evaluation extrema. Shortest and longest path
sums give the desired endpoints. Every eligible table induces a path,
and a path can combine its interval orders independently. The
[implementation](../kernels/memory_range.cpp) backtracks concrete
programs. Their training and evaluation totals are checked by executing
the resulting lists on all paths.

For $n$ rows, $p$ distinct first values, $d$ measurements and $E$
candidate edges, the recurrence after sorting takes
$O((n+K\log(p+1)+E)d2^{d-1})$ time plus reading the supports.
It stores $O(p2^{d-1}+pK)$ cells. These are word-operation bounds.
The finite implementation checks input and count limits. It computes
the two complete transfer intervals here using 4,156 and 814 edge
comparisons. Very large sensor menus can make this form of exact
analysis impractical.

### Check using the opposite direction

The [independent program](../verification/memory_range.py)
starts from disjoint impossible intervals certified by the earlier
reader. Every minimum table has to spend exactly one cut in each.
A backwards pass raises the lower end of each range by testing
source feasibility. The reader works forward over purchases
with integer objective $M c_\mathrm{train}\pm c_\mathrm{other}$,
where $M$ exceeds the full evaluation budget. This independently
recovers both extremes and replays all four supplied tables.
For the one-comparison programs, the source proof excludes
alternative first reads and delayed splits. The two historical
and three balanced partitions of the merged data in the respective
optimal gaps can be checked directly.

[Historical witnesses](../results/memory-range/stage-5.json) ·
[Balanced witnesses](../results/memory-range/balanced.json) ·
[Audit](../results/memory-range-check.json) ·
[Measured costs](../results/memory-range-time.json)

Run the complete test with a C++20 compiler and the verification
Python environment.

```sh
sh tools/check-memory-range.sh
```

This includes literal enumeration of the cuts and suffix orders on
small cases, training-optimum checks, both target extrema, and
product-integer bounds. The original native search and a second
execution produced byte-identical programs. The reported CPU costs
include the solver child process. The [new-domain sensitivity
diagnostic](read-sensitivity.md) is a separate question.
