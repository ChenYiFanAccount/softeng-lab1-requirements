#!/usr/bin/env bash
set -u
export ASAN_OPTIONS=abort_on_error=1:symbolize=0:detect_leaks=0
target=/mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse
printf 'room=101&nights=2\n' | "$target"
echo "normal_rc=$?"
printf 'room=12345&nights=2\n' | "$target"
echo "overflow_rc=$?"
