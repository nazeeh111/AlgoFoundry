#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/field_exposed.py
"$py" -IBu bench/field_fit.py
"$py" -B -m unittest discover -s tests -p 'test_quiet_field.py' -v
