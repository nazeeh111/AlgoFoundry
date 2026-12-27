#!/bin/sh
# All intermediate files are specific to this process. Keep a failed run
# for diagnosis. Successful runs leave the repository's evidence intact.
set -eu
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py="${PYTHON:-python3}"
cpp="${CXX:-c++}"
task="${1:-smoke}"
mode="${2:-growing}"
case "$task" in
  smoke|train|check) ;;
  *) echo 'Expected smoke, train or check' >&2; exit 2 ;;
esac
case "$mode" in
  growing|linear|support|static|fresh|reversed|permuted) ;;
  *) echo 'Unknown training mode' >&2; exit 2 ;;
esac
mkdir -p build
d=$(mktemp build/committee.XXXXXXXX)
echo "Checking in $d"
compile() {
    "$cpp" -O3 -std=c++17 -Wall -Wextra "$1" -o "$2"
}
compile verification/committee_replay.cpp "$d.replay"
if [ "$task" != check ]; then
    compile bench/committee_train.cpp "$d.train"
fi
if [ "$task" = smoke ]; then
    "$py" -Bu -m unittest tests.test_committee
    "$py" -Bu -m tests.committee_native --driver "$d.train" --replay "$d.replay"
else
    src=results/committee
    file="$src/$mode.json"
    if [ "$task" = train ]; then
        "$py" -Bu -m bench.committee_train --driver "$d.train" --folder build --prefix "${d##*/}." --mode "$mode"
        cmp "$d.$mode.json" "$file"
        "$py" -I verification/committee_inputs.py "$d.lessons.txt"
    fi
    "$py" -I -u verification/committee_training.py --file "$file" --executable "$d.replay" --out "$d.check.json"
    cmp "$d.check.json" "$src/$mode-check.json"
fi
for f in replay train lessons.txt "$mode.cost" "$mode.trace" "$mode.json" "$mode-clock.json" check.json; do
    if [ -f "$d.$f" ]; then unlink "$d.$f"; fi
done
unlink "$d"
echo 'Matched all requested checks.'
