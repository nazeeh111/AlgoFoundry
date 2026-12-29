#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -B -m unittest discover -s tests -p 'test_response_search.py' -v
"$py" -IBu bench/response_train.py
"$py" -IBu verification/response_oracle.py
"$py" -IBu verification/response_wall.py
