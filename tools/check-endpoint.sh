#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -B -m unittest discover -s tests -p 'test_endpoint.py' -v
"$py" -IBu verification/endpoint.py
"$py" -IBu bench/endpoint_cost.py
