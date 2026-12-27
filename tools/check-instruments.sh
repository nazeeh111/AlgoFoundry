#!/bin/sh
# check reads the locked logs. local also redoes calibration and every local search.
# all additionally needs a pinned GGUF file and optionally a disk cache.
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mode="${1:-check}"
base="${STUDY:-results/instruments}"
case "$mode" in check|local|all) ;; *) echo "Use check, local or all" >&2;exit 2;; esac
mkdir -p build
out=$(mktemp -d build/instruments.XXXXXX)
echo "Writing to $out"
seed=$(cat "$base/seed.txt")
"$py" -Bu -m unittest tests.test_instruments
"$py" -I tools/instrument_files.py unpack --base "$base" --work "$out/recorded"
if [ "$mode" != check ];then
  x=$out/new
  "$py" -Bu -m bench.instrument_panel reference --seed "$seed" --out "$x/source" --timing "$x/clock"
  diff -qr "$out/recorded/source" "$x/source"
  "$py" -Bu -m bench.instrument_panel local --inputs "$x/source/inputs.json" --seed "$seed" --out "$x/panel" --timing "$x/time"
  diff -qr "$out/recorded/panel" "$x/panel"
fi
d=$out/recorded
audit_panel() {
  title=$1
  shift
  "$py" -I -u verification/instrument_panel.py --seed "$seed" --reference "$d/source" --ref-time "$d/clock" --root "$d/panel" --timing "$d/time" --out "$out/${title}check.json" "$@"
  cmp "$out/${title}check.json" "$base/${title}check.json"
  "$py" -Bu -m bench.instrument_results --seed "$seed" --reference "$d/source" --ref-time "$d/clock" --root "$d/panel" --timing "$d/time" --audit "$out/${title}check.json" --out "$out/${title}scores.json" --clocks "$out/${title}costs.json" "$@"
  if [ -n "$title" ];then set -- --language "$d/language"; fi
  "$py" -I -u verification/instrument_results.py --root "$d/panel" --audit "$out/${title}check.json" --report "$out/${title}scores.json" --out "$out/${title}confirmed.json" "$@"
  for component in scores costs confirmed; do cmp "$out/$title$component.json" "$base/$title$component.json"; done
}
audit_panel ""
"$py" -Bu -m bench.physical_retry --seed "$seed" --reference "$d/source" --source "$d/source/inputs.json" --root "$d/panel" --audit "$out/check.json" --out "$out/retry.json" --timing "$out/time-retry.json"
cmp "$out/retry.json" "$base/retry.json"
"$py" -I -u verification/physical_retry.py --root "$d/panel" --audit "$out/check.json" --reference "$d/source" --retry "$out/retry.json" --timing "$base/retry-time.json" --out "$out/retry-check.json"
cmp "$base/retry-check.json" "$out/retry-check.json"
if [ -f "$base/language.zip" ]; then
  "$py" -I tools/instrument_files.py unpack --base "$base" --work "$d" --language
  if [ "$mode" = all ]; then
    model="${2:?Pass the pinned model file}"
    if [ -n "${3:-}" ]; then set -- --cache "$3"; else set --; fi
    "$py" -Bu -m bench.instrument_panel language --seed "$seed" --inputs "$d/source/inputs.json" --out "$out/query" --timing "$out/frozen-time" --weights "$model" "$@"
    diff -qr "$out/query/language" "$d/language/language"
  fi
  audit_panel frozen- --language "$d/language" --language-time "$d/language-time"
elif [ "$mode" = all ];then
  echo "No recorded language outputs in this panel." >&2
  exit 1
fi
