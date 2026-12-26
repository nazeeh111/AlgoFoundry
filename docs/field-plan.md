# Do the weights transfer to different instruments?

This is a prospective test of a frozen policy. Use the first public
commit containing this file as the seed for **all** 432 scored tasks.
The learner has seen seven other measurement families and extensive
diagnostics. No scored field has been generated at registration.
We have tested the suite machinery on 24 separate tiny instruments,
three hand-built stress inputs and numeric prompt probes. These expose
the new domain definitions. No weight update used them.

## What would count as learning?

The [primary checkpoint](../model/correction.json) is the fifth stage of
the five-stage [continuous feedback experiment](correction.md). It is
byte identical to stage four. The 46 coefficients choose successive
integer decisions, then use the observed error to choose a change on
failure. The algorithmic hypothesis is that a signed comparison of two
unfinished filters plus a learned diagnosis of a failed filter carries
between different measurement equations. One complete program matters
even if the second works.

The learner is never given task names, families, another agent's path,
a reference numerator, a proof tree or past target outcomes. The main
test supplies the real optimum, the selected inactive basis, and a
common certified bit depth. A separate end-to-end test measures the
work to find that depth. It is possible for one comparison to improve
while the other gets worse. All methods use the same parameterization
and prefix observations where applicable. The comparison does not test
a model's ability to invent a new representation without that support.

## Unseen families

Write the unrestricted vector or image as $v$. The noisy readings have
ideal values $(v,Cv)$ for a nonnegative integer matrix $C$. The target
is $t^\top v$. For gain $g=2^b$, every integral formula exact on every
input field has the form

$$
        (g t-C^\top z,\ z)/g,\qquad z\in\mathbb Z^s .
$$

This follows by equating each coefficient of $v$. These families have
no polynomial interpolation constraint. The geometry of the additional
channels, distribution of observation costs and targets all change.
The same integer chart machinery and perturbation bound still apply.

* **Heat.** Record extra samples after one to four steps of cyclic
  diffusion with kernel $(1,2,1)/4$. Multiply a sample at time $j$ by
  $4^j$ and scale its uncertainty accordingly. Generate one probe in
  each of $s$ disjoint arcs before a common cyclic rotation. The signal
  has 12, 15, 18, 21, 24 or 27 sites.
* **Aperture.** Each exposure integrates a rectangular image through
  a mask of integers from zero through three. In each mask pin one
  fully open and one closed pixel. The six image shapes are $3\times4$,
  $4\times4$, $4\times5$, $5\times5$, $5\times6$ and $6\times6$.

For each family take six scales, $s=4,\ldots,9$ extra channels, and
two layouts. Each of the resulting 72 instruments has three profiles.
The uniform and unequal profiles sum the target half of a field, with
1 percent tolerance above the best real-valued noise. The shift profile
changes the target to a signed difference of the halves and tightens
the tolerance to 0.2 percent. The last two profiles share uncertainties.
The [generator](../algofoundry/fields.py) fixes the exact integer
bounds and seeded draws. The [reader](../verification/fields.py)
regenerates the specifications, evolves impulses instead of using
binomial coefficients, checks duality and a smaller-depth exclusion,
and realizes opposite extremal sensor errors on a signed input.
Every unique case stays in the panel, including integer optima, easy
problems and cases unreachable by any adjacent-rounding path.

## Fixed-depth controls and budget

Compare the first and second opportunities to succeed. The maximum is
two complete proposals per task, ending at first success. Charge a
repeated proposal. Never recycle unused trials. At most $2h-1$ distinct
prefixes may be expanded where $h=s-1$. Both branches of one prefix
use continuous estimates. Only submitted paths can be priced. Cached
prefix calculations and terminal results stay inside a method and
task. The depth and real geometry are common inputs. Method order is
rotated by a seeded digest and times recorded. Terminal trials and
prefix limits are matched. Training budgets, arithmetic and latency
are reported separately.

The 40 [local controllers](../bench/field_agents.py) fall into these groups.

* the initial forecast, stages one and three and the trained weights
  (stages two and five duplicate checkpoints one and four respectively),
* binary, mixed, reversed feedback, partial feedback removal, fixed
  proposals, reversed curriculum, and interleaved curriculum,
* three single-stage fits, three retrospective fixed-section fits,
  branch-only and retry-only interventions, and the restored
  [directed retraining](omissions.md) at 2-041,
* seven fixed feature rules, a two-rule portfolio, two width-two beams,
  two distinct pseudorandom paths and five-neighbor retrieval
  from the actual training log,
* two-visit PUCT and one-discrepancy search, each using uniform,
  previously trained 32-weight, ridge and evolutionary priors.

The historical sample-removal choice is exploratory on the source.
The deployed field model was chosen before seeing any new cohort or
field scores. Additional diagnostic variants cannot replace it.

### A frozen language model

The 41st controller is [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B)
in the [Ollama Q4_K_M release](https://ollama.com/library/qwen3:0.6b).
Use the pinned 522,640,096-byte GGUF, SHA-256
`7f4030143c1c477224c5434f8272c662a8b042079a0a584f0a27a1684fe2e1fa`.
[Local inference](../bench/frozen_qwen.py) uses the stored quantized
weights and full hidden states with only digit outputs. There is no
external call or additional gradient update. Earlier [format probes](../results/field-pilot/pairs.json)
exposed positional bias, motivating comparison in both orders.

The [fixed prompts](../bench/qwen_policy.py) present normalized
forecast, residual and energy costs. After failure, the model ranks
which decision to reverse from the half-step cost, local slope and
original forecast. Subtract the swapped logit margin and round to
five decimals. A branch tie selects zero. A repair tie selects the
earlier decision. The frozen instructions are cached. Log every
prompt digest, pair of digit logits, suffix token count, decision
and reversal. Run batches of 12 cases with independent attention.
The [standard reader](../verification/field_panel.py) checks from
the recorded logits. Recomputing the logits requires the pinned file.
This is one small frozen model in a constrained interface. Even a
clear victory would not establish an advantage over frontier coding
agents with large tool budgets.

## Endpoints and decision rule

On each instrument profile the cost is the number of failures,
$2-S_1-S_2$, where $S_j$ means success within $j$ proposals. Report
both success counts, paired gains and regressions, ties, distinct
prefixes, trials, elapsed and CPU times. For each opponent subtract
the trained cost from its cost. Sum differences across the three
profiles on each instrument before testing. Within a family, use the
one-sided exact tail of the sum after independently flipping the sign
of each nonzero instrument difference. Zero differences are ties.
For the shift subset take just the corresponding profile. The
[scoring code](../bench/field_metrics.py) computes the tail by
integer convolution. It assumes independent, exchangeable difference
signs under the null. The panel is a finite simulation, so we also
report the counts without relying on this statistical assumption.

Call a paired comparison positive only with lower total cost and
one-sided probability below 0.05. The following claims are separate.
Each requires **all** its constituent comparisons to be positive.
We will not promote individual nominal findings among many comparisons
as independent discoveries.

1. Transfer requires beating the initial forecast separately in both
   domains.
2. Cumulative improvement additionally requires beating stages one
   and three separately in both. This tests retained improvement over
   earlier checkpoints. Monotone improvement every stage is already
   excluded by identical weights.
3. Shift robustness requires beating the initial rule separately in
   each signed-contrast subset.
4. Superiority to the search controls requires beating each fixed
   rule, portfolio, beam, random pair, retrieval, PUCT, discrepancy
   and frozen language controller in both domains.
5. The strongest claim requires beating **every** other controller
   on each domain. Missing agents or unresolved tasks preclude it.

## Unknown precision and diagnostics

Start from the real optimum without a reference depth. Compare
ascending search, an inner-volume estimate followed by exact search,
and the same estimate with up to two attempts at that depth using
initial, trained or intervention weights. Cap each solver at 20,000
continuous subproblems and depth 80. Count all failures, completions,
pivots and branches separately. Verify every returned numerator and
lower certificate, requiring agreement on the minimum depth. If all
methods fail on any input, mark the fixed-depth evaluation incomplete.
No input substitution, reseeding or alteration of the primary policy is
allowed. If a technical defect requires correction, preserve the
original seed and disclose the effect.

After locking the scores, audit the attainable ceiling of the path
grammar, every [removal model](deletion-plan.md), and variation among
tied source optima. The all-direction restored winner is another
high-cost diagnostic. These require extra evaluations and do not enter
the primary comparison. Report the diagnostic work and any differences
between training gains and actual deployment cost.
