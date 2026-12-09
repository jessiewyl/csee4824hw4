#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

CPU=0
N=1048576
REPEATS=20
OUT="results/formal-20261128-160315"

mkdir -p "$OUT"
sudo -v

for variant in before after; do
    echo "Measuring whole-process counters: $variant"

    taskset -c "$CPU" sudo perf stat -r 5 \
        -e '{cycles:u,instructions:u}' \
        -- ./"$variant" --n "$N" --repeats "$REPEATS" \
        2>&1 | tee "$OUT/$variant-process-cycles.txt"

    taskset -c "$CPU" sudo perf stat -r 5 \
        -e 'branches:u,branch-misses:u' \
        -- ./"$variant" --n "$N" --repeats "$REPEATS" \
        2>&1 | tee "$OUT/$variant-process-branches.txt"
done
