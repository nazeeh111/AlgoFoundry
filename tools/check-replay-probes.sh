#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/replay_probes.py
"$py" -IBu verification/replay_probes.py
"$py" -B -m algofoundry.replay_probes
"$py" -B -m unittest discover -s tests -p 'test_replay_probes.py' -v
