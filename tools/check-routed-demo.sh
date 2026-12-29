#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu demo/routed/assemble.py
node demo/routed/preview.cjs
"$py" -IBu demo/routed/check.py
