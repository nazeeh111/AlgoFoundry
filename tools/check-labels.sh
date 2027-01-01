#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu demo/labels/assemble.py
"$py" -IBu demo/labels/check.py
