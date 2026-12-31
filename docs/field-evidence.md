# What survived a change of measurement model?

**The registered test failed.** We trained on signed sums and four
earlier families of symbolic sensors. On 177 new feasible tasks, using
the final weights reduced cost from 379 to 260 under the same planner.
The intermediate checkpoint got worse. Pooling the symbolic examples
with equal weight reached **257**, beating the proposed balancing
rule. Reversing verifier priorities gave the same conclusion.

[Plan](field-trial.md) ·
[Input receipt](../results/field/registration.json) ·
[Trained model](../model/quiet-field.md) ·
[Every proposal](../results/field/observations.zlib) ·
[Complete tables](../results/field/totals.json) ·
[Independent auditor](../verification/field.py)

## Which cases were new?

The generator made 288 instruments with pulse filters, diffusion on
a ring, replicated packets and two-level trees. It kept all 288.
Exactly 57, 134 and 97 instruments had one, two and three enabled
channels respectively. The 1,609 previous specifications reduced
to 1,531 after adding the mandatory comparisons. They have 569
different nonempty solution sets.

| Unit | Count |
|:---|---:|
| Distinct generated comparison sets | 252 |
| Already exposed after normalization | 15 |
| Previously unseen but infeasible in this library | 60 |
| Previously unseen and feasible, primary | 177 |
| Also a new set of acceptable programs, first occurrence only | 105 |
| Primary cases with a previously unseen individual comparison | 0 |

The shift tests **new combinations of known constraints**. None
of the individual comparisons is new in the primary cohort. The
family generators were visible before the draw. These are
simulated measurements. The results say little about performance
on real sensor traces or in a different language of programs.

## What happened under the two priorities?

Use one hidden shuffled order per instrument and then its reverse.
Each method receives at most eight proposals on each. Loss is the
number of calls through acceptance, or nine after no acceptance.
The 105 stricter cases below are a subset of the 177.

| Ranking or method | Primary | Reverse | New solutions | Reverse |
|:---|---:|---:|---:|---:|
| Common order with planner | 379 | 387 | 232 | 232 |
| Signed counts | 282 | 283 | 174 | 175 |
| Add Drop and Exchange | 289 | 292 | 172 | 175 |
| **Final model** | **260** | **264** | **166** | **169** |
| Bucket only | 265 | 264 | 168 | 168 |
| Remove signed counts | 260 | 264 | 166 | 169 |
| Pool all symbolic hits | 257 | 256 | 165 | 163 |
| Pool, remove signed counts | 257 | 256 | 165 | 163 |
| Permuted learned weights | 430 | 430 | 261 | 258 |
| Final ranking without planner | 285 | 288 | 187 | 192 |
| Opening alone with planner | 269 | 269 | 176 | 175 |
| Archive retrieval with planner | 264 | 264 | 171 | 171 |
| Earlier value model with planner | 266 | 267 | 169 | 169 |
| Earlier value model alone | 286 | 286 | 185 | 184 |
| Uniform greedy | 273 | 271 | 168 | 164 |
| Learned one-vote greedy | 273 | 271 | 168 | 164 |

The [complete matrix](../results/field/totals.json) covers 34 methods.
The four families contributed 37, 56, 43 and 41 primary cases.
Across 6, 8 and 10 events the corresponding counts were 59, 63
and 55. The proposed ranking solved 112 on the first proposal.
Signed counts solved 116 immediately but spent more calls after
rejection. The final ranking beat the signed checkpoint on 36
tasks and lost on 20 under the original order.

The criteria were specified as a conjunction. Family coverage held.
Checkpoint progression and strict leadership failed under both orders.
On new solution sets the final model beat all four specified
checkpoints and controls only in the first order. The last block
alone cost 168 on this subset under the reverse order, one fewer
than the final model.

## What changed after an error?

The proposed ranking and the simple pool chose the same opening.
On the primary set the proposed ranking never saved a call relative
to the pool. It lost on three tasks under the original order and
seven under the reverse. The 10-event pulse instrument at journal
index 69 illustrates why. Both methods tried 11317 and received
576. The pool then proposed 2704, which passed. The balanced
ranking tried 8449 before 2704. When priorities reversed it also
tried 14514. The family criterion is applied to whole training
examples, even at a decision reached through a particular failure.

Removing earlier signed counts from the balanced model did not
change any primary cost under either order. The earlier block
can change the decision table, as the independent preflight checks
show, but the trial found no cost advantage from retaining it.
Removing the planner increased total loss by 25 and 24. The
unweighted planner alone also performed worse. These comparisons
separate the effects of learned priorities and inference.

The one-vote theorem and the [guard](quiet-guard.md) hold here.
Their critical rejection 280 never occurs in any primary
specification, even before choosing a verifier order. Therefore
the inserted proposal in the guard is never used there. A
worst-case improvement need not appear in a new cohort.

## Accounting and reproduction

The complete run logged 54,787 submissions in 19,584 searches
over two orders, 34 methods and all 288 instruments. Every solver
started fresh. The model solved all 224 feasible draws and refuted
all 64 infeasible ones in each order. Its actual call totals on
all draws were 466 and 462. The pooled control without signed
counts used 459 and 451. Infeasible cases receive loss nine even
when refuted early.

The recorded process times were about 4.77 seconds for shared
support tables and historical policies, 5.44 seconds for the shared
planner and trained orders and 0.028 seconds for the extra retrieval
data. All controller executions including verification took 12.48
process seconds. The one-thread recording process used 23.06 user
and 3.54 system seconds in total on a shared host. The counters
took about 0.12 process seconds to refit during the last preflight.
These figures omit exploration, previous studies, independent
checks and manuscript work. They do not predict wall time.

The shared planner evaluated 177,233 state and budget pairs during
preparation and cached 2,960 shortest-depth masks. Each mask is at
most 81 bytes before keys and interpreter overhead. The archive
baseline has 290 source records with 3,501 two-byte comparison
identifiers. With 81 bytes for each solution mask and two bytes
for each list length this takes 31,072 logical bytes. All rankings
share the same candidate programs. The compressed training weights
are 1,728 bytes. Resident memory includes additional Python overhead.

Use `sh tools/check-field.sh` from the checkout. The trial replay
recomputes every choice from the registered sources. The independent
auditor rebuilds the channels by direct convolution, local update,
replication and aggregation. It checks each enabled channel by
searching for a full routing collision, reconstructs comparison
witnesses, validates all accepted programs on those arrays and
recomputes the decision. This verified 4,788 comparison witnesses on feasible
instruments, covering 129 distinct nonempty sets of solutions. A second command, `python3 -IBu tools/field_lock.py`,
checks the first publication and exact ancestry in a full Git checkout.

The compressed observation file is a zlib stream containing a
canonical JSON array. The first item specifies the method order,
seed, costs of initialization and sizes. Subsequent items are
indexed from zero and store both sets of transcripts. In the
summary each method row lists summed loss, first-call successes,
solutions, paid calls, maximum calls, refutations, wins by the
proposed model and losses by that model, in order. A plan or
registration alone is insufficient to reproduce a result. The
history includes all three artifacts.

[Plan revision](https://github.com/nazeeh111/AlgoFoundry/commit/d40a292e35325d78655d5477857573cf88a3c5bf) ·
[Registration revision](https://github.com/nazeeh111/AlgoFoundry/commit/1c059702d86095fc8abe24ac3dd3370152bc4055)
