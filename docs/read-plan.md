# Will an order learned on past experiments save readings on new physics?

This is an additional, prospective test on the inputs to the
[registered deployment study](field-plan.md). The seed is
`a9835f1b69acbc6c37a9531bc0c77f8c52b756a2`. Those 432 instruments
and profiles have already been generated. The 40 local controllers
have run and the frozen language controller is still running.
We have seen the family definitions, pilot fixtures, completion
counts and batch timings. No scored controller outcomes or read costs
on the 432 tasks were inspected to design this comparison.
Do not score this test until all 41 controllers have finished,
the independent reader passes and the first comparison is fixed.

## Question and inputs

A proposed filter ends at a continuous forecast with one rounding
step left. The existing branch features include twelve summaries of
a convex function around that forecast. Can training on earlier
forecasts produce a rule for which value to read next? In particular,
does the learned **decision to branch** help more than learning an
unconditional order? This experiment changes information acquisition,
leaving the candidate set, measurement formulas, proof rules and
success criterion fixed. It cannot establish a gain in filter quality.

Use every binary path of length $h=s-1$ at the common verified
minimum depth of each task. This gives 36,288 distinct task/path pairs,
including trivial, unsuccessful and unreachable-by-controller cases.
For each path make the scalar store from the unmodified last split
with [these indices](../algofoundry/dispatch.py). No path is chosen
by a competing controller. The read actor gets a fresh, opaque store
and the proof thresholds for this task. Its program can see purchased
values only. No previous path, identifier, other weights or memory
carries into its decision. The summaries cost computation even if a
program never requests them. Report access counts separately from
the cost of producing the store and the cost of checking a price
directly. Do not interpret fewer reads as faster end-to-end search.

Round observations to integer ticks at $10^7$ per unit of excess,
with a predeclared error allowance of ten ticks per scalar.
For **every** scalar compare against an independent rational evaluation
of the original curve. Use the fixed 108 inequalities in
[the archive](../results/read-store/inequalities.json) with the same
allowance. Check a rule as soon as all its inputs are present.
Stop at the first proof. Ask for the price if no proof fires after
twelve readings. All controllers must issue exactly the same set of
direct requests. Audit every answer against exact integer reconstruction.
If any band is exceeded, price requests differ, a verdict is wrong,
or a task or candidate is missing, the comparison fails validation.
Report any such failure without tuning the bound, dropping the task
or replacing the seed.

## Locked programs and cost

The [primary program](../model/read-order.json) was fit on the
2,160 source experiments. It reads scalar 2 and compares it to
9,841,811. At or below this level it next reads 11. Above the level
it next reads 3. It has a full suffix order for each branch.
[Fit and controls](../bench/fit_order.py) include all five stages,
their best fixed orders, the balanced schedule with the same sample
size and its fixed order, listed order, a reversal of the two suffixes,
the same fit with the cutoff reset to one unit, and a strong analytic
control. The latter uses one unit, orders 11 then 3 or 3 then 11
according to the half-step cost, then uses the fitted static priority.
These are defined before transfer, including the control's access to
the same historical records. The order optimizer uses no prices. Its
historical input selection can reflect earlier feedback. The balanced
schedule does not use such selection.

An additional oracle may see **all paths and all proof outcomes**
on one test task before choosing its single best permutation. Optimize
this separately on each of the 432 tasks by subset dynamic programming.
Charge only its scalar reads. The oracle is a hindsight lower bound for
any single fixed order on that task using the common proof menu, even
if the order is chosen knowing the geometry. It cannot choose a
different order per path. Also report a lower bound for any adaptive
order, the sum of the smallest successful proof sizes per path or
twelve on unresolved paths. Neither oracle trains a program.

For a task, multiply total readings by $256/2^h$ to obtain integer
cost per 256 paths. Give each task equal weight, regardless of path
count. Report raw counts too. Use the same one-sided exact sign-flip
tail as the controller study on differences (other minus primary),
combining the three profiles within each of the 72 instruments per
family before flipping. Shift results use only the signed contrast on
each instrument. The finite panel counts are literal. The tails depend
on independent, exchangeable block signs under the null. No claim of
a random sample of all physical instruments is intended.

A contrast passes with positive total savings and tail below 0.05.
Each claim requires every specified contrast to pass in **both**
heat and aperture, separately. No pooling a weak family into a strong one.

1. Adaptive transfer requires a win over the source-fitted final
   static order and the balanced static order.
2. A stronger adaptive advantage additionally requires beating the
   per-task hindsight fixed-order oracle.
3. Cumulative improvement requires adaptive transfer and superiority
   to stages one and three of the conditional program.
4. Specificity to the learned cutoff and source selection requires
   adaptive transfer and superiority to reset, analytic and balanced
   conditional programs.
5. Shift robustness requires beating the two static fits and the
   analytic control on each shift subset.

The remaining contrasts and individual tails are descriptive.
A primary failure is retained even if another fit would have won.
A gain over static order with a tie or loss to the analytic control
would support adaptation but leave a simpler explanation for it.
This is not a test of which controller discovers more filters in two
attempts. Those outcomes have their own pre-existing protocol.

## Additional diagnostics fixed before scoring

An integer-aware analytic rule keeps the analytic suffixes but places
the split at the midpoint between the largest admissible integer price
and the next integer. In the units above its cutoff is
$\lfloor 10^7(K+1/2-\mu)/B\rfloor$ where $\mu$ is the scaled real
optimum, $B$ the allowed excess and $K=\lfloor\mu+B\rfloor$.
This gives a second, purely geometric comparison. Report its outcome
regardless of the five criteria above. Use a direct integer
reconstruction of every path as a separate timing control once
the read programs have finished. A low read count on its own gives
no evidence of a lower total computation cost.

We also ran the read evaluator itself on all 72 paths of the 24 tiny
fixtures before publishing this plan. None of its five criteria passed
on those fixtures, which have only four instruments per family.
They are for checking the implementation and contribute no training
examples or scored observations.
