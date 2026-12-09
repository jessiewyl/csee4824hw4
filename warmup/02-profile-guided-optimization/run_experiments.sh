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

# Part 1: Independent timing and scoped counters
for train in random regular; do
    for test in random regular; do

        PAIR="$OUT/train-${train}_test-${test}"
        mkdir -p "$PAIR"

        echo "Training: $train | Evaluation: $test"

        for trial in $(seq 1 "$TRIALS"); do

            order="before after_$train"

            if [ $((trial % 2)) -eq 0 ]; then
                order="after_$train before"
            fi

            for variant in $order; do

                echo "  Trial $trial/$TRIALS: $variant"

                PREFIX="$PAIR/$variant-$trial"

                # Independent timing
                taskset -c "$CPU" ./"$variant" \
                    --n "$N" \
                    --repeats "$REPEATS" \
                    --distribution "$test" \
                    > "$PREFIX-timing.txt"

                # Scoped cycles and instructions
                PERF_EVENTS='{cycles:u,instructions:u}' \
                PERF_OUTPUT="$PREFIX-cycles.csv" \
                taskset -c "$CPU" ../perf-region.sh \
                    ./"$variant" \
                    --n "$N" \
                    --repeats "$REPEATS" \
                    --distribution "$test" \
                    > "$PREFIX-cycles.txt" \
                    2> "$PREFIX-cycles.log"

                # Scoped branch counters
                PERF_EVENTS='branches:u,branch-misses:u' \
                PERF_OUTPUT="$PREFIX-branches.csv" \
                taskset -c "$CPU" ../perf-region.sh \
                    ./"$variant" \
                    --n "$N" \
                    --repeats "$REPEATS" \
                    --distribution "$test" \
                    > "$PREFIX-branches.txt" \
                    2> "$PREFIX-branches.log"

            done
        done
    done
done

# Part 2: Supplementary whole-process counters
mkdir -p "$OUT/process"

for test in random regular; do
    for variant in before after_random after_regular; do

        echo "Whole process: $variant | $test"

        PREFIX="$OUT/process/$variant-$test"

        taskset -c "$CPU" sudo perf stat -r 5 \
            -e '{cycles:u,instructions:u}' \
            -- ./"$variant" \
            --n "$N" \
            --repeats "$REPEATS" \
            --distribution "$test" \
            > "$PREFIX-cycles.txt" 2>&1

        taskset -c "$CPU" sudo perf stat -r 5 \
            -e 'branches:u,branch-misses:u' \
            -- ./"$variant" \
            --n "$N" \
            --repeats "$REPEATS" \
            --distribution "$test" \
            > "$PREFIX-branches.txt" 2>&1

    done
done

echo "All experiments completed."
echo "Results saved in $OUT"
