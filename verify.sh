#!/bin/bash
# Compare the output files of the serial and the parallel version.
# Identical files print nothing from diff.
# Usage: ./verify.sh [out_serial] [out_parallel]
A=${1:-out_serial}
B=${2:-out_parallel}
ok=1
for f in gpa.csv ranks.csv distribution.csv; do
  if diff "$A/$f" "$B/$f"; then echo "$f : identical"; else echo "$f : DIFFERENT"; ok=0; fi
done
[ $ok -eq 1 ] && echo "ALL FILES IDENTICAL" || echo "MISMATCH FOUND"
