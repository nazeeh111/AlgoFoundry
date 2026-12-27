# Before testing transfer from numerical filters to lossless coding

The first public commit containing this protocol, pilot receipts, frozen
[priority weights](../model/trial-order.json) and evaluation drivers
provides the 40-character seed. The scored months cannot be priced,
used to fit an agent or searched until that revision is public. This is
a chronological holdout inside a public dataset. The raw inputs are
available and passed format, precision, duplicate and coverage checks.
There has been no evaluation on the later months. Corrections must
preserve the original seed, describe their scope and keep evidence of
the first run.

**Hypothesis.** An ordering trained to minimize the number of trials
needed to discover an exact filter policy will also reduce the trial
cost of discovering a coding policy. The two tasks share an abstract
interface of two ordered proposals per action and one-bit feedback.
The numerical operators, generated programs and price functions differ.
A positive result would show transfer of experimental priorities in
this interface. All correct policies must ultimately reach the same
empirical optimum. This experiment cannot show a better final coding
rate due to the order alone.

### Public record and independent replay

The [registration check](../tools/air_lock.py) requires the public
main tip to match the commit that introduced this file. It binds
the seed to the code, schedules, trained parameters, inputs and pilot
receipts by file digests. Publish that record and the seed in a
second commit before running the first calibration in a clean clone.
The scorer separately requires both complete calendars. A verified
match authenticates the reproducible inputs. As with any public-data
experiment it cannot prove that no one ran an undisclosed trial.

Run `python3 -I tools/air_lock.py history` from a full Git checkout
to compare the recorded files with the registration commit. The
`check` mode verifies the contents without requiring Git history.
Calibration, search and verification require this receipt for the
held-out partition. Archive each first-run trajectory and timing
alongside its input checks.

## Inputs and exposed data

Use [Chen's Beijing Multi-Site Air Quality data](../data/air/README.md)
from March 2013 through February 2017. We chose PM2.5 and dew point
after a schema audit because both have exact integer representations
in tenths. Keep missing observations. An episode contains the
available station series for a given month and measurement. Merge
identical monthly arrays including their validity maps, retaining
all contributing site names. Weather readings at multiple sites
sometimes coincide. A duplicate remaining across episodes, a gap
in the underlying hourly calendar or fewer than 96 valid observations
on any series invalidates the study.

March through August 2013 were used for development. The pilot
contains 114 distinct series in twelve episodes. Its calibration
already exposed all 3,648 serialized programs. The remaining 42
months are the study, with 504 particulate and 274 dew point series,
each occurring in exactly one episode. The two groups have 42
episodes each. This is transfer to one coding problem with two
signal types. Months and weather sites need not be independent.
No result on a selected subset can substitute for the complete study.

## Coding task

The [codec](../algofoundry/rice_codec.py) encodes a signed 16-bit
series with missing samples. Send a 16-bit count, five predictor
bits, a factor bit and one validity bit per position. Divide all
observations by ten only if every valid sample is divisible by ten.
Then send the first three valid integers literally. The predictor
uses the last three valid scaled integers $a,b,c$, oldest first.
The 32 possible rules are

$$
 c+\left\lfloor\frac{p(c-b)+q(b-a)+2}{4}\right\rfloor
$$

for $p=-4,\ldots,5$ and $q=-1,0,1$ in that order, followed by
$(8,-4)$ and the median of $a,b,c$. Reduce the prediction error
to signed 16-bit range with wraparound. Fold a nonnegative residual
$d$ to $2d$ and a negative one to $-2d-1$. The decoder reverses
these steps. Code each consecutive group of at most 64 residuals
with its least optimal Rice parameter from 0 to 15. Send a four-bit
parameter, unary quotients ending in one and fixed-width remainders.
Pad the completed frame with zero bits to the next byte.

A separate calibrator prices and round-trips all 32 programs. The
contract is within $\lceil m/512\rceil$ bytes of the minimum, with
$m$ the number of valid observations. The independent checker must
reconstruct every frame using a second implementation, check the
two packed summaries against all 16 parameter prices, and match
all reported byte counts and concatenated frame digests. Charge the
calibration cost separately. Actual label acquisition is replayed
against the cached binary disclosures. This measures how many
calibrated outcomes a learner needs. It does not measure a reduction
in time spent by the calibration system.

## Search language

The [schedule compiler](../algofoundry/air_chart.py) sees the first
96 valid observations and divides those by ten if all 96 permit it.
For each half of 48, compute the predicted residuals after its
three warmup values. In the first chart score by total absolute
residual. In the second score by optimal Rice payload length over
those 45 residuals. Combine the scores of the first and second
halves with weights $65536-t$ and $t$, respectively, for every
integer $0\le t\le65536$. Take the two best distinct programs,
preferring smaller predictor numbers. Replace the programs by
anonymous IDs assigned in order of first occurrence. The checker
recalculates every ordering at both endpoints of every claimed
interval. Each margin is affine so the result holds throughout.

A coding policy can choose a constant chart and tick, or split on
one of four statistics of the original 96 integers and choose an
action on each side. These statistics are minimum, maximum, floor
of 100 times the mean, and floor of 100 times the mean absolute
successive change. The stored field names and all inner tie rules
are those of the [existing optimizer](../algofoundry/center_fit.py).
Absent prices are provisionally successes. A program costs zero on
first success, one if only its retry passes and two on two failures.
The policy class, operating point and tie preference are identical
across methods. Every method must find the exact canonical program
and its value. Verify both with an independent all-price minimization.

## Fixed panel and resources

Each agent receives a clean copy of the anonymous schedules and a
callback returning a single failure bit for a requested pair of
series and ID. There is no shared price cache between agents or
episodes. Only an unresolved first proposal of the current optimistic
algorithm, or an unresolved second after its first has failed, can be
requested. Charge each disclosed bit. Repeated queries, unsupported
lookups, a wrong fit or a missing case invalidate the result.
The priority vector sees only incidence statistics of the anonymous
schedules. The inner optimization also sees the four descriptors.

The [driver](../bench/order_panel.py) fixes 45 runs per episode. A
higher priority wins. Ties prefer the smaller SHA-256 digest of
`seed/episode/tie/i/j` in UTF-8, with zero-based local series and
proposal indices in decimal. Episodes are named `YYYY-MM-pm25` or
`YYYY-MM-dewpoint`. All policies use this same tie order. Within
episodes, stations follow name order after merging duplicates.

* **Primary actor.** Use `direct-4` with the learned integer vector
  from the [four-step acquisition study](experiment-order.md).
* **History.** Also run its three earlier checkpoints. Include
  all four regularized failure predictors fitted to the historical
  query stream, the shuffled-label fit and the reverse of the
  primary scores. The full-data predictive control sees all 16,699
  source responses. The local predictive control uses only pilot
  responses on the 535 distinct proposed task-program pairs.
* **Simple priorities.** Use each of the 15 nonconstant features
  alone with both signs. The label `up-09` means prefer candidates
  appearing first somewhere in both charts. It won the pilot.
* **Search controls.** The shuffle assigns all offers equal scores.
  Batch discloses all current offers before refitting. The adaptive
  impact agent temporarily marks each pending test as a failure and
  repeats the optimization. Prefer the largest increase in the lower
  bound, then the largest number of changed ordered pairs across the
  series, then the smallest fraction of appearances in first position
  floored to ten-thousandths. Equal quantized values use the common
  digest tie rule.
  The simulated outcome has no access to the real price. Log these
  extra optimizations. The comparison equalizes information, not time.

Record CPU and wall time separately. Use the full reference calibration,
complete pilot table, original source training receipts and a separate
order audit. No target outcome changes a weight. Some actors can
coincide. This experiment includes no additional language model.

## Decision rules

For each competitor calculate its query count minus the primary's
count for each episode. Report the sum, episodes favoring each actor
and the exact one-sided probability of at least that sum under
independent random sign flips of the differences. Include zero
differences. Report the number of nonzero observations. With only
four informative months an exact one-sided probability below 1/20
is impossible. A failed test does not establish equivalence. Require strictly positive total savings and a probability
below 1/20 **for each signal separately**. Sign exchangeability is
an assumption. The empirical counts need no such assumption. As a
sensitivity check also sum successive groups of three months and
repeat the calculation on 14 blocks per signal. Do not substitute
this secondary analysis for the primary.

The primary decision requires passing against the shuffle, batch,
full-data predictor, last predictor from purchased labels, adaptive
impact agent and `up-09` together. Cumulative transfer additionally
requires passing against all earlier direct checkpoints separately.
Superiority to the full panel requires passing every other actor.
These are conjunctions. Individual contrasts and further analyses
are descriptive. Publish all outcomes. The [verifier](../verification/order_panel.py)
reconstructs choices, hypothetical interventions, stopping rules,
charges and paired differences.

| Pilot agent | Particulate | Dew point | All |
|---|---:|---:|---:|
| Fourth direct update | 163 | 92 | 255 |
| Third direct update | 162 | 92 | 254 |
| Shuffle | 157 | 93 | 250 |
| Batch | 174 | 104 | 278 |
| Full-data predictor | 160 | 95 | 255 |
| Local predictor | 166 | 90 | 256 |
| Adaptive impact | 153 | 90 | 243 |
| First in both charts | 151 | 89 | 240 |

The [pilot](../results/experiment-order/pilot-check.json) is adverse to
the principal hypothesis. Retaining the source policy after observing
this is deliberate. Any redesign must be labeled separately and
cannot replace the test. Run `sh tools/check-order.sh pilot` to
audit all pilot decisions and frame prices. Append `train` to rerun
the encoders and acquisition policies as well.
