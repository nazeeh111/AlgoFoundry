#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/routed_quiet.py
"$py" -IBu verification/routed_quiet.py
"$py" -IBu verification/quiet_worlds.py
"$py" -B -m algofoundry.routed_quiet
"$py" -B -m unittest discover -s tests -p 'test_routed_quiet.py' -v
