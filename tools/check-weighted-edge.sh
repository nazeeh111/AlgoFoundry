#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -B -m unittest discover -s tests -p 'test_weighted_edge.py' -v
"$py" -B -m algofoundry.weighted_edge
"$py" -IBu bench/weighted_edge.py
"$py" -IBu verification/weighted_edge.py
"$py" -IBu bench/weighted_cost.py
"$py" -IBu bench/weighted_prepared.py
