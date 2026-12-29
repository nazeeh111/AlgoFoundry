#!/bin/sh
set -eu
py="${PYTHON:-python3}"
"$py" -IBu bench/routed_stream.py
"$py" -IBu verification/routed_stream.py
"$py" -B -m unittest discover -s tests -p 'test_routed_stream.py' -v
