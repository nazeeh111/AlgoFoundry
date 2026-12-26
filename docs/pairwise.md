# A successful filter can have incompatible decisions

In the [shifted degree-four surface](../results/marginal-panel/surface-04-08-shift.json)
with eight free coordinates, the minimum depth is two. Of 128 possible
paths, exactly `0000000` and `0001100` meet the noise constraint, both
with price 496. Can the same [fixed distribution of forecast
parameters](remaining.md) reproduce either one?

The answer depends on **which** successful path the learner tries
to imitate. All comparisons below are evaluated on the stated path,
even if the tested law would leave the path earlier. This is a
retrospective counterexample selected from the 180 exposed problems.

## Pairwise agreement is insufficient

Take the seven decisions of `0000000`. Each asks for the nearer
integer. With $M_i=L_1-L_0$ at step $i$, the condition is
$\mathbb E M_i+5\cdot10^{-7}\ge0$. Steps 3, 4 and 5 form a minimal
infeasible subset. For every nonnegative parameter triple $z$,

$$
\frac{4M_3(z)+3M_4(z)+11M_5(z)}{18}
\le -\frac{206685326327}{146482740000000}.
$$

The bound follows by cutting the nonnegative octant at the hinge
planes with negative coefficients, as in the [two-event argument](remaining.md).
The weighted sum is convex on each cell. Its coordinate recession
slopes are nonpositive. The reader intersects triples of planes and
checks the inequality on all 1,204 resulting vertices. Equality occurs
at $(0,3015791,0)/1627586$. Taking expectations and allowing for ties
still leaves a deficit larger than 0.0014. Allowing any number of
mixture components with finite first moments cannot fix this conflict.

To check minimality, the following laws each satisfy the other **six**
comparisons. An entry $w:(a,b,c)/d$ places mass proportional to $w$
at $(a,b,c)/d$. The margin column is the minimum slack of the
six required comparisons, including the tie allowance.

| Omitted step | Components | Minimum slack |
|---|---|---:|
| 3 | $5:(1,25,1)/20$, $1:(723,1,1)/20$ | $274937/400000000$ |
| 4 | $52:(1,1,13)/10$, $1:(1,1,259)/10$, $11:(1,19,1)/10$ | $4331591/3200000000$ |
| 5 | $1:(1,1,1)/4$ | $1197011/40000000$ |

Every pair in the seven comparisons belongs to at least one of these
six-element sets. An incompatibility graph on individual decisions
would miss the obstruction.

## A different target solves the same task

On `0001100` use $1:(1,196,1)/10$ and $41:(178,1,1)/10$ throughout.
All seven signed margins are positive. The smallest is
$30451489/4200000000$. Thus the underlying task remains solvable by
a stationary law. Picking one successful trace as a supervised
target could impose an impossible constraint even with unlimited
model width in this class. This example motivates retaining alternative
successful trajectories. It gives no estimate of their prevalence.

To rebuild the [certificate](../results/three-conditions.json)
with the [standard-library reader](../verification/three_conditions.py),
run the following from the root.

```sh
python3 -I verification/three_conditions.py
```
