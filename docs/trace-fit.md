# What can be certified from a few attempts?

A program generator must complete a sequence of binary decisions.
Some resulting programs pass an independent test. It may retry once
after failure, reversing one decision and following its original rule
on the new continuation. The aim is to learn from the outcomes and
measure how much each example mattered, including ties between trained
models. This page concerns a specified two-weight hypothesis class.

## Policy

Both weights are integers in $[0,Q]$ with $Q=65{,}535$ by default.
Let the weights be $x,y$. At a prefix, compute two integer scores
$a,b$ depending only on the task, fixed features and the prefix.
Take action one exactly when $(Q-x)a+xb>0$. At a failed terminal path
of length $h\ge1$, one pair of priorities $(u_j,v_j)$ for each decision
may depend on the path and feedback, but has no additional dependence
on $x,y$. Choose the earliest maximizer of $(Q-y)u_j+yv_j$. Run the
first rule again, complementing its decision just at this position.
This reuses the unchanged prefix. Stop at a success or after two trials.

Count failures per problem. The three possible losses are zero for an
initial success, one if the second attempt succeeds, and two otherwise.
Minimizing total loss maximizes the sum of successes by budget one and
successes by budget two. Both scores should also be reported separately.

### Why a failed filter can be reused

For a recorded path $p$ on one task, each on-path decision agreeing
with $p$ imposes an integral half-line on $x$. Let $I_p$ be their
intersection with the weight domain. It is the set of weights selecting
$p$ first. Let $J_{p,j}$ require agreement at every step except $j$,
and disagreement there. It is the set selecting $p$ if forced to flip
at $j$, regardless of the original first trajectory.

**At most two $J_{p,j}$ can be nonempty.** A lower constraint can
be violated alone only if its threshold is strictly above every
other lower threshold and zero. One index at most can do that.
An upper constraint has the reversed comparison. Treat a constant
false constraint as $x\ge Q+1$ and ignore a constant true constraint.
The argument holds even when $I_p$ is empty. The two largest lower
and two smallest upper bounds, with repetitions, suffice to compute
every nonempty interval in linear time. For example, if a path needs
$x\ge3$ and $x\le1$ in $[0,4]$, it cannot be selected first. Flipping
its first constraint makes $[0,1]$ possible, and flipping its second
makes $[3,4]$ possible. Both possibilities matter.

After a failure on $p$, the range $K_{p,j}$ where reversal $j$ wins
is also an interval. Compute these intervals as an upper envelope.
Sort lines by increasing slope, keeping the highest intercept with
earliest index at each slope. When inserting a steeper line, find the
first integer where it beats the last line. Require a lead of one
unit if it loses a tie. Pop the last line if the new one wins at
or before its start. This removes a line that can never be selected.
A line that would start after $Q$ can be discarded. Each line enters
and leaves the envelope at most once, giving $O(h\log(h+1))$ time.

## A loss function from an incomplete log

Store the outcomes, decision scores and any required failure feedback
only on the paths already evaluated. The log must be consistent
with the same deterministic task and policy. For each task build
additive rectangles carrying a pair (loss, resolved). The first
coordinate counts known failures along the actual run. The second
is one when that run is fully known.

* A recorded success on $p$ contributes $(0,1)$ over $I_p$ times the
  full second axis.
* A recorded failure contributes $(1,0)$ on the same strip.
* For each recorded path $q$ and each nonempty $J_{q,j}$, intersect
  it with every recorded first failure interval $I_p$ it overlaps.
  On $(J_{q,j}\cap I_p)\times K_{p,j}$ add $(0,1)$ if $q$ passed
  and $(1,1)$ if it failed.

Discard empty boxes. At a fixed weight pair the first run is unique.
A second run is also unique once the first failure is known. Therefore
the rectangles report exactly the loss obtained by treating unobserved
paths as successes, together with a bit indicating whether the
actual run has been settled. This proof does not need feedback values
for paths that were never evaluated.

For $f$ distinct recorded paths on a task, sort the disjoint failure
intervals and use binary search to begin scanning each relevant
overlap. For fixed $j$ all $J_{q,j}$ are pairwise disjoint since a
forced reversal at $j$ gives a deterministic path. Two lists of
disjoint intervals have at most the sum of their lengths in overlapping
pairs, by charging each overlap to the later start, breaking ties
consistently. Thus there are $O(hf)$ visits in total, including empty
rank intervals, and compilation costs
$O(fh\log(h+1)+f\log(f+1))$ operations. This bound concerns the
interval construction and joining. Input validation in Python also
checks equal prefix scores and repeated paths using dictionaries.

### When to stop

Sum the fields to give optimistic loss $D$ and resolved count $C$
over $N$ tasks. A sweep can find $L=\min D$, count the minimizers
and find the *least* $C$ at a minimizer in $O((M+1)\log(M+2))$
time and linear space for $M$ rectangles. Sweep the first axis in
event order, maintaining a lazy segment tree over the second axis.
Add at each left endpoint and subtract just past each right endpoint.
The tree merges summaries of disjoint intervals. Widths count original
grid points. The [implementation](../algofoundry/trace_fit.py)
also retains the largest secondary value and the sum of secondary
values over all minimizers.

**Exact stopping test.** The log determines the minimum value and its
entire set of optimizers for every completion of independent binary
terminal labels if and only if $\min_{D=L}C=N$.

For sufficiency, no completion can reduce any loss below its optimistic
value. All current optima are fixed. For necessity, fill every unknown
outcome as success. At an unresolved optimum, change its first unknown
outcome to failure. The loss there strictly increases and no loss can
fall below $L$. Either that weight is no longer optimal or the minimum
has increased. This is an information statement for label queries.
Physical measurements can impose extra constraints on unseen labels.

A learner can play an unresolved minimizer on its unresolved tasks,
remember every new result and repeat. Every such round adds a record.
There is no claim of few rounds in the worst case. A single empirical
winner can be certified earlier. Requiring the full set lets us
measure any improvement that depends on how ties are broken.

## Every leave-one-out fit in one index

For case $i$ write $d_i$ for its optimistic loss and $D=\sum_i d_i$.
The sets $\{d_i\ge1\}$ and $\{d_i\ge2\}$ are disjoint unions of
rectangles **within each level**. They are the first failure strips
and the second failure rectangles above. Put $S_{i,0}$ equal to
the full domain and $S_{i,k}=\{d_i\ge k\}$ for $k=1,2$. Then

$$
 \min_\theta [D(\theta)-d_i(\theta)] =
 \min_{0\le k\le 2}
 \left[\min_{\theta\in S_{i,k}}D(\theta)-k\right].
$$

Here $\theta=(x,y)$ and an empty minimum is infinite. At a point
the smallest expression occurs at $k=d_i(\theta)$. Conversely, a
point realizing an optimal right-hand term cannot have loss greater
than $k$ on task $i$, since its larger level would improve the optimum.
The winning sets from different levels are therefore disjoint.
Their cardinalities give the exact histogram of omitted-case loss
over **all** minimizing weights. Each count is over weights, even
when several weights produce identical programs.

Use the [static index](grid-min.md) for the global minimum and for
one query per failure rectangle. The number of queries for **all**
deletions is at most $1+M$. A second index with weights $(N+1)D+C$
finds any unresolved minimizing witness including on the left-out
task. The first test applies to the retained tasks. If just the
omitted trial is unresolved, its evaluation can still change under
completion. To settle both fit and replay, the learner can request
all such witnesses and rebuild until none remain. To measure a
complete external loss $T\in[0,B]$ without affecting training,
use $(B+1)D+T$ and $(B+1)D-T$ to get both external extremes among
the winning points of each region.

For $M$ total input rectangles including any specified external ones,
[all deletion summaries](../algofoundry/deletions.py) cost
$O(N+(M+1)\log(M+2))$ time and space per fixed log. Further rounds
that acquire labels cost additional work. The statement applies to
a fixed set of score functions. If a case also affected feature
design, training a prior network or selecting a task distribution,
deleting its loss does not undo those effects.

## Related work and scope

[Learning to Branch](https://proceedings.mlr.press/v80/balcan18a.html)
uses intervals where a branch-and-bound tree is unchanged under an
interpolation. [Accelerating ERM](https://papers.neurips.cc/paper_files/paper/2024/hash/850d6cd6cca1398d9251e5ae870fad0e-Abstract-Conference.html)
studies output-sensitive empirical optimization using partitions of
parameter space. Interval tracing, convex envelopes and geometric
optimization are established tools. The derivation here uses the
restricted way a failed trace can reappear, incomplete logs and
the two nested losses. It works without building the full common
subdivision across cases. It does not optimize arbitrary policies,
or certify transfer beyond the inputs actually evaluated.

```sh
python3 -m unittest discover -s tests -p test_trace_fit.py
```

The tests compare partial logs with full enumeration on small trees
and verify the histograms, tie choices and external loss extremes of
every one-case deletion.
