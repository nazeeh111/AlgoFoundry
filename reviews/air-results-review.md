# Independent check of the experiment-order comparison

A bounded fresh-context review examined the frozen protocol, the public
comparison tables, the post-study shared-order theorem and its two
implementations. It found no consequential discrepancy in the numerical
claims. This was an independent model-assisted check, with no human
referee. The reviewer reported comparing literal purchase and
failure-order calculations on 720,000 shared permutations of small
synthetic games. The repository provides its own rerunnable
[permutation tests](../tests/test_shared_ties.py) and an
[independent purchase-tree verifier](../verification/air_ties.py).

* **T1. Scope of the theorem.** A success removing another unrelated
  unpaid test would break the terminal payment formula. The statement
  now requires the pending offers to be precisely the potential
  offers given the current failures, minus previously paid successes.
  Both algorithms meet this requirement by construction.
* **T2. Statistical assumption.** A single random sign shared by
  all months can be exchangeable while making an all-positive
  realization much more likely than independent flips. The results
  now state conditional sign invariance under all independent flips.
  The uncertainty about seasonality remains. No decision changed.
* **Evidence boundary.** The review did not include raw calibration,
  repository history or complete logs from before and after a host
  restart. The project checks these separately. The first log contains 57 episodes.
  The next lists all 84, including the 57 whose receipts the code
  checked before resuming. Paired file modification times show that
  only the other 27 were newly written. Each pair of stored
  trajectories and timings agreed with its archived copy. The
  verification code binds source and data to the public protocol
  and checks the calendar, actor list and individual payments. This
  cannot establish an undisclosed-access history.

Both the 65–74 trial gap against impact and the sign reversal against
the preceding checkpoint are retrospective. None of the three
registered success conditions passed. The 11.88 ms calculation is a
break-even estimate conditional on constant query prices and the
recorded processor times.
