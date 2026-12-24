# A fine-scale test of the critical phase

This follows the [compressed-width plan](compressed-plan.md). All 18
of its near-transition cases are exposed for this purpose, including
the case where an upper depth of 121 at precision 16 became an exact
102 at precision 32. The statements below were motivated by those
data. No altered tolerance or signed phase experiment was run yet.

## Questions

1. At **fixed width**, can a vanishing change in admissible noise
   require a number of extra bits of order the logarithm of the
   width? Seek a sharp upper limit as the allowed excess tends to
   one percent from below. For the exposed case
   $N=281474976713251$, test whether reducing one percent to
   **0.9996 percent** changes 102 to 121. Check both minima by
   independent inequalities, including a lower bound at 120.
2. For $X=2^r$, $h=N-4=X+\ell$ and
   $|\ell|$ near $\sqrt{2t_*}X^{1/4}$, one can have a critical
   integer v at which the phase
   $\delta=h\sqrt N(C+hv)/(2C)$ has magnitude near $t_*$. Minimize
   the normalized augmented norm continuously over the other
   variable. Does the upper allowed magnitude shift with the **sign**
   of the phase? Write $\mu=F'(t_*)$,
   $\nu=F(t_*)-t_*\mu$, $\alpha_*$ for the optimal Gaussian
   constant there and $\kappa=2\alpha_*+t_*\nu/\mu$. Predict a
   displacement of $\operatorname{sign}(\delta)\kappa/\sqrt N$
   plus a remainder of order $1/N$. Try to deduce the effect of
   integer w and an exact transition at the high bit depth.
3. Make the directional prediction falsifiable independently of the
   integer width spacing. At $N=2^r+17$ for each
   $r=12,16,20,24,32,40,48,56$, set the signed phase to
   $+d/\sqrt N$ and $-d/\sqrt N$ in two continuous profiles with
   $d=\lfloor\sqrt{N}t_*\rfloor$. For selecting d only, substitute
   $200076084670672923/10^{18}$ for $t_*$. These choices give
   rational v at unit gain. Let $M_+$ and $M_-$ be the two observed
   norm minima in the original units, R the unrestricted real optimum.
   Predict $M_- > M_+$ and
   $$
   \frac{\sqrt N(M_--M_+)}{2R}
     \longrightarrow \frac{\mu\kappa}{F(0)} .
   $$
   Compute outward bounds on this quantity using compressed
   objectives at p = 48, with separate verification of the real
   dual and both median signs. Cross-check at $r=12$ against direct
   expansion. Keep discrepancies. This comparison isolates the
   continuous effect. The fractional v would generally violate
   the integer requirement on an actual filter.

These are analytical extensions. They provide no new held-out
learning data. No use of a trained policy in these calculations
is proposed.
