#!/usr/bin/env bash
set -u
export ASAN_OPTIONS=abort_on_error=1:symbolize=0:detect_leaks=0
TARGET=/mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse
OUT=/root/afl-out-s8/default
echo "=== crashes ==="
find "$OUT/crashes" -maxdepth 1 -type f -printf '%f %s\n' 2>/dev/null | sort
echo "=== hangs ==="
find "$OUT/hangs" -maxdepth 1 -type f -printf '%f %s\n' 2>/dev/null | sort
echo "=== hang contents and replay ==="
for f in "$OUT"/hangs/id:*; do
  [ -f "$f" ] || continue
  echo "--- $f ---"
  od -An -tx1 -c "$f"
  timeout 3 "$TARGET" < "$f" > /tmp/s8_hang_out.txt 2> /tmp/s8_hang_err.txt
  echo "replay_rc=$?"
  echo "stdout:"
  cat /tmp/s8_hang_out.txt
  echo "stderr first 12 lines:"
  head -n 12 /tmp/s8_hang_err.txt
done
