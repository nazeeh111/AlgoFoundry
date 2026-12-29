#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu verification/routed_sum.py
"$py" -B -m unittest discover -s tests -p 'test_routed_sum.py' -v
