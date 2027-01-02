#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu verification/vote_tables.py
sh tools/check-quiet-guard.sh
sh tools/check-field.sh
sh tools/check-priorities.sh
sh tools/check-acquire.sh
"$py" -IBu verification/vote_tables.py
