#!/bin/sh
# Rebuild the raw trials, then verify each sufficient log in isolation.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/influence.XXXXXX)
echo "Writing to $out"
"$py" -m unittest discover -s tests -p test_ledger.py -v
"$py" -m unittest discover -s tests -p test_trace_fit.py -v
"$py" -m algofoundry.influence --fit results/correction/fits/continuous --out "$out/full" --cost "$out/time"
diff -qr results/influence/full "$out/full"
"$py" -m bench.capped_refits --source "$out/full" --out "$out/short" --timing "$out/short-time"
diff -qr results/influence/short "$out/short"
"$py" -m algofoundry.ledger --root "$out" --out "$out/ledger.json" --timing "$out/ledger-time.json"
cmp results/influence/ledger.json "$out/ledger.json"
"$py" -I verification/influence.py --root "$out/full" --short "$out/short" --out "$out/audit.json"
cmp results/influence/audit.json "$out/audit.json"
"$py" -I tools/prepare_five.py --out "$out/starting.json"
cmp results/influence/starting.json "$out/starting.json"
for name in five-lower five five-alternate five-review; do
    case "$name" in
        five-lower) set -- --lower-only ;;
        five) set -- ;;
        five-alternate) set -- --alternate ;;
        five-review) set -- --review ;;
    esac
    "$py" -I verification/five.py --data "$out/starting.json" "$@" --out "$out/$name.json"
    cmp "results/influence/$name.json" "$out/$name.json"
done
echo "Verified five directions, trial histories and three minimum extensions"
