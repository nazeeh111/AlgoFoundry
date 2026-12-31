#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/field_exposed.py
"$py" -IBu bench/field_fit.py
"$py" -IBu bench/field_run.py
"$py" -IBu verification/field.py
