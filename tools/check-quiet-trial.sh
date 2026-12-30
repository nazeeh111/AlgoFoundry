#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/quiet_exposed.py
"$py" -B -m unittest discover -s tests -p 'test_quiet_trial.py' -v
