#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu verification/quiet_game.py
"$py" -IBu bench/quiet_game.py
"$py" -IBu bench/quiet_witnesses.py
sh tools/check-quiet-panel.sh
"$py" -IBu bench/quiet_orders.py
"$py" -IBu verification/quiet_orders.py
"$py" -IBu bench/quiet_deploy.py
"$py" -B -m algofoundry.quiet_game
"$py" -B -m unittest discover -s tests -p 'test_quiet_game.py' -v
