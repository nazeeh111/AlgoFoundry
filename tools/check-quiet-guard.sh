#!/bin/sh
set -eu
py="${PYTHON:-python3}"
sh tools/check-quiet-balance.sh
"$py" -IBu bench/guard_fit.py
"$py" -IBu verification/quiet_guard.py
"$py" -IBu bench/guard_eval.py
"$py" -B -m unittest discover -s tests -p 'test_quiet_guard.py' -v
