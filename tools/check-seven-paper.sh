#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu verification/seven_tables.py
sh tools/check-routed-quiet.sh
sh tools/check-quiet-rank.sh
sh tools/check-quiet-trial.sh
sh tools/check-quiet-game.sh
"$py" -IBu verification/seven.py
"$py" -B -m unittest discover -s tests -p 'test_seven.py' -v
