# Coding trial registration

[The first public protocol commit](https://github.com/nazeeh111/AlgoFoundry/commit/a7430c2baf2ee0556265918f049e21a30f90cd83)
supplies the [seed](seed.txt). Its parent is the [state-count
result](https://github.com/nazeeh111/AlgoFoundry/commit/ef7a0e1c529e37ef40255024736033cdeef7a520).
At registration the remote main reference was checked against that
seed. This second commit contains the [file receipt](registration.json).
Calibration requires prior publication of the receipt.

The first attempt to record the seed stopped before calibration. On
Git 2.54.0 (Apple Git-157) the command `git rev-list --diff-filter=A
HEAD -- docs/air-plan.md` returned status 129 and usage text.
`git log --format=%H --diff-filter=A HEAD -- docs/air-plan.md` found
one introduction, at the original seed. The receipt reader now uses
this command. It checks the first reader's own digest, permits only
that file to differ from the original registered inputs, and checks
the new reader against the receipt as well. No pilot or study price,
model, test of significance, episode, acquisition rule or source
record was changed by the correction.

Use `python3 -I tools/air_lock.py history` in a full checkout. The
first-run evidence belongs to this registration even if subsequent
work discovers a stronger policy.
