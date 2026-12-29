#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/routed_train.py
"$py" -IBu verification/routed.py
"$py" -IBu bench/routed_interventions.py
"$py" -IBu verification/routed_interventions.py
"$py" -B -m unittest discover -s tests -p 'test_routed.py' -v
