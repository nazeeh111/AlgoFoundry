#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu demo/seven/assemble.py
"$py" -IBu demo/seven/check.py
