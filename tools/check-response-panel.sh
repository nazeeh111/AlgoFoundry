#!/bin/sh
# Replay the complete first draw from a checkout with its Git history.
set -eu
py="${PYTHON:-python3}"
"$py" -IBu tools/response_lock.py verify
"$py" -B -m unittest discover -s tests -p 'test_response_panel.py' -v
"$py" -IBu bench/response_panel.py
"$py" -IBu verification/response_panel.py
"$py" -IBu tools/response_report.py
"$py" -IBu verification/response_findings.py
