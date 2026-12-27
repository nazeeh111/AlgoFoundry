# How many experiments really prove the answer?

On the four [development families](centering.md), 68 small policy
fits require **exactly 1,550 distinct binary observations** in
hindsight. Establishing what the winners do takes 845. Ruling out
everything preferred to them takes the remaining 705. For one group,
12 tasks require 146 observations. For 16 other groups, checking the
winning program alone suffices.

The question fixes **both** the objective value and the exact learned
program, including its tie rule. It treats unobserved outcomes as
independent unknown bits. The bound holds for arbitrary disclosures,
even if an oracle can suggest which bits to buy. One can attain it
while only testing proposals of the current optimistic winner.

[All 68 witnesses](../results/experiment-order/evidence.json) ·
[Independent check and realizing orders](../results/experiment-order/evidence-check.json) ·
[Solver](../algofoundry/trial_certificate.py) ·
[Verifier](../verification/trial_proofs.py)

## Scope and setup

We reuse the 816 already seen problems, partitioned into groups within
each family. Keep all three profiles of an instrument together. Sort
layouts by the SHA-256 digest of the UTF-8 string `cost0/` followed
by the layout name without its final profile suffix. Take successive
blocks of four instruments, with uniform, unequal and shifted profiles
in that order. The [driver](../bench/trial_training.py) records each
group. A fit is local to its 12 tasks.

| Source | Fits | Cost to check winners | Further trials required | Minimum total | Largest single minimum |
|---|---:|---:|---:|---:|---:|
| Heat | 18 | 220 | 202 | 422 | 75 |
| Aperture | 18 | 224 | 96 | 320 | 35 |
| Wave | 16 | 196 | 315 | 511 | 146 |
| Fringe | 16 | 205 | 92 | 297 | 26 |
| Total | 68 | 845 | 705 | 1,550 | 146 |

These 68 fits solve different problems from the single model fit on
816 tasks. A ratio comparing their total to the original 5,292 queries
would be misleading. The table uses all 16,699 historical prices to
derive the 1,550 minimum. A learner has to choose its next query
without those prices.

The data available to an experiment selector are the task descriptors
and lists of pairs of opaque proposal IDs as functions of the action.
Each task has its own ID space. Two appearances of the same integer
formula on one task always get the same response. There is no price
deduction from a different task. Access to a simulator, known
inequalities between prices, or the ability to read source formulas
directly would change the information model. In this implementation
a direct numerical test is cheap. The bound counts labels, not CPU time.

## Exact certificate theorem

Consider any finite family of programs with a fixed total priority
order. Each program chooses two distinct tests per task. Its cost
contribution is zero on first success, one on success after a failure,
two on two failures. Write $F$ for the true set of failures and $D$
for a set of disclosed failures. Define the optimistic cost

$$
L_D(h)=\sum_i [a_i(h)\in D]\big(1+[b_i(h)\in D]\big).
$$

Each test ID includes the task index. Successes do not affect this
lower bound. Order pairs of cost and priority lexicographically, and
write $Q(D)$ for the minimum such pair. Let $h_*$ denote the winner
under full disclosure. Write $N$ and $P$ for its failed and successful
tests up to stopping on each task. Neither contains the unused second
test of a first success.

**Theorem.** The minimum size of a set of observations that forces
$Q(F)$ under every completion is

$$
 |P|+\min\{|D|:D\subseteq F,\quad Q(D)=Q(F)\}.
$$

Each minimizing $D$ contains $N$. There is a static order of tests
attaining the minimum under the following restriction. At every step
select the optimistic winner and test only a presently unresolved
first proposal, or a second after a disclosed first failure. Stop
when the chosen program is fully priced.

**Necessity.** If a test used by $h_*$ remains unobserved, change
that bit alone from its true value. The cost of the same program
changes strictly. Thus either the program or its certified value can
change. A valid certificate must also handle the completion that
sets every remaining bit to success, so its disclosed failures $D$
satisfy $Q(D)=Q(F)$. That equality alone forces $N\subseteq D$ by
coordinatewise monotonicity and strict loss reduction on any missing
required failure.

**Sufficiency.** If $Q(D)=Q(F)$, disclosing $P$ as well fixes the
winner's cost. Any completion can only raise other costs above their
optimistic bounds. The priority is fixed, so an earlier program cannot
overtake the winner by tying it.

**Attainment.** Put the elements of one smallest $D$ first, in any
order, then $P$, then all other tests. Suppose only $E\subsetneq D$
has been bought. If the optimistic winner offers no member of
$D\setminus E$, its cost would stay unchanged upon disclosing the
rest of $D$. Indeed every unresolved first test would still count as
a success, or its first failure is known and the unresolved second
would still count as a success. By monotonicity it would remain the
winner with the same cost. Then $Q(E)=Q(D)$, contradicting minimality.
Consequently an eligible member of $D$ is always available. At $D$
the offers are exactly $P$. Buying them completes the certificate.
The static priority here depends on the truth. An online policy cannot
see the set $D$ before it has paid for observations.

For any correct order with failed and successful query sets $B,S$,
the excess charge separates into two nonnegative terms,

$$
 \big(|B|-\min_D |D|\big)+\big(|S|-|P|\big).
$$

This distinguishes successes that do no work in the final proof from
extra failures beyond the size of a smallest exclusion argument.

## Constructing and auditing the lower bound

Start with the compulsory $N$. A counterexample is a program that
beats the fully priced winner under an optimistic completion. Consider
its offers that would fail. Even setting **every other failure** to
its true value cannot change this challenger's cost. When the first
test is unresolved, a later failure does not count yet. Thus every
certificate must buy at least one of those offered failures.

Shrink this obstruction by trying to disclose one more failure at a
time, recomputing the challenger. Keep any change that preserves a
strict counterexample. Store the resulting set and one witnessing
program. Ask for a minimum hitting set of the obstructions so far
and repeat. Each new obstruction excludes the proposed solution.
There are finitely many failure subsets. When the proposed solution
suffices its size is also a lower bound. In the worst case the number
of subsets grows exponentially.

The solver uses a smallest uncovered set to branch, separates
disconnected components and skips dominated choices. This is an
application of [implicit hitting sets](https://arxiv.org/abs/1102.1472).
The [independent reader](../verification/trial_proofs.py) checks
every one of the 901 recorded obstructions under maximal disclosure
outside it. It then branches on including or excluding a frequent
label, using a disjoint packing bound. It does not trust an optimality
flag from the first solver. It independently computes the fully priced
winner and the winner induced by the claimed observations. Finally it
constructs an eligible order of minimum length.

The original proof search took 4.01 CPU seconds after 1.17 seconds
to load and reprice the existing schedules. It visited 2,689 distinct
episode and failure-set pairs. Precomputing the schedules, acquiring
the original data and validating proofs are additional costs. See the
[clock records](../results/experiment-order/evidence-times.json).
Two small exhaustive checks also enumerate every truth table on six
binary outcomes, every mask of disclosed tests and every compatible
completion. They mutate proof claims to test rejection.

Run `sh tools/check-trial-proofs.sh` from the project root to verify the
certificates, or append `train` to regenerate them before checking.
The command uses the published search partitions. Rebuild those with
`sh tools/check-centering.sh train` for a separate physical audit.
