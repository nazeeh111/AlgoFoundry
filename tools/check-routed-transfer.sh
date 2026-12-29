#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/routed_student.py | cmp model/routed.json -
"$py" -IBu bench/routed_transfer.py
"$py" -IBu verification/routed_transfer.py
"$py" -B -m unittest discover -s tests -p 'test_routed_transfer.py' -v
