#!/usr/bin/env bash
set -u
export AFL_PATH=/root/afl-build/AFLplusplus-5.03c
export AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES=1
export AFL_SKIP_CPUFREQ=1
export AFL_NO_AFFINITY=1
export ASAN_OPTIONS=abort_on_error=1:symbolize=0:detect_leaks=0
AFL="$AFL_PATH/afl-fuzz"
TARGET=/mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse
IN=/mnt/d/NJU/softengineering/exp4/test/fuzz/seeds
OUT=/root/afl-out-s8-run2
rm -rf "$OUT"
mkdir -p "$OUT"

echo "=== fuzz start (run2) ==="
"$AFL" -i "$IN" -o "$OUT" -V 30 -z -m none -t 5000 -- "$TARGET"
rc=$?
echo "afl_exit_code=$rc"
echo "=== fuzzer_stats ==="
if [ -f "$OUT/default/fuzzer_stats" ]; then
  cat "$OUT/default/fuzzer_stats"
else
  echo "fuzzer_stats not found"
fi
echo "=== crash files ==="
find "$OUT/default/crashes" -maxdepth 1 -type f -printf '%f %s bytes\n' 2>/dev/null | sort
echo "=== hang files ==="
find "$OUT/default/hangs" -maxdepth 1 -type f -printf '%f %s bytes\n' 2>/dev/null | sort
echo "=== queue count ==="
find "$OUT/default/queue" -maxdepth 1 -type f 2>/dev/null | wc -l
exit 0
