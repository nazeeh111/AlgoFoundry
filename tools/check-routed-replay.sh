#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/routed_replay.py
"$py" -IBu verification/routed_replay.py
"$py" -IBu bench/replay_cost.py
"$py" -B -m algofoundry.routed_replay
"$py" -B -m unittest discover -s tests -p 'test_routed_replay.py' -v
