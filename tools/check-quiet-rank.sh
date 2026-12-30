#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu verification/routed_quiet.py
"$py" -IBu bench/quiet_fit.py
"$py" -IBu verification/quiet_prior.py
"$py" -B -m unittest discover -s tests -p 'test_quiet_rank.py' -v
