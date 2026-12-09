#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export LC_ALL=C

CPU=0
N=1048576
REPEATS=20
TRIALS=10

OUT="results/formal-$(date +%Y%m%d-%H%M%S)"

mkdir -p "$OUT"/{build,correctness,assembly,process}

sudo -v

# ==========================================
# 1. Build original binaries
# ==========================================

make -B CXX=g++ 2>&1 | tee "$OUT/build/original.txt"

# ==========================================
# 2. Generate inaccurate-hint versions
# ==========================================

for variant in before after; do
    sed 's/o.random ? lab::random() % 100 : i % 100/(o.random ? lab::random() % 100 : i % 100) + 90/' \
        "$variant.cpp" > "${variant}_wrong.cpp"

    grep -Fq '+ 90;' "${variant}_wrong.cpp"

    g++ -O3 -std=c++20 -Wall -Wextra -g -pthread \
        "${variant}_wrong.cpp" \
        -o "${variant}_wrong" \
        2>&1 | tee "$OUT/build/${variant}_wrong.txt"

    cp "${variant}_wrong.cpp" "$OUT/build/"
done

# ==========================================
# 3. Save assembly and code sizes
# ==========================================

for variant in before after before_wrong after_wrong; do
    objdump -drwC -Mintel "./$variant" \
        > "$OUT/assembly/$variant.txt"
done

size before after before_wrong after_wrong \
    | tee "$OUT/assembly/code-size.txt"

# ==========================================
# 4. Correctness validation
# ==========================================

for hint in accurate inaccurate; do
    for distribution in random regular; do

        if [[ "$hint" == accurate ]]; then
            variants="before after"

            if [[ "$distribution" == random ]]; then
                expected=112729629
            else
                expected=112926300
            fi
        else
            variants="before_wrong after_wrong"

            if [[ "$distribution" == random ]]; then
                expected=1843340241
            else
                expected=1843698000
            fi
        fi

        for variant in $variants; do
            FILE="$OUT/correctness/$variant-$distribution.txt"

            taskset -c "$CPU" "./$variant" \
                --n "$N" --repeats 5 \
                --distribution "$distribution" \
                > "$FILE"

            awk -v expected="$expected" '
                /checksum=/ {
                    count++
                    if ($NF != "checksum=" expected)
                        bad++
                }
                END {
                    if (count != 5 || bad)
                        exit 1
                }
            ' "$FILE"

            echo "Correctness PASS: $variant | $distribution"
        done
    done
done

# ==========================================
# 5. Formal paired experiments
# ==========================================

for hint in accurate inaccurate; do
    for distribution in random regular; do

        PAIR="$OUT/$hint-$distribution"
        mkdir -p "$PAIR"

        if [[ "$hint" == accurate ]]; then
            BASE=before
            OPT=after
        else
            BASE=before_wrong
            OPT=after_wrong
        fi

        echo "Hint: $hint | Distribution: $distribution"

        for trial in $(seq 1 "$TRIALS"); do

            order="$BASE $OPT"

            if [ $((trial % 2)) -eq 0 ]; then
                order="$OPT $BASE"
            fi

            for variant in $order; do

                echo "  Trial $trial/$TRIALS: $variant"

                PREFIX="$PAIR/$variant-$trial"

                ARGS=(--n "$N"
                      --repeats "$REPEATS"
                      --distribution "$distribution")

                # Independent timing
                taskset -c "$CPU" "./$variant" "${ARGS[@]}" \
                    > "$PREFIX-timing.txt"

                # Scoped cycles and instructions
                PERF_EVENTS='{cycles:u,instructions:u}' \
                PERF_OUTPUT="$PREFIX-cycles.csv" \
                taskset -c "$CPU" ../perf-region.sh \
                    "./$variant" "${ARGS[@]}" \
                    > "$PREFIX-cycles.txt" \
                    2> "$PREFIX-cycles.log"

                # Scoped branch counters
                PERF_EVENTS='branches:u,branch-misses:u' \
                PERF_OUTPUT="$PREFIX-branches.csv" \
                taskset -c "$CPU" ../perf-region.sh \
                    "./$variant" "${ARGS[@]}" \
                    > "$PREFIX-branches.txt" \
                    2> "$PREFIX-branches.log"

            done
        done
    done
done

# ==========================================
# 6. Supplementary whole-process counters
# ==========================================

for distribution in random regular; do
    for variant in before after before_wrong after_wrong; do

        echo "Whole process: $variant | $distribution"

        PREFIX="$OUT/process/$variant-$distribution"

        ARGS=(--n "$N"
              --repeats "$REPEATS"
              --distribution "$distribution")

        taskset -c "$CPU" sudo perf stat -r 5 \
            -e '{cycles:u,instructions:u}' \
            -- "./$variant" "${ARGS[@]}" \
            > "$PREFIX-cycles.txt" 2>&1

        taskset -c "$CPU" sudo perf stat -r 5 \
            -e 'branches:u,branch-misses:u' \
            -- "./$variant" "${ARGS[@]}" \
            > "$PREFIX-branches.txt" 2>&1
    done
done

echo "All experiments completed."
echo "Results saved in $OUT"
