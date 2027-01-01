#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/priority_study.py
"$py" -IBu verification/priority.py
"$py" -B -m unittest discover -s tests -p 'test_priorities.py' -v
