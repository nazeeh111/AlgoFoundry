#!/bin/sh
# Run from a full repository with the first protocol revision in history.
set -eu
py="${PYTHON:-python3}"
"$py" -IB tools/reduction_lock.py verify
"$py" -B -m unittest -v tests.test_reduction_lock tests.test_reduction_physics
"$py" -IBu bench/cancellation_net.py
"$py" -IBu bench/reduction_panel.py
"$py" -IBu verification/reduction_panel.py
"$py" -IBu tools/reduction_report.py
