# Can the last operation also be learned?

The registered message experiment supplies a final logical OR. Review
identified this assumption as consequential. Can two **matched** examples
force the final reduction as well as the hidden link messages?

## Discovery history

An exploratory truth-table search after review considered unlabeled trees
with odd cycles capping all leaves. Each fully expanded junction has
degree three. A link has length five or six. The pilot compared all
assignments on internal chains with at most five internal junctions,
a four-junction fork and one five-junction branch shape. It used an
algebraic parity test to skip unpromising pairs. It surfaced a
five-junction chain, with masks 48 and 3, as a candidate. The earlier
128-choice pair left 42 programs in the larger grammar below. We verify
both counts with a separate exhaustive enumerator using actual optima.
This is hypothesis generation from a known recurrence, not an independent
held-out success.

## Two classes to test

1. On subcubic trees allow an arbitrary symmetric truth table for the
   outgoing bit when there are two other incoming messages and an
   independent unary truth table for one. Keep the anchor bit, the
   three readout bits for ordinary proposals, and the removed readout.
   Replace the final logical OR by any of the six commutative associative
   binary operations on two symbols. Fold the proposal bits, without an
   extra output map. There are 6,144 settings. All remaining leaves are
   anchors in these inputs. No empty fold is needed.
2. For actual learning, retain the original associative fold followed
   by a unary map at the internal nodes, which permits unseen degrees
   by sharing. Learn the final fold independently. This gives 4,608
   settings and 26 trainable logits. All options and logit group orders
   follow the preceding model. The last group has the six operators
   in the same order as the first fold. There is no special preference
   for OR. If no joint fit exists, report the failure.

The stronger combinatorial check enumerates every placement of five-
and six-edge links in every unlabelled tree shape with one to four
internal junctions and the remaining ports leading to terminals. It
also includes both five-junction shapes. Fix terminal cycle length 19.
For each, supply as the target the single answer of whether at least
one of the student's maximizing degree-two proposals is unsafe.
Count pairs that identify exactly two equivalent programs among
the 6,144. Compare options on the same skeleton, with the same number
of long links and the same independence number. Report the first
success in the ordering by junction count, chain before fork, number
of long links, mask of safe option, then mask of unsafe option.
A minimum within this search has no implication for different graph
classes or arbitrary query budgets.

## Additional fitting trial

The nominated chain has five internal junctions in a row, with two
terminal links at each end and one at every interior junction. Two
links have length six. In the negative example these are the two
terminal links at the left end. In the positive they are the two
leftmost internal links. All other links have length five. Rebuild
both matrices and scalar lifts, solve every first-move problem and
check equality of votes and cost. The nominated pair stays fixed
even if an earlier qualifying pair is found.

Repeat the original selector optimizer on the 26 logits over all
4,608 settings, using the same five seeds, initialization distribution,
96 updates per bit, learning rate, loss and Adam constants. Run
both presentation orders, each example twice alone, and inverted
answers in the forward order. Keep the decoded programs even if
they do not fit. If a control has no consistent program, stop that
fit at the first inconsistent bit and record it. For comparison
run both orders of the earlier 128-choice pair under this larger
model. Retain seed 101 of the forward five-junction fit regardless
of outcome.

Report how often the optimizer recovers a correct rule and the
number of consistent settings. Replay the existing 192 inputs and
128 ordinary trees as a **retrospective** test. In addition to
singleton tree decisions, use all proposals together and fixed
consecutive groups of up to four on each ordinary tree. These tests
can expose mistakes of the final reducer. Keep the results separate
from the already locked transfer trial. The prospective evidence
in this extension concerns the optimizer and enumeration only.
