# Thirty additional examples repair the learned order

Adding a better proof to the verifier caused [negative transfer](signed-reading.md)
on all four measured domains. Can the learner recover by collecting
different evidence, while keeping both the original log and the new
proofs? We find an exact answer for the available pool.

* Keep all **2,160** historical records. Use a distinct additional
  example at most once, at equal weight, from the **1,815** records
  present only in the [balanced run](read-order.md).
* Require **every** retrained optimum to be optimal on the original
  historical log with the original proofs. This must hold for **every**
  one of the $2^{53}$ proof libraries, including the enlarged library.
* **Thirty additions are necessary and sufficient.** Even the weaker
  goal of forcing just the original first action under the full
  library needs 30. Every size-30 repair contains the record
  `block-17-24-unequal`, path `001101`. This is the only common
  record across all minimum repairs.
* Use that record and **any 29** of a [screened group of 267](../results/teaching-order.json).
  This gives at least $\binom{267}{29}$ distinct minimum repairs.
  We did not count all possible repairs.

[Selection algorithm](../algofoundry/teaching_order.py) ·
[Complete fit](../bench/teaching_order.py) ·
[Independent audit](../verification/teaching_order.py) ·
[Verified certificate](../results/teaching-order-check.json) ·
[Timing](../results/teaching-order-time.json)

This is a retrospective intervention. We asked the question after
seeing the transfer results. The selection uses the source logs and
source optima alone. It examines **the entire pool** to choose and
certify a small set. A claim of discovering the repair with thirty
total measurements or thirty ordinary random draws would be false.
No stored example is edited or relabeled.

## How to find a necessary example

Let $H$ be history, $P$ the pool, $c_e(w)$ the number of reads used
by order $w$ on row $e$ and $C_H$ the sum over history. Work at
the enlarged library. Let $b$ be the historical optimum that
starts at 11. The old policy $a$ starts at 2. We must exclude
even a tie with a policy starting at 11.

For any positive integer $\lambda$, solve

$$
 G_\lambda(P)=
 \min_{w}\left[
 C_H(w)-C_H(b)-
 \sum_{e\in P}(c_e(b)-c_e(w)-\lambda)_+\right],
$$

where the competitors start at 2 and compare immediately. For
any set $S\subseteq P$ and every such $w$,

$$
 C_{H\cup S}(w)-C_{H\cup S}(b)
 \ \ge\ G_\lambda(P)-\lambda|S|.
$$

Indeed the advantage of $w$ on a selected row is at most $\lambda$
plus its positive excess above that level. Extending the excess
sum to the entire pool makes the bound weaker and allows us to
solve for **all** possible choices of supplementary records at
once. Equivalently, this minimizes the gap plus a charge of
$\lambda$ for each selected record, jointly over programs and
subsets. This relaxation need not be tight at a prescribed size.

Set $t_e=\max(1,c_e(b)-\lambda)$. The discount with its minus
sign equals $\min(c_e(w),t_e)-t_e$ because each order pays at
least one. In the [subset recurrence](proof-map.md) stop charging
each pool record at depth $t_e$, even if no proof fires. Leave
the charges on $H$ unchanged. Subtract $\sum_e t_e+C_H(b)$
from the resulting optimum. The computation takes one ordinary
order optimization with these modified costs. The artificial stops
are used solely to prove a bound. The verifier never acts on them.

For $\lambda=1$ the independently verified numbers are as follows.

| Available pool | Minimum capped bill | Sum of caps | $C_H(b)$ | $G_1$ |
|---|---:|---:|---:|---:|
| All 1,815 records | 6,993 | 2,330 | 4,634 | **29** |
| Without the exceptional record | 6,990 | 2,326 | 4,634 | **30** |

Only one excess is positive at the first solution. On that row
the competing program reads three values and $b$ reads five.
We remove this row from the *available pool* and solve the entire
optimization again. The second row of the table proves that
another program cannot exploit a different exceptional example
to restore the same bound.

On history alone every program that delays the comparison or
uses a fixed order costs at least 4,908. The cost of $b$ on
history and even its 30 most expensive pool records is only
4,752. Thus any optimal order starting at 2 with at most 30
additions must compare immediately. With 29 or fewer additions,
the first inequality gives an order starting at 11 whose cost
is no higher than that of every such competitor. Either a
different first action wins or 11 remains among the winners.
The same reasoning excludes 30 additions omitting the exceptional
example by the second inequality. These arguments need only the
full library.

## Why one specific example and 29 others suffice

Call the exceptional record $e_*$. Even with full information
after reading 2, three purchases are necessary on $e_*$. The
original $a$ pays three even with the weaker proofs.

For any first reading $i$ and example $e$, let $L_i(e)$ be
the least size of a full proof support united with $\{i\}$,
or twelve when no support exists. This is a lower bound on any
policy starting at $i$, even with hindsight, and holds under
any smaller library. Screen the remaining pool for the conditions

$$
 c_e(a,\mathrm{base})=L_2(e),\qquad
 L_{11}(e)=L_2(e)+1=c_e(b,\mathrm{full}).
$$

They hold for 267 records. On each of these $a$ pays two reads
and any policy starting at 11 must pay at least three.
Because we can leave any one of these records out, no other
record can occur in every minimum repair.

To control every optimum, not just $a$ and $b$, partition the
library cube using the rules that can save purchases for $a$ on
history. These are $U$ and $V$ from the [program map](proof-map.md).
Each row below is a Boolean interval with every other proof free,
including $L$. At its upper endpoint enable every free rule.
Optimize among immediate tests beginning at 2, breaking all ties
by maximizing the cost they would have incurred on the original
history under the base library. Separately optimize over all
first-11 immediate tests on $H\cup\{e_*\}$.

| Free except as specified | Best 2 on $H$ | Worst base bill at that minimum | Best 11 on $H$ plus $e_*$ | Margin after 29 screened rows |
|---|---:|---:|---:|---:|
| $V$ present | 4,664 | 4,666 | 4,639 | **1** |
| $V$ absent, $U$ present | 4,665 | 4,666 | 4,640 | **1** |
| Neither present | 4,666 | 4,666 | 5,172 | **532** |

The first numeric column is attained by $a$ even at the lower
endpoint. So every first-2 optimum in the interval is also an
upper-endpoint optimum. The second column proves that **all**
such optima minimize the original historical objective, whose
minimum is 4,666. The lexicographic calculation can be implemented
by minimizing $M C_{\rm upper}-C_{\rm base}$ for $M=12|H|+1$.

On the augmented source the first-2 cost in each row increases by
exactly $3+2\cdot29=61$. The individual lower bounds apply to
every policy and $a$ attains each one. Consequently, any
first-2 winner must still attain the first numeric column on
history. In the first row, for example, $a$ costs 4,725 and
any first-11 immediate test costs at least $4639+87=4726$.
The bound in the third column already allows refitting
**every suffix and cutoff** in response to the exceptional record.
Adding the 29 individual bounds gives the stated margins.

All other first actions cost at least 4,850 on history and all
delayed comparisons cost at least 4,908. Neither can improve on
4,727. This proves the sufficient direction simultaneously for
all menus and all training ties.

Every repaired optimum therefore inherits the upper bounds
over all original training ties, even with additional proofs at
deployment. They are 111,433 on heat and 114,660 on aperture in
the [historical study](stronger-results.md), checked by the
[range calculation](../results/read-sensitivity-check.json).
The [newer study](signed-reading.md) gives 98,679 on wave and
99,970 on fringe. This statement uses the previously measured tasks.

## Actual training and limitations

The released fit uses $e_*$ followed by the first 29 eligible records
in lexicographic task and path order. Unrestricted retraining on
2,190 examples returns three upper solves with charges 4,725, 4,726
and 4,727. The optimizer recovers the original first reading
and cutoff 9,841,811. The best fixed orders cost 5,094, 5,094
and 5,495. The transfer statement uses the entire set of optimal
programs. It does not require identity of all their parameters.

Preparation, selection and retraining took about 1.05, 3.17 and
5.06 CPU seconds in the recorded run, beyond the earlier fits,
log construction and verification. The proof uses distinct examples,
unit weights, the specified candidate bank and a fixed program
language. Larger pools, repeated examples, changed weights, a
different policy class or a different goal can change the minimum.

Run `sh tools/check-teaching-order.sh train`. The second reader
reconstructs the inequalities, solves the capped problem by
marking completed rows in bit sets and checks the tie bound with
a forward shortest-path recurrence. Small exhaustive tests also
minimize over every subset, including ones with fewer than the
requested number of examples.
