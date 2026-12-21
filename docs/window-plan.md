# How much can one additional observation change the answer?

This is a follow-up after the [two width studies](missing-results.md).
For each width we again fix the degree at N minus three. Adding an
observation raises the required reproduction degree by one. We do
not compare to reusing the earlier formula at a fixed degree.

Among the observed data, widths 1,536, 1,537 and 1,538 have minimum
depths 27, 20 and 27. We inspected the following alignment on the
available sequences through r=9. With $X=2^r$ put
$$
 N_0=3X+3(-1)^r+4.
$$
An earlier wide-panel case also certified $a_{98304}=42$, the lower
neighbor at r=15. These observations motivate the claims below.
No other new triple at r between 10 and 19 has been tested.

1. Check whether the center has depth $2r+2$ and both adjacent widths
   have depth $2r+3\lceil\lfloor r/2\rfloor/3\rceil+3$. Test all
   three widths at every r from 10 to 19. Keep all exceptions.
   Use direct rank and sorted certificates or independent affine and
   interval bounds. Do not infer a permanent onset from finite
   agreement. The question of sharp onset is secondary.
2. Try to prove a uniform local law for r at least 20. Put
   $N=3X+4+\ell$ with $|\ell|\le\max(4,X^{1/4}/10)$.
   With $b=\ell-3(-1)^r$ and $m=\lfloor r/2\rfloor$, predict $2r+2$
   if b is divisible by nine. If three divides b but nine does not,
   predict $\lceil5r/2\rceil+4$. Otherwise take $t\in\{0,1,2\}$
   with $b\equiv\pm2^t$ modulo nine. Predict
   $2r+m+3+((-m-t)\bmod 3)$. Investigate both the growing window and
   the optimality of its exponent.
3. Resolve whether the upper limit of
   $|a_{N+1}-a_N|/\log_2 N$ is exactly one half. Look for a general
   result about any fixed odd multiplier in place of three. Test
   where such a generalization ceases to hold.

The arithmetic step is to expand $C/(3X+\ell)$ to isolate a residue
with denominator nine and a small quadratic remainder. The hypothesis
and planned tests are analytic work after examining a failure of
smooth scaling. They are unrelated to the score of any learned model.
