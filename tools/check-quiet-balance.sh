#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu verification/routed_quiet.py
"$py" -IBu verification/quiet_game.py
sh tools/check-quiet-panel.sh
"$py" -IBu bench/balance_fit.py
"$py" -IBu bench/balance_witnesses.py
"$py" -IBu verification/quiet_balance.py
"$py" -IBu verification/balance_face.py
"$py" -IBu verification/balance_sources.py
"$py" -IBu bench/balance_eval.py
"$py" -B -m unittest discover -s tests -p 'test_quiet_balance.py' -v
