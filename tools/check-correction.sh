#!/bin/sh
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/correction.XXXXXX)
echo "Writing to $out"
"$py" -m unittest discover -s tests -p test_correction.py -v
"$py" -m algofoundry.train_correction --strip "$out/inputs.json"
cmp "$out/inputs.json" results/correction-inputs.json
"$py" -m algofoundry.correction_proofs --inputs "$out/inputs.json" --out "$out/proofs"
cmp "$out/proofs/references.json" results/correction/references.json
fit() {
    label=$1
    shift
    "$py" -m algofoundry.train_correction --inputs "$out/inputs.json" --out "$out/$label" "$@"
    diff -qr "$out/$label" "results/correction/fits/$label"
}
fit continuous
cmp model/correction.json "$out/continuous/checkpoint-5.json"
"$py" -I verification/correction.py --inputs "$out/inputs.json" --base "$out/continuous" \
    --reference "$out/proofs/references.json" --out "$out/audit.json"
cmp results/correction/audit.json "$out/audit.json"
if [ "${1:-main}" = all ]; then
    for name in binary blind fixed mixed reverse ; do fit "$name" --variant "$name"; done
    fit reversed-order --order 4 3 2 1 0
    fit derivatives --order 0
    fit cycles --order 3
    fit surfaces --order 4
    fit interleaved --order 3 0 4 1 2
fi
echo "Verified checkpoint, prices, direction fits, ties and minimum depths"
