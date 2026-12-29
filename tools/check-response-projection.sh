#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -B -m unittest discover -s tests -p 'test_response_regret.py' -v
"$py" -B -m unittest discover -s tests -p 'test_response_projection.py' -v
"$py" -IBu verification/response_guarantees.py
"$py" -IBu bench/response_projection.py
