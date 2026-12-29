#!/bin/sh
# Read-only reproduction from the repository or anc/ of the full paper kit.
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
py="${PYTHON:-python3}"
"$py" -IBu verification/routed_paper.py
"$py" -B -m unittest discover -s tests -p 'test_routed_paper.py' -v
sh tools/check-routed.sh
sh tools/check-routed-transfer.sh
sh tools/check-routed-stream.sh
sh tools/check-routed-sum.sh
sh tools/check-weighted-edge.sh
sh tools/check-response-search.sh
"$py" -B -m unittest discover -s tests -p 'test_response_panel.py' -v
"$py" -IBu verification/routed_paper.py --panel
"$py" -IBu verification/response_findings.py
