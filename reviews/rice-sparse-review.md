# Review of the zero-update and one-bit bounds

A separate fresh-context reviewer received a fixed packet containing
the two claims, the basic counting lemma, the implementations and
selected checks. The review was limited to the packet and independent
calculations. The reviewer could change the decision to release the
claims. It was a bounded model-assisted check, with no external referee.

The reviewer recovered all retained joint widths and the number of
states introduced at each layer. This reproduced every refresh cost,
the feasible interval 34 through 39 and its optimum. The independent
calculation also gave the two small examples requiring an extra bit,
the odd base cases of the general proof, and the counts 3,980,441
and 4,340,110 for the position-free representation. The reviewer
checked the substitution of the omitted top column. The native
executable was run separately by the project.

**S1. The Python reference remembered which books it used.** The
reviewer predicted that `[1,1,65535]` and `[65535,1,1]` would end
with the same ID but different lazy caches. Running the two inputs
on fresh 64-by-16 reference objects confirmed ID 712 for both and
three versus two entries. Each table depends only on the public
parameters. Which tables were kept depended on the stream.

The reference now materializes the entire ordered tuple of books
before any observations. Its offsets are fixed at construction.
[The regression](../tests/test_rice_clock.py) checks every layer
is present before the first input, the common ID, the answer with
zero padding and unchanged instance attributes. All seven tests of
the zero-transition and stationary code passed after the change.
The recomputed layer profile was identical. The native two-table
implementation already built its tables at construction.

The counting results concern retained information. They do not give
a bound on interpreter memory, transition scratch space or program
tables. The finite-state guarantees rely on the announced length and
properly framed disjoint inputs. The number of schedule positions and
state IDs tested is different from the number of possible transitions.
