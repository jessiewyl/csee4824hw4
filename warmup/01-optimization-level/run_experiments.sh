#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

CPU=0
N=1048576
REPEATS=20
TRIALS=10

OUT="results/formal-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"

sudo -v

for trial in $(seq 1 "$TRIALS"); do
    order="before after"

    if [ $((trial % 2)) -eq 0 ]; then
        order="after before"
    fi

    for variant in $order; do
        echo "Trial $trial/$TRIALS: $variant"

        # 1. Independent timing
        taskset -c "$CPU" ./"$variant" \
            --n "$N" --repeats "$REPEATS" \
            > "$OUT/$variant-timing-$trial.txt"

        # 2. Scoped cycles and instructions
        PERF_EVENTS='{cycles:u,instructions:u}' \
        PERF_OUTPUT="$OUT/$variant-cycles-$trial.csv" \
        taskset -c "$CPU" ../perf-region.sh \
            ./"$variant" --n "$N" --repeats "$REPEATS" \
            > "$OUT/$variant-cycles-$trial.txt" \
            2> "$OUT/$variant-cycles-$trial.log"

        # 3. Scoped branch counters
        PERF_EVENTS='branches:u,branch-misses:u' \
        PERF_OUTPUT="$OUT/$variant-branches-$trial.csv" \
        taskset -c "$CPU" ../perf-region.sh \
            ./"$variant" --n "$N" --repeats "$REPEATS" \
            > "$OUT/$variant-branches-$trial.txt" \
            2> "$OUT/$variant-branches-$trial.log"
    done
done

echo "All experiments completed."
echo "Results saved in $OUT"
