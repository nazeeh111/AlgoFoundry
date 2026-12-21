# Can a short calculation certify a very wide filter?

This exploratory extension began after the [registered width study](rounding-freeze.md)
had produced its table through 2,051 and six larger cases. The
[asymptotic law](missing-law.md) was frozen before those observations.
We have now seen the last registered values at r=13 in the first
progression and r=12 in the second. In particular the second formula
is wrong at 10 and 11 after being right at 8 and 9. The first matches
from 9 through 13. These data cannot determine where either pattern
starts holding forever.

Test the following stronger assertions, for site one with two extra
observations, degree N minus three, unit absolute error and one
percent excess over the best real worst-case bound.

1. The two formulas hold permanently from r=9 and r=12 respectively.
   Try a finite normal approximation with an explicit error bound for
   the tails of both sequences. Treat the uncovered powers in between
   by a separate integer argument. The three new finite cases at
   r=13,14,15 in the second progression have not yet been run. Preserve
   any disagreements and adjust the conjecture if required.
2. A calculation polynomial in the bit length of N can often give both
   the minimum fractional depth and a compact filter without expanding
   a single binomial coefficient. Seek a proof that it certifies a set
   of widths of density one, allowing explicit abstentions elsewhere.
   A direct median search remains an exact fallback. The compressed
   description does not reduce the number of measurements in the
   expanded filter or make its exponential noise gain practical.

Use a deterministic exercise of the resulting certificate on bands
with lower endpoints two to powers 16, 20, 24, 32, 40, 64, 96, 128,
192, 256, 512 and 1024. In each band split the interval of h=N-4
into 256 equal consecutive blocks. Take one offset in each block from
SHAKE-256 of the ASCII string
`d7a63e2e9641610fda544484c55970792035a026/wide/r/index` using the
decimal exponent and decimal zero-based block index. Use the low
r minus eight bits of the big-endian integer from the first ceil(r/8)
bytes. Include all outcomes and check every issued certificate by
separate code. This is a deterministic stress test, not an estimate
of a population by independent sampling. Keep clocks and exact output
separate. No neural model is being tested in this extension.
