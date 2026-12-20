# Independent review of the transfer algebra

Packet `5159da68d7c3e571530e4a63661a6af1b49bb431664edb75277cf59b41e7a512`.
These are the four interim returns, preserved verbatim. The reviewer
reached its usage limit before a final report. All conclusions below
are internal checks and are subject to reproduction.

## 1

Confirmed a sign error in verification/connections.py lines 35–41. `order[i]>order[j]` for j<i counts noninversions. This flips every 3×3 determinant. work/inter-algebra.log reports −1 for matching but the pinned matrix has det +1, consistent with −d in docs/connections.md. Change to `<`, test identity in orders 2,3,4 and regenerate the log. Nonzero and change-of-basis conclusions survive. The core rank and lower bound arguments look valid.

## 2

Independent BigInt evaluation of pinned tensors for four initial and four classical models plus repaired distance passed all 103,176 comparisons (11,464 parent arrays with marks across 873 nonempty topologically numbered forests up through six vertices). Direct alternating sums used brute matching, Bernoulli retention, paths and degree-counted connected subsets. Independent Gram determinants in order matching, reliability, pairs, mixture, repaired distance are +1, +4/9, −9/16, +3/4, +1. Remaining precision issues: `Algebra.rank` is program width for all-zero oracle (2 vs true 0) and initial distance (3 vs true 4). API rational only, nonempty forests. Verifier checks results/interaction/selected.json absent from packet rather than supplied model/interaction.json. I will compare supplied payload directly and check row identities before final.

## 3

Strong sharpness test that even the separate P5 probe misses. Let F=sum_v [C(deg v,2)+C(deg v,3)], G=sum_v [2^deg v−1−deg v]. They agree on all max-degree-three forests, including P1–P5 and K1,3, but F(K1,4)=10 and G(K1,4)=11. G counts all stars of size ≥2 edges, so (d,r₀,s₀)=(1,0,1) and R=3. F has full rank exactly 4. Root coordinates (1,F,t,C(t,2)) for root degree t span via centered stars t=0…3. Cross score is tu+tC(u,2)+uC(t,2), giving invertible Gram. The detached context (0,1,0,0) is already present, so no rank rise. Separately, #3-edge paths has R=4 with d=0 and only P1–P3 queried even under repair=True (a zero self-residual prevents extension). These illustrate limitations outside the promised class.

## 4

Also independently reimplemented row calculation and matched 5,872 edge outputs across the same 873 forests with unit and signed nonuniform weights. All 11,464 marked inputs also satisfied the minimal subtree sign rule using branch availability from exhaustive matchings. Pinned model/interaction.json equals matching.fit.model exactly by JSON. These are in-memory reimplementations, not execution of the Python scripts.
