#!/bin/sh
# Generate a new copy in an explicit study directory. Matching completed pairs
# are read back on resume. This command does not replace published records.
set -eu
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py="${PYTHON:-python3}"
cc="${CXX:-c++}"
mode="${1:-pilot}"
d="${2:?Specify a project-local run directory}"
case "$mode" in
    pilot) set -- ; seed=development-1417729 ;;
    study) set -- --study ; seed=$("$py" -IB tools/tile_lock.py check) ;;
    *) echo "Choose pilot or study" >&2; exit 2 ;;
esac
mkdir -p "$d"
b=$(mktemp "$d/run.XXXXXXXX")
echo "Checking $d with $b"
for f in bench/tile_actor verification/tile_counts verification/committee_replay; do
    "$cc" -std=c++17 -O3 -Wall -Wextra "$f.cpp" -o "$b.${f##*/}"
done
"$py" -Bu -m bench.tile_catalog --folder "$d/catalog" "$@"
"$py" -IBu verification/tile_catalog.py --folder "$d/catalog" --oracle "$b.tile_counts" \
    --seed "$seed" --out "$d/study-certificate.json"
"$py" -Bu -m bench.tile_panel --folder "$d/catalog" --out "$d/logs" --driver "$b.tile_actor" "$@"
"$py" -IBu verification/tile_panel.py --folder "$d/logs" --records-folder "$d/catalog" \
    --stamp "$d/study-certificate.json" --executable "$b.committee_replay" --out "$d/study-checked.json"
"$py" -Bu -m bench.tile_results --catalog "$d/study-certificate.json" --folder "$d/logs" \
    --checked "$d/study-checked.json" --out "$d/study-report.json"
"$py" -IBu verification/tile_identity.py --catalog "$d/study-certificate.json" --folder "$d/catalog" \
    --out "$d/study-overlap.json"
"$py" -IBu verification/tile_results.py --catalog "$d/study-certificate.json" --folder "$d/logs" \
    --checked "$d/study-checked.json" --report "$d/study-report.json" --identity "$d/study-overlap.json" --out "$d/study-verdict.json"
"$py" -IBu tools/tile_files.py pack --inputs "$d/catalog" --logs "$d/logs" --prefix "$d/study-" \
    --target "$d/$mode.zip" "$@"
for x in tile_actor tile_counts committee_replay; do unlink "$b.$x"; done
unlink "$b"
echo "Rebuilt $d/$mode.zip"
