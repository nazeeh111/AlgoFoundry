#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/acquire_compile.py
"$py" -IBu verification/acquire.py
"$py" -IBu bench/acquire_fit.py
"$py" -IBu verification/acquire_labels.py
"$py" -IBu bench/acquire_cost.py
"$py" -B -m unittest discover -s tests -p 'test_quiet_acquire.py' -v
