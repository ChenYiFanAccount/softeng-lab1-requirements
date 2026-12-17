#!/usr/bin/env bash
set -eu
D=/mnt/d/NJU/softengineering/exp4
mkdir -p "$D/test/fuzz/crashes" "$D/evidence/S8_fuzz/afl_run2/crashes"
cp /root/afl-out-s8-run2/default/fuzzer_stats "$D/evidence/S8_fuzz/afl_run2/fuzzer_stats.txt"
cp /root/afl-out-s8-run2/default/plot_data "$D/evidence/S8_fuzz/afl_run2/plot_data.txt"
cp /root/afl-out-s8-run2/default/crashes/README.txt "$D/evidence/S8_fuzz/afl_run2/crashes/README.txt"
i=1
for f in /root/afl-out-s8-run2/default/crashes/id:*; do
  [ -f "$f" ] || continue
  safe=$(printf 'crash_%03d.bin' "$i")
  cp "$f" "$D/evidence/S8_fuzz/afl_run2/crashes/$safe"
  cp "$f" "$D/test/fuzz/crashes/$safe"
  echo "$safe <= $(basename "$f")"
  i=$((i+1))
done
cd "$D/evidence/S8_fuzz/afl_run1/hangs"
i=1
for f in id:*; do
  [ -f "$f" ] || continue
  safe=$(printf 'hang_%03d.bin' "$i")
  echo "$safe <= $f"
  mv "$f" "$safe"
  i=$((i+1))
done
ls -l "$D/test/fuzz/crashes" "$D/evidence/S8_fuzz/afl_run2"
