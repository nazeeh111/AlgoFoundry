# Can the earlier weights replace a replayed example?

Yes, for this particular [three-event problem](routed.md). A fresh
student recovers the same 96 bytes as full replay using only the last
task block and a single strict preference from the earlier weights.
The direction of that preference matters. A teacher that simply puts
silence last gives the same answer. The experiment is a **post hoc
mechanism check**. It does not show that a learned teacher is necessary.

[Cold student](../bench/routed_student.py) ·
[Earlier weights](../model/routed-teacher.json) ·
[Preference rule](../algofoundry/routed_transfer.py) ·
[All runs](../results/routed/transfer.json) ·
[Independent checker](../verification/routed_transfer.py)

## The one comparison left open

Each site reports one symbol. A candidate program keeps a subset of
eight tests describing which causes could produce that symbol. In the
last block alone, the first viable representation in the original
search order uses five tests. Label them by the possible causes
empty, A, B, AB and C. Write their weights as $(a,b,c,d,e)$ in that
order. Number a symbol by adding 1, 2, 4, 8 and 16 for each test it
passes. For instance 20 means that either B or C alone could have
produced the symbol.

The 37 last-block tasks have maximum magnitude four. Among them 17
are solvable. They yield 97 distinct observed comparisons. Restricting
to the five tests leaves 24 comparisons. Draw a directed edge from each
required winner to its rival. Exactly two observed vertices never win,
namely **1 and 20**. Both are present but their relative order is unknown.

The [independent checker](../verification/routed_transfer.py)
reconstructs the comparisons and verifies that fitting them strictly
is equivalent to the following five inequalities.

$$
 c>a,\qquad 0>c+d,\qquad e>c,\qquad c+d>e,\qquad b>d .
$$

These force every comparison in the universal problem except the
four that project to $20>1$. One can verify this by taking each
projected difference and expanding it in this five-vector basis.
A nonzero nonnegative expansion forces a positive score difference.
The four exceptions have a negative coordinate. The original
[proof](routed.md) replaces $c>a$ by $c+e>a$.

There is a real choice left. With $(b,c,d,e)=(3,-3,2,-2)$, all three
choices $a=-4,-5,-6$ fit the last block. They order 20 below, tied
with and above 1, respectively. Thus the last block leaves one **strict
direction** undecided. No information-theoretic claim is made about
the number of bits needed to solve the problem with prior knowledge
of what silence means.

## A weight-only intervention

The student chooses the mask using its own data, before asking for advice.
If exactly two vertices have no outgoing edge, it evaluates the earlier
score on both projected signatures, filling omitted coordinates with
zero. It adds the preferred direction unless the teacher ties. The
student initializes its coefficients to zero and trains on the resulting
constraints. The first model, trained through magnitude two, sees no
difference between these projections. The second has nonzero coefficients
$(-2,1,-1)$ on empty, A and B. It scores 1 at −2 and 20 at −1.
In fact any fit to the earlier comparisons with that three-test mask
must give this preference. Its earlier observation $(148,65)$ projects
to $(4,1)$ under the old mask.

Under the new mask, adding the single direction restores exactly
the same 25 distinct constraints as full replay. Starting from zero,
the common update rule therefore follows the same path as the pooled
fit. The student never needs the old examples to recover those weights.
Only the comparison enters the student objective. A teacher can also
abstain, so the interface as a whole has three outcomes.

## What else works?

The cap of 1,500 margin evaluations was set during development after
examining pilot fits. It limits a complete scan over the distinct
constraints at each step, including the final scan. Each method uses
the same 7,992 signed placements from 37 tasks and the same 164 mask
checks. Full replay additionally uses the earlier comparison archive.
The warm start is the only row initialized from nonzero weights.
The budget excludes producing the earlier teacher, testing the masks
and the universal audit.

| Student condition | Preference | Updates | Evaluations | Failed comparisons |
|:---|:---|---:|---:|---:|
| Untrained teacher | Tie | 38 | 936 | 4 |
| First checkpoint | Tie | 38 | 936 | 4 |
| Second checkpoint | 20 over 1 | 57 | 1,450 | 0 |
| Handwritten quiet-last teacher | 20 over 1 | 57 | 1,450 | 0 |
| Negated second checkpoint | 1 over 20 | 36 | 925 | 4 |
| Warm start from second checkpoint | None | 28 | 696 | 4 |
| Full replay from zero | Earlier comparisons | 57 | 1,450 | 0 |

Of the 336 distinct placements of the second teacher's three nonzero
weights among eight coordinates, 112 give the correct preference,
152 reverse it and 72 tie. These are exact counts. The reported
student runs cover all three outcomes. The earlier checkpoint
helps through its specific ranking. It costs more student evaluations
than an unassisted fit. Full replay uses the same number as the
successful advice run. This is evidence of a reusable preference
in an exposed setting, with no measured search speedup.

## Reproduce

The first command emits the student's weights. The second verifies
the complete comparison and mutation tests. Both use Python 3.12
and the standard library.

```sh
python3 -IBu bench/routed_student.py
sh tools/check-routed-transfer.sh
```

For an isolated check, the only required files are
`algofoundry/__init__.py`, `algofoundry/routed.py`,
`algofoundry/routed_transfer.py`, `bench/routed_train.py`,
`bench/routed_student.py` and `model/routed-teacher.json`.
The trainer supplies generic operations on current examples. A test
traces the 37 generated triples and blocks `builtins.open` and
`Path.open` during the fit. The CLI reads the complete earlier model
before deriving the preference. A separate run in a directory with
only those six files regenerated the final 96 bytes exactly. The
verifier separately reads the old and new data to assess the result.
