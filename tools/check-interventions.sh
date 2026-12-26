#!/bin/sh
# Verify the retrospective and prospective interventions. The optional
# train mode repeats the generators and training in addition to the
# independent retraining. New execution times need not equal the originals.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mode="${1:-check}"
case "$mode" in check|train|historical|cohorts) ;; *) echo "Expected check, train, historical or cohorts" >&2; exit 2 ;; esac
mkdir -p build
out=$(mktemp -d build/interventions.XXXXXX)
echo "Writing to $out"
if [ "$mode" = train ]; then
    "$py" -u -m bench.intervention --all-cases --out "$out/original" --timing "$out/time.json"
    for item in comparisons contacts proposals summary weights; do
        cmp "results/intervention/$item.json" "$out/original/$item.json"
    done
    for phase in train test; do
        "$py" -u -m bench.contact_trial "$phase" --seed d5eade77ea7d7ba7cb0fe9bfe881b99a8a0397e8 \
            --out "$out/cohorts" --timing "$out/timing"
    done
    diff -qr results/contacts "$out/cohorts"
fi
if [ "$mode" != cohorts ]; then
    "$py" -I -u verification/intervention.py --out "$out/intervention.json"
    cmp results/intervention-check.json "$out/intervention.json"
    cmp model/intervention.json results/intervention/weights.json
fi
if [ "$mode" != historical ]; then
    "$py" -I -u verification/contacts.py --out "$out/contacts.json"
    cmp results/contacts-check.json "$out/contacts.json"
fi
