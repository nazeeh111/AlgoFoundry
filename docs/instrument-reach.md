# Which errors require a different formula?

A trained policy missed the [transfer criterion](instrument-plan.md).
Could a different choice of equally good weights have passed it? On these
960 cases **even an oracle that can choose a different optimal policy for
every task, see both outcomes and submit the better formula first cannot
pass**. To make the primary decision possible, a designer would need a
passing formula outside that pool on at least seven ray cases and one
moment case. These are necessary coverage targets. An actual search
procedure may need many more changes.

The distinction matters because loss alone is a poor guide to the next
experiment. The oracle costs 58 on rays, beating a strong fixed beam's
60. Their pattern of errors still fails the original grouped comparison.

[Original decisions](instrument-results.md) ·
[Additional census questions](instrument-sensitivity.md) ·
[Joint distribution](../results/instruments/sensitivity.json) ·
[Exact correction counts](../results/instruments/reach.json)

## Scope and exposure

An optimal policy here means a minimizer of fully observed loss on the
816 training tasks in the declared class of one descriptor cut, two
rounding procedures and integer translation parameters. The
[source calculation](../results/centering/optima-check.json) enumerated
all optimal regions before the test. These minimizers need not be
reachable under every adaptive training history. They do include the
released weights. The constant reference minimizes source loss under
the additional constraint of using one procedure and translation on
all tasks.

The original protocol specified the range calculation. The primary
scores were known when we specified the joint response census. We
added the oracle and correction analysis after inspecting that census.
They are finite post-study calculations. None changes the tested weights,
supplies a deployable actor, or provides a new significance test.

## Exact ranges across training ties

The entries are the smallest and largest number of failed submissions
over a whole group. One policy must serve the group. Different columns
may use different extremizers.

| Training tasks | Ray | Moment | Ray shift | Moment shift | Total |
|---:|---:|---:|---:|---:|---:|
| 216 | 56–110 | 103–154 | 18–48 | 46–71 | 163–262 |
| 432 | 64–70 | 103–105 | 22–24 | 48 | 167–175 |
| 624 | 64–70 | 103–105 | 22–24 | 48 | 167–175 |
| 816 | 63–71 | 99–109 | 25–31 | 44 | 162–180 |
| 816, constant | 79–83 | 122 | 35–37 | 50 | 201–205 |

Every final minimizer incurs fewer losses than every best constant
in both families and on both shifted subsets. Uniform improvement over
the earlier stages fails. In particular **every** final minimizer is
worse on shifted rays than **every** second- or third-stage minimizer.
On shifted moments the direction reverses, 44 versus 48.
The final ray minimum of 63 already exceeds beam 14's 60.

[4,468 extra prices and clocks](../results/instruments/windows.zip) ·
[Range certificate](../results/instruments/tie-check.json)

## Twenty-five billion encodings, 38 loss patterns

For each of 12 optimal source gaps, partition the integer thresholds
where a target changes side. At a fixed partition the low and high
actions operate on disjoint tasks. Intersect their allowed tick intervals
with the measured constant-loss cells. Each branch now yields a vector
of losses and the number of ticks giving that vector. The full vector
is the sum of the two branch vectors, filled with zeros elsewhere.
Multiply the two counts and the number of thresholds for this partition.
Add multiplicities for identical vectors across all partitions.

| Cut placement | Encodings | Different vectors of 960 losses | Encodings passing the primary test |
|---|---:|---:|---:|
| Every allowed integer | 25,171,238,116 | 38 | 0 |
| Training midpoint | 10,650,736 | 19 | 0 |

The 38 vectors give 20 distinct pairs of family totals. Costs of 63 and
99 are jointly attainable. The published vector has costs of 63 and
101. It occurs under 8,589,931,536 encodings. Multiplicities describe
redundancy of the representation. We have no reason to sample encodings
uniformly. The smallest achievable maximum tail fraction across the
eight required comparisons is $5494379/8388608$ for either placement
rule. This is an optimization statistic on known targets.

Exactly 864 tasks always pass first, two always pass second, and 75
always fail twice. The other 19 switch between immediate success and
two failures. Two policies with identical loss vectors may propose
different formulas. The census only identifies behavior under the
specified loss.

## A bound even with perfect information

Write $L_{ij}$ for the loss on task $i$ of tied policy $j$. Valid policies
submit one formula, stop on success and **must retry after a failure**.
The loss is zero for immediate success, one for success on retry and
two if unresolved. A withdrawal after one miss is not a legal trace.
The original [scorer](../bench/signed_metrics.py) and [physical replay](../verification/instrument_panel.py)
both reject that change to the recorded traces in a
[regression test](../tests/test_reach.py). An oracle with the original ordering can
attain $s_i=\min_j L_{ij}$ by selecting a complete policy per task.
Now allow **any** submitted formula of **any** of these policies to
be placed first. Its best possible loss is

$$
r_i=2\,\mathbf{1}\{s_i=2\}.
$$

If some policy passes, put its successful formula first. Otherwise
every available formula fails. The same bound holds if we include
the unused second formula after a first success because $r_i$ is
already zero there. It concerns the final two formulas returned by a
policy. New rounding rules, different translations, intermediate beam
states and coordinate repairs can expand that pool.

For a fixed opponent let $d_g$ be the opponent's loss minus the
subject's loss, summed over the profiles of physical layout $g$. Include
all $G=160$ layouts of one family, including zero differences. The
registered one-sided tail is

$$
p(d)=2^{-G}\#\left\{A\subseteq\{1,\dots,G\}:
                       \sum_{g\in A}d_g\le0\right\}.
$$

Indeed, changing the sign on the subset $A$ subtracts twice its sum.
Increasing any coordinate of $d$ can only shrink this collection. Total
savings also increase. Thus a failure at $r$ excludes a pass by **any**
method limited to the pool, even if its choices depend on previous
outcomes or randomization. This conclusion needs no exchangeability
assumption. A probabilistic interpretation of the sign test does.

| Group | Select a policy | Reorder freely | Cases still unsolved | Largest tail after reordering |
|---|---:|---:|---:|---:|
| Ray | 59 | 58 | 29 | 1/2 |
| Moment | 93 | 92 | 46 | 116293339/2147483648 |
| Ray shift | 23 | 22 | 11 | 1/2 |
| Moment shift | 40 | 40 | 20 | 193/512 |

Each comparison requires positive savings and a tail strictly below
$1/20$ against the centroid, fitted constant and fixed beams 09 and 14.
The oracle does not pass even one complete group.

## How many additional cases must become solvable?

Grant an immediate success on a chosen subset of the unsolved cases.
There is an independently checked passing formula for every task at the
announced bit count. Here access to those successes is hypothetical.
If an actual program could pass using new formulas on $k$ previously
unsolved cases, this grant on those cases could also pass by monotonicity.
The least such $k$ is therefore a lower bound. It is exact under the grant.

| Group | Minimum $k$ | Passing sets at $k$ | All sets at $k$ | Best worst tail at $k-1$ | At $k$ |
|---|---:|---:|---:|---:|---:|
| Ray | 7 | 792 | 1,560,780 | 10949/131072 | 1577/32768 |
| Moment | 1 | 46 | 46 | 116293339/2147483648 | 139850333/4294967296 |
| Ray shift | 4 | 8 | 330 | 1/16 | 1/32 |
| Moment shift | 4 | 20 | 4,845 | 1/16 | 9/256 |

The full family minima add because their tasks and decisions are
disjoint. The shifted requirements are separate. Their cases already
belong to the full families. We make no claim that the same eight cases
suffice for both decisions.

For a layout with $u$ unreachable tasks, granting $h$ successes increases
each of its four differences by $2h$, with multiplicity $\binom{u}{h}$.
After each layout keep the number of choices for each total granted
and each tuple of four signed difference histograms. The same $h$
updates all four histograms, preserving simultaneous feasibility.
Marginal histograms suffice because each test uses its own differences.
At every total $k$ the count must equal $\binom{\sum_g u_g}{k}$.

An independent computation groups interchangeable layouts by $u$ and
their original four differences, then enumerates all nondecreasing
tuples of grants per type. It restores the permutations of the layouts
and the choices of individual tasks. It rechecks the four named example
sets against the raw grouped losses.

## Reproduce from the repository root

The following read the published archives in place. No model download
or extracted directory is needed. The last step is the slowest and
recomputes every physical price and interval boundary directly.

```sh
python3 -m unittest tests.test_loss_classes tests.test_reach
python3 -I verification/instrument_windows.py
python3 -m bench.instrument_sensitivity
python3 -I verification/instrument_sensitivity.py
python3 -m bench.instrument_reach
python3 -I verification/instrument_reach.py
python3 -I verification/instrument_windows.py --full
```

The source study used 172.70 process CPU seconds for trace construction
and 2.79 for the four primary training updates. After the main panel
closed, measuring the additional action regions used 79.73 CPU seconds
and computing the ranges 0.33. These diagnostic costs cannot be credited
to the deployed model. The [original resource accounting](instrument-results.md)
covers the evaluation and the limitations of comparing elapsed times.
