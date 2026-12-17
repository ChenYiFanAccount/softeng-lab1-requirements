#!/usr/bin/env bash
set -u
export ASAN_OPTIONS=abort_on_error=1:symbolize=0:detect_leaks=0
TARGET=/mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse
CRASH_DIR=/mnt/d/NJU/softengineering/exp4/test/fuzz/crashes
for f in "$CRASH_DIR"/crash_*.bin; do
  [ -f "$f" ] || continue
  echo "================ $(basename "$f") ================"
  echo "--- input hex/ascii ---"
  od -An -tx1 -c "$f"
  timeout 5 "$TARGET" < "$f" > /tmp/s8_repro_stdout.txt 2> /tmp/s8_repro_stderr.txt
  rc=$?
  echo "reproduce_exit_code=$rc"
  echo "--- stdout ---"
  cat /tmp/s8_repro_stdout.txt
  echo "--- stderr (first 45 lines) ---"
  head -n 45 /tmp/s8_repro_stderr.txt
done
