#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/gate_replay.py
"$py" -IBu verification/gate_four.py
"$py" -IBu verification/gate_game.py
"$py" -B -m unittest discover -s tests -p 'test_gatecodec.py' -v
