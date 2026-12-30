#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/routed_signs.py
"$py" -IBu verification/routed_signs.py
"$py" -IBu bench/routed_sign_cost.py
"$py" -IBu bench/routed_scale.py
"$py" -IBu bench/routed_ties.py
"$py" -IBu verification/routed_ties.py
"$py" -B -m algofoundry.routed_signs
"$py" -B -m unittest discover -s tests -p 'test_routed_signs.py' -v
