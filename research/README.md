# Exploratory history

The scripts here predate the training lock. After building the project,
run `python3 -m research.graphpilot` for the greedy-teacher graph pilot and
`python3 -m research.adapt` for the feedback pilot. The text logs in
[results/development](../results/development) are their original console
records. They use fixed seeds, one worker and CPU timers. The AF2 exploratory
baselines and their commands are in the same results directory.

The first pilot used development shapes and sampled loose filters. It
improved over initialization but lost to conflict count on jagged shapes
in one pass. The second pilot measured a new data collector on held-out
scalar filters within the same distributions, which informed the locked
comparison. Neither pilot checkpoint initialized AF3. Earlier model source
and history remain accessible in git. Rerunning a pilot with the final
native implementation can change timings and instrumentation.
