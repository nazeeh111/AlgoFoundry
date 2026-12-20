# Can a learned counting algorithm design a graph test?

A scanner learned to compare box counts. Reversing it generated two
examples that distinguished the four correct unbounded programs from
76 remaining shortcuts. None of the 1,250 original source inputs could
make that distinction. We then asked the same generator to construct
two graphs on which **all** small or insufficiently branched tree
tests give identical results.

The transformation transferred. On seven higher orders outside the
source labels, the early and clipped generators found no valid solution.
The trained inverse found one on all seven. A hand-coded difference
operator matched every unrestricted trajectory. A small search over
unequal steps tied or beat the trained generator on every order. An
independent mathematical optimization developed during the trial
improved two of those scores. We cannot attribute those two improvements
to the learned weights.

[Source experience](scan-source.md) · [Counterexample training](scan-extension.md) ·
[Target design](scan-target-plan.md) · [Code freeze](scan-freeze.md) ·
[Graph theorem](scan-graphs.md) · [Optimality proof](scan-optimum.md)

## One input, two tasks

The input is a signed histogram x of two populations of boxes.
If the first nonzero difference occurs when choosing k objects inside
one box, then the polynomial of the frequencies has a root of order
k at one. The learner is not given this fact. On the training inputs
it identifies a signed accumulation update. Each zero-output pass
removes a factor of one minus the variable. Solving the learned local
equations in the opposite direction generates new pairs of populations
that are difficult to tell apart.

The graph construction translates this cancellation into a lower
bound on tree size. It is a separate analytic contribution. In each
module a tree must combine k input signals to produce the first
variation at the output. The terminal grouping then makes that
variation observable in the total homomorphism count. At k=10 the
smallest tree test after three modules has 2,445 vertices and needs
a vertex of degree 11. This order and degree hold for every valid
profile at the specified k. Fewer vertices per module means smaller
graphs requiring the same test.

## Registered experiment

The frozen seed is `95294edfedfdf6d86d2a47b2583c1113f859abc7`.
A width r admits r+1 bins. Each method chooses r between k and k+6.
The entries below are vertices per module including any common padding.
A dash means no valid proposal. The seven bold orders exceed every
observed subset label. The other orders are mechanism checks.
Use the [raw records](../results/scan-search/) for the initial and
third checkpoints, which had no usable inverse. The first and second
checkpoints coincide. The fourth and fifth, guard removal and the
unbounded expanded fit have identical inverse code, so each such group
shares one measured trajectory.

| k | Impulse | Early (1) | Clipped | Direct | Trained | Adaptive | Unequal steps | Exact, later |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 8 | 20 | 8 | 20 | 8 | 8 | 8 | 8 |
| 3 | 14 | 36 | 14 | 48 | 14 | 14 | 14 | 14 |
| 4 | 24 | 174 | 24 | 98 | 24 | 24 | 24 | 24 |
| 5 | 42 | — | 72 | — | 42 | 42 | 42 | 42 |
| 6 | 76 | — | 234 | — | 76 | 76 | 76 | 76 |
| 7 | 142 | — | — | — | 142 | 142 | 142 | 142 |
| **8** | 272 | — | — | — | 272 | 272 | 272 | 272 |
| **9** | 530 | — | — | — | 360 | 360 | 360 | 360 |
| **10** | 1,044 | — | — | — | 1,044 | 1,044 | 810 | 592 |
| **11** | 2,070 | — | — | — | 2,070 | 2,070 | 2,070 | 2,070 |
| **12** | 4,120 | — | — | — | 4,120 | 1,984 | 1,984 | 1,984 |
| **13** | 8,218 | — | — | — | 8,218 | 4,896 | 4,896 | 4,896 |
| **14** | 16,412 | — | — | — | 16,048 | 14,780 | 14,780 | 13,196 |

The learned generator and analytic counterpart enumerated latent
arrays with entries from −3 through 3. Direct sampling used random
balanced signals. An adaptive optimizer was given the known analytic
map and a population of 24 latent candidates with larger coefficients.
The unequal-step control tested products of k factors of the form
$1-z^a$ with positive integer exponents summing to r. This includes
the impulse at r=k. Its search is over integer partitions, not over
the supplied coefficient box. The last column uses certified integer
intervals at the same widths, with no coefficient box. All methods
were scored on the same histogram and padding criterion.

### What the contrast identifies

The trained transition and the extra measurement phase have different
effects. The original fourth checkpoint alone implements a correct
unbounded scanner. The expanded learner already uses its coefficients
after the source phase, but has a saturation bound of four. Its inverse
cannot realize partial states beyond that bound. The graph request
supplies k, so none of the inverse runs uses the pass cap to reject
a task. Removing both guards by hand reproduces the final fit. The
extra examples establish which guard settings survive in a larger
class. They confer no improvement over the original unlimited solver.
No claim of superiority to a general-purpose autonomous agent follows.

## Work and independently checked outputs

Each budget-matched arm made 960,799 attempts per k including duplicates
and rejected inversions. The counterfactual models have different priors.
An invalid inversion can cost much less than testing a complete proposal.
The number of attempts is a common resource, with CPU reported separately.

| Distinct measured arm | Attempts | Valid | Child CPU seconds |
|---|---:|---:|---:|
| Initial | 12,490,387 | 0 | 0.371 |
| Checkpoint 1 or 2 | 12,490,387 | 2,566 | 1.529 |
| Checkpoint 3 | 12,490,387 | 0 | 0.384 |
| Clipped | 12,490,387 | 243,208 | 0.661 |
| Trained inverse | 12,490,387 | 11,557,650 | 3.747 |
| Direct | 12,490,387 | 13,259 | 1.626 |
| Adaptive with analytic map | 12,490,387 | 12,351,054 | 4.917 |
| Analytic inverse | 12,490,387 | 11,557,650 | 3.689 |
| Unequal steps | 365 | 365 | 0.073 |

[Recorded solver CPU](../results/scan-search-costs/) sums to 17.00 seconds.
The driver used another 1.23 and elapsed time was 623 seconds. Source
induction and expanded acquisition used 2.14 and 1.31 CPU seconds.
The later interval search took 0.26 CPU seconds given the observed
ceilings. The first graph construction and count run used 9.84 CPU seconds,
and the later improved pairs 5.49. These figures exclude compilation,
development, independent verification and the extra unrestricted-width
enumeration. No remote inference or parallel GPU training was used.

The [search checker](../verification/scan_search.py) recomputes the
entire unrestricted inverse box using repeated array differences, ignoring
sign twins only after accounting for both. It also checks recorded
winners, trajectories, proposal budgets and hand-rule equality. It does
not replay the adaptive random stream. That is tested by running the
frozen C++ engine again. The [second graph implementation](../verification/scan_graphs.py)
reconstructs all 39 original and six later graph pairs from the opposite
side of each incidence. It checks adjacency digests, balance, connectivity,
equitable partitions and the full witness counts. It tests both mixed
edge maps on a filtered basis for the lower bound, checks the low-degree
closure and replays every stored search expression. For six pairs the
original search used actual host vertices. A further check on class
representations covered 21 pairs, including the smaller ones.
The [interval certificates](../results/scan-bound.json) cover 91
widths. A separate [population enumeration](../verification/module_rows.py)
covers all widths in the same construction through k=7.

These experiments concern exact integer observations. Their verification
does not address noise or graph classes beyond the specified construction.
The bridge was proposed after seeing a different graph family. The
broad neural study remains negative.
