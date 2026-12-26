# What if the search must also find the precision?

A fixed-depth comparison isolates the choice of integer formula.
For use on a new input, the best depth must be found too. The
[search command](../algofoundry/precision_search.py) starts with
the measurement specification. It accepts readings for prediction.
It reads no reference numerator, exclusion proof or depth.

```sh
python3 -m pip install -r requirements-verify.txt
python3 -m algofoundry.precision_search examples/prediction/surface.json \
  --proof build/surface-proof.json --report build/surface-run.json
python3 -I verification/prediction.py build/surface-proof.json
python3 -m algofoundry.precision_search examples/prediction/cycle.json \
  --proof build/cycle-proof.json --report build/cycle-run.json
python3 -I verification/prediction.py build/cycle-proof.json
```

On the [surface](../examples/prediction/surface.json), the first
proposal at the guessed depth of four succeeds. The solver checks
depth three, certifies four as minimal and predicts **111**. The
exclusion tree has 36 nodes. On the [cycle](../examples/prediction/cycle.json)
the first proposal at depth seven also succeeds, but six works too.
The exact solver supplies the final formula and predicts **104**.
Its exclusion tree has 27 nodes. Attributing that second result to
the policy would misstate its contribution.

## An initial guess that never has to be trusted

Choose the independent block of zero coordinates at the real optimum.
Let $A$ be the corresponding $s$ by $s$ block of the integral
coordinate map. Along inactive coordinate $i$ find the two positive
radii $a_i,b_i$ at which the weighted sum of absolute values reaches
the tolerance. At unit gain an inner polytope in integer coordinates
has volume

$$
 V = \frac{\prod_i(a_i+b_i)}{s!\,|\det A|}.
$$

In the inactive coordinates, the hull is a simplex in each orthant.
Each orthant's volume is the product of the corresponding radii
divided by $s!$. Summing gives the numerator by expansion.
Changing coordinates divides the volume by the absolute determinant.
The [construction](precision-envelope.md) requires the real
optimum and its local geometry only.

The first depth is the smallest nonnegative $d$ such that
$2^{sd}V\ge1$, capped at 80. This is a heuristic. Volume alone
does not certify that rounding can succeed. At this depth the
[46-weight policy](../model/correction.json) tries up to two
programs. If neither succeeds, a complete branch search decides
the depth. Move down after success or up after failure until a
successful formula meets an exclusion of the preceding depth.
Feasibility is monotone since doubling a numerator and its denominator
preserves both its response and its error. At zero only feasibility
is required. The default cap is 20,000 continuous child problems.
Exhausting it is an unresolved result.

## Costs on the exposed 639 tasks

These tasks were available during development. Each method receives
the same real geometry. Sharing the [incident intervals](../algofoundry/incident.py)
avoids computing them separately for the volume and the policy.
The two executions produced identical integer witnesses, histories,
work counters and policy proposals on every input.

| Search | Continuous child problems | Pivots | Proposals | Prefixes | Final formula from policy | CPU seconds, shared |
|---|---:|---:|---:|---:|---:|---:|
| Ascending | 40,329 | 53,545 | 0 | 0 | 0 | 10.26 |
| Volume alone | 32,177 | 25,905 | 0 | 0 | 0 | 5.66 |
| Volume and initial | 24,997 | 21,802 | 800 | 3,197 | 285 | 7.57 |
| Volume and learned | 23,988 | 21,368 | 802 | 3,362 | 291 | 7.59 |

These single runs exclude a shared 2.84 CPU seconds for the real
geometry and the cost of independently verifying the outputs.
In the run with separate interval calculations the four times were
9.37, 5.79, 8.95 and 9.00 seconds, with 2.57 seconds for geometry.
The learned rule avoided the most continuous subproblems. Volume
alone took the least CPU time in both implementations. Counts of
continuous problems do not include every cost of evaluating a policy.

The guess matched the final depth on 321 inputs. On 283 problems
both policies contributed a minimum-depth formula. Eight such
contributions were unique to the learned policy and two were unique
to the initial policy. On the remaining 346 neither policy supplied
the final formula. A successful proposal at the wrong depth does
not count toward this endpoint.

The [reader](../verification/precision_costs.py) reconstructs all
volumes from the inactive-coordinate matrix, validates every formula
against the reference lower certificate, replays both policies and
checks the order, monotonicity and totals of the recorded counters.
To rerun the solves from scratch use `sh tools/check-unknown.sh all`.
Without `all` the script audits the recorded results and runs the
two examples.

[All 2,556 runs](../results/unknown-precision.json) ·
[Independent summary](../results/unknown-verified.json) ·
[Original timings](../results/unknown-time) ·
[Separate field protocol](field-plan.md)
