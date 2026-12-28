#!/bin/sh
# From the project root or anc/ in the offline source archive.
set -eu
py="${PYTHON:-python3}"
"$py" -B -m unittest discover -s tests -p 'test_ratio_*.py' -v
"$py" -IBu verification/ratio_bounds.py
"$py" -IBu verification/ratio_edits.py
"$py" -IBu verification/ratio_subsets.py
"$py" -IBu verification/ratio_schedule.py
"$py" -IBu bench/ratio_study.py
"$py" -IBu verification/ratio_study.py
