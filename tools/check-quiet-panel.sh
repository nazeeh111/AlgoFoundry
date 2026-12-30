#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/quiet_panel.py
"$py" -IBu verification/quiet_panel.py
