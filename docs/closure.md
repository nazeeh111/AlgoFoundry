# Which trials should be kept together?

A reviewer wants the minimum cost, every tie and the omitted result
at every tied optimum, for a fixed policy class with the full training
set and every single deletion. A previously failed program may make
a later experiment valuable. An algorithm that repeatedly buys the
single most useful result can pay a linear factor too much in the
number of attempts. This holds for the additional evidence in both
examples below and for **the entire retained log** in the version
with shared tasks. For a general finite panel we give a logarithmic
approximation in the number of relevant failure levels. It chooses
a whole group of trials at a time using ordinary maximum flow.

This is a **retrospective** compression algorithm. The outcomes and
the uncompressed audit are known to the builder. Only disclosed labels
are known to the subsequent reader. Experiments performed to discover
what to keep do not become free because we discard them.

## A finite covering problem

A task has its own label alphabet. Policies run on each task separately,
stop on success and otherwise make at most $h$ attempts. Their choices
may depend on past failures on that task. All undisclosed outcomes are
independent bits. Include each observation on any winning trajectory,
including omitted tasks, in a mandatory set $M$. The argument for
[necessity](minimum-log.md) works for arbitrary finite $h$. Flipping a
reached first success to failure increases the loss. Flipping a reached
failure to success decreases it.

Consider a weight setting and a fit (full or one deletion) where that
setting is a nonwinner. Call this combination a rival $r$. Let $m_r$
be the fit's optimum. On each included task $i$, list the consecutive
failed labels on the rival's true run. Credit one unit for each prefix
whose labels have all been disclosed. This gives the exact loss on that
task when unknowns succeed. Delete the mandatory labels from each
prefix and subtract the number of empty prefixes from the required
loss $m_r+1$. Discard satisfied rivals. Denote the remaining demand by
$b_r$ and the remaining prefix sets by

$$
  \varnothing\ne P_{ri1}\subseteq P_{ri2}\subseteq\cdots
    \subseteq P_{rih_{ri}}.
$$

The same set may occur twice. For instance, a retry already in $M$
can only score once the first failure is paid for. For extra labels
$S_i$ on this task define $d_{ri}(S_i)=\sum_k [P_{rik}\subseteq S_i]$.
Minimize $\sum_i|S_i|$ subject to
$\sum_i d_{ri}(S_i)\ge b_r$ for all rivals. This is exact. Violating a constraint introduces a spurious tie or a better
optimum on the optimistic completion. Conversely all winners are fixed by $M$ and all other
weights are excluded by the constraints. Extra successes cannot help.
We charge only the additional observations beyond $M$.

## The most valuable group on a single task

Let $c_r$ be the outstanding demand on row $r$, clipped at zero.
Choose a task $i$ and a nonempty group of unpaid labels $U$ on it.
In the list for $(r,i)$ remove already credited prefixes, take just
the first $c_r$ remaining prefixes, and remove paid labels from each
one. Because the list is nested, the gain on this row is exactly
the number of these sets contained in $U$. The sum $g_i(U)$ over
all rows is the actual reduction in outstanding demand.

Pick a task and group maximizing $g_i(U)/|U|$. A tempting enumeration
is exponential. Instead consider the current candidate ratio $a/b$.
Maximize $b g_i(U)-a|U|$ over all groups, including the empty one.
Create one vertex of profit $b$ for each prefix occurrence and one
of cost $a$ for each label. A prefix implies purchase of all its
labels. Direct an arc of capacity greater than all profit from the
prefix to each label. Put the profit on an arc from the source and
each cost on an arc to the sink. A minimum cut cannot break an
implication, since dropping every profit is cheaper. Its source
side realizes the maximum, equal to total profit minus cut capacity.

At positive surplus update the ratio to that of the returned group
and repeat. Zero surplus certifies maximal density. Positive ratios
strictly increase. The numerator is at most the number of prefix
occurrences and the denominator at most the number of labels, so
only polynomially many iterations are needed for explicit inputs.
Nodes with identical prerequisites can be combined by summing profit.
On any other task only the remaining demands could decrease, so
a previous density is a valid upper bound there. The [implementation](../algofoundry/closure.py)
keeps these bounds in a heap. Every chosen group pays for at least
one new label.

## Approximation guarantee

Write $R$ for the number of unsatisfied rival rows before starting,
$D=\max_i\sum_r h_{ri}\le hR$ and $H_D=1+1/2+\dots+1/D$.

**Theorem.** If there is at least one such row, the algorithm spends
at most $H_D$ times the minimum number of extra observations.
If no row remains, no purchase is needed.

**Proof.** Fix optimal groups $O_i$. Assign each initial demand
$b_r$ as integral credits among tasks with at most $d_{ri}(O_i)$
on task $i$. At every stage maintain $a_{ri}$ credits summing
to $c_r$ on each row and satisfying

$$
 0\le a_{ri}\le
    \max(0,d_{ri}(O_i)-d_{ri}(S_i)).
$$

Only remove credits. When buying on task $i$, the right side can
fall by at most the number of newly credited prefixes there.
The smaller of that number and $c_r$ is the reduction on the row.
Remove any excess on task $i$ first, then enough other credits
on that row to attain the new sum. This preserves the invariant.

Let $A_i=\sum_r a_{ri}$. When $A_i>0$, buying $O_i\setminus S_i$
would remove at least $A_i$ units. The greedy cost per unit in
this step is therefore at most $|O_i|/A_i$. Charge that cost to
each removed credit, including credits assigned to other tasks.
If $k$ of task $i$'s credits disappear in a step they cost at most
$|O_i|k/A_i\le |O_i|\sum_{j=A_i-k+1}^{A_i}1/j$. Since $A_i$ starts
at most $D$ and never increases, summing proves the result. $\square$

The argument uses a separate alphabet for each task and nested
prerequisites within each task and rival. It does not require
diminishing returns for individual trials. Gains on one task can
increase after another label of that same task is purchased.

With a large implicit policy class, solve on a growing set of
violated rivals, restarting the greedy algorithm when adding rows.
An exact separation routine must verify the final audit. On
termination the same guarantee holds with $D$ computed only on the
final restricted problem, since its optimum lower-bounds the global
one. This can require many rounds. Polynomial time on an explicit
list does not imply polynomial time in the bit length of a succinct
description of all policies.

## A family where individual choices lose a linear factor

For each $h\ge8$ take one winner and $2h$ rivals grouped into $h$
pairs. Each task has budget $h$ and its own labels. Give the winner
one failure on each of $h-1$ background tasks and immediate success
on the others. No rival fails on a background task. Use separate
labels for the winner. Distinct successes outside these histories
are immaterial.

* Two main tasks each have a private first failure per rival,
  followed by $h-1$ further failures shared by every rival on that
  task. The tails are separate between tasks.
* Each pair has $h+1$ tasks of its own. Both members have the same
  first failure on each, then succeed. Other rivals immediately
  succeed.

The winner is unique after any deletion. Its cost is $h-1$, or
$h-2$ without a background task. Each rival loses $3h+1$ before
a deletion and at least $2h+1$ after. All optional failure
records are disjoint from the winner's labels.

Revealing both main tasks gives $2(2h+h-1)=6h-2$ extra observations,
enough even after deleting either one. This is optimal. Let $k$
pairs use fewer than $h$ pair-specific failures. Each needs both
private first failures on each main task, by deleting the other
main task. If $k\ge2$, let $d$ be the smallest number of
pair-specific failures bought in these pairs. Both common tails
must extend at least $h-1-d$ steps, so the cost is at least

$$
   4k+kd+(h-k)h+2(h-1-d)\ge 6h-2.
$$

For $k\le1$, the other pairs alone cost at least $(h-1)h\ge6h-2$.

Now restrict greedy to a single observation per step. As long as
only pair-specific labels have been purchased, both members of
each pair have identical outstanding rows. If $j<h$ labels have
been bought in that pair, at least the full fit and every
non-background deletion other than at most one are still short.
For $j=h$ the $h$ deletions of bought labels are still short.
With $t$ short rows per member, the best private first failure gains
at most $t$ units. An unused pair-specific failure gains at least
$2(t-1)>t$. A tail alone gains nothing. Completed pairs offer no
gain. Thus individual greedy must buy all $h(h+1)$ pair labels,
regardless of tie-breaking. Its ratio to optimum grows as $h/6$.

Sharing tasks gives a stronger separation. Put all pairs on the
same $h+1$ distraction tasks, using a separate first failure label
for every pair on each. Deleting a distraction task drops at most
one such label for each pair, just as before. The optimum proof
and single-observation argument are unchanged.

**Why group greedy is exact here.** Write $n$ for the number of
tasks, $(h+1)^2$ in the original construction and $2h+2$ when
sharing. Count the full fit and all deletions. A main group with
$p$ private starts and $q$ initial tail labels has density
$$
  p\frac{n(1+q)-(h-1)\mathbf 1_{q=h-1}}{p+q}.
$$
The task's own deletion contributes nothing. Only the $h-1$
background deletions cap the final step earlier. No nonconsecutive
tail improves this ratio. First maximize at $p=2h$, then at
$q=h-1$. Before the last increment the ratio is increasing in $q$.
At the last one use $n(2h-1)>(h-1)(3h-2)$, true even at $n=2h+2$.
The resulting ratio exceeds $2n$, the density of any group of
distraction labels on one task. Only rows deleting the selected
main task remain. The other main task now has density $p(1+q)/(p+q)$,
maximized at the same sizes and greater than two. The algorithm
thus takes exactly the two main groups.

In the original version the winner requires one success per task and
$h-1$ failures. The mandatory count is $h^2+3h$, so the **total** ratio
tends to two. Sharing brings that count down to $3h+1$. The new total
costs are $h^2+4h+1$ for individual greedy and $9h-1$ for group greedy.
Their ratio grows as $h/9$ even after accounting for every winner label.

The [original driver](../bench/cover_gap.py) explicitly constructs
the residual rows. The [second driver](../bench/packed_gap.py)
provides the policy table and its outcomes to the general panel
compiler. The budget $h$ in this family varies. The historical
filter study has just two attempts.

| Maximum attempts | Mandatory | All labels, group greedy | All labels, individual greedy |
|---:|---:|---:|---:|
| 8 | 25 | 71 | 97 |
| 12 | 37 | 107 | 193 |
| 16 | 49 | 143 | 321 |
| 20 | 61 | 179 | 481 |
| 32 | 97 | 287 | 1,153 |

[Measured shared-task counts](../results/cover-packed/progress.json) ·
[Original counts](../results/cover-gap/progress.json) ·
[Independent review](../reviews/closure-disposition.md)

## A general reader

The [panel interface](../algofoundry/panel.py) takes a list of policies.
Each is a list of tasks, each task a nonempty list of labels in the
order tried assuming failures so far. A success stops the sequence.
Use integer or string labels, including mixed alphabets. Labels
are scoped to a task. The low-level graph implementation uses integer
indices. For example, in the first task both policies below can use
the same observed success, one immediately and one after a failure.

```python
from algofoundry.panel import Panel

plan = [[[0], ["first"]], [[1, 0], ["other"]]]
outcomes = [((0, 0), True), ((0, 1), False),
            ((1, "first"), False), ((1, "other"), True)]
report = Panel(plan).compress(outcomes)
audit = Panel(plan).audit(report["retained"])
assert audit[0]["winners"] == [0, 1]
assert Panel(plan).audit([]) is None
```

All attempts are finite. The builder expects a complete table. The
reader returns `None` on an insufficient log. On success it returns a
list starting with the full fit and then one fit per deletion, with
zero-based policy and task indices. The implementation omits constraints
for a policy that wins *any* fit because all its trajectories are settled
in every fit. The [tests](../tests/test_panel.py) independently
enumerate compatible completions, including repeated labels.

**The algorithm can be suboptimal.** Take seven elements numbered
zero through six. A one-attempt winner succeeds on each of five tasks.
Rival $r$ fails on a task precisely when element $r$ belongs to
its set. Use one shared failure per task and the winner's success
otherwise. The five sets are all elements, $\{0\}$,
$\{1,2,3\}$, $\{4,5,6\}$ and $\{1,2,4,5\}$. Every element
must be covered twice to survive a deletion. The first two tasks are
forced by zero. At least two more are needed to cover the remaining
six elements. The first four suffice. Greedy takes the universal set
then the overlapping four-element set and eventually needs all five.
Using a universal and private set this way also encodes any ordinary
nonempty feasible set cover with exactly two extra required choices.

## Prior work

The network reduction and profit-to-cost comparison build on
[maximum closure](https://doi.org/10.1287/mnsc.1040.0242) and
[maximum density subgraphs](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1984/Archive/CSD-84-171.pdf).
The harmonic charging argument is related to [greedy submodular
cover](https://doi.org/10.1007/BF02579435). One could view every
possible group on a task as an item revealing the prefixes it
completes, then count the union of completed prefixes on each row
up to its demand. This gives an exponential submodular cover.
The nesting of failed prefixes is what allows its clipped gain to be
optimized by closure on the original labels. The implementation
also reuses past purchases on the same task. We do not claim priority
for maximum closure, density search or harmonic bounds.
