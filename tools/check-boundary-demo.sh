#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu demo/boundary/weights.py
"$py" -IBu demo/boundary/check.py
