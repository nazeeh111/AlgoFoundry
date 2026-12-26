#!/bin/sh
# The default checks the archived runs, including every final policy.
# "train" redoes the full leave-one-out training and five cold starts.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/omissions.XXXXXX)
echo "Writing to $out"
if [ "${1:-check}" = train ]; then
    run_one() {
        "$py" -m bench.correction_delete --trained results/correction/fits/continuous "$@"
    }
    run_one --section --out "$out/section.json" --timing "$out/section-time.json"
    run_one --out "$out/records" --timing "$out/clocks"
    run_one --out "$out/omitted-cold" --timing "$out/omitted-time" --cold --indices 0 189 249 459 549
    "$py" -m bench.collect_omissions --data "$out" --cold "$out" --out "$out/study"
    cmp results/omissions/section.json "$out/study/section.json"
    cmp results/omissions/all.json "$out/study/all.json"
fi
"$py" -I verification/omissions.py --out "$out/replay.json"
cmp results/omissions/replay.json "$out/replay.json"
