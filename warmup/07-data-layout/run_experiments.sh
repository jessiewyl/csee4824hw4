#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export LC_ALL=C

CPU=0
SIZES=(4096 65536 1048576 4194304)
REPEATS=20
TRIALS=10

OUT="results/formal-$(date +%Y%m%d-%H%M%S)"

mkdir -p "$OUT"/{build,correctness,assembly,diagnostics,process,profiling}

sudo -v

# ==========================================
# 1. Build and record environment
# ==========================================

make -B CXX=g++ 2>&1 | tee "$OUT/build/build.txt"

diff -u before.cpp after.cpp \
    > "$OUT/build/source-diff.txt" || true

lscpu > "$OUT/diagnostics/lscpu.txt"
lscpu -C > "$OUT/diagnostics/cache-topology.txt"

# ==========================================
# 2. Assembly and code size
# ==========================================

for variant in before after; do

    objdump -drwC -Mintel "./$variant" \
        > "$OUT/assembly/$variant.txt"

    objdump -drwC -Mintel --disassemble=main "./$variant" \
        > "$OUT/assembly/$variant-main.txt"

    g++ -O3 -std=c++20 -Wall -Wextra -g -pthread \
        -fopt-info-vec-all="$OUT/diagnostics/$variant-vectorization.txt" \
        "$variant.cpp" \
        -o "$OUT/diagnostics/$variant-diagnostic"

done

size before after | tee "$OUT/assembly/code-size.txt"

diff -u "$OUT/assembly/before-main.txt" \
    "$OUT/assembly/after-main.txt" \
    > "$OUT/assembly/main-diff.txt" || true

# ==========================================
# 3. Independent checksum references
# ==========================================

python3 - "${SIZES[@]}" <<'PY' | tee "$OUT/correctness/reference.txt"
import sys

sizes = set(map(int, sys.argv[1:]))

mask64 = (1 << 64) - 1
mask32 = (1 << 32) - 1

state = 314159
total = 0

for i in range(1, max(sizes) + 1):

    state = (state + 0x9e3779b97f4a7c15) & mask64

    x = state
    x = ((x ^ (x >> 30)) * 0xbf58476d1ce4e5b9) & mask64
    x = ((x ^ (x >> 27)) * 0x94d049bb133111eb) & mask64
    x = x ^ (x >> 31)

    total = (total + (x & mask32)) & mask64

    if i in sizes:
        print(i, total)
PY

declare -A EXPECTED

while read -r n checksum; do
    EXPECTED["$n"]="$checksum"
done < "$OUT/correctness/reference.txt"

# ==========================================
# 4. Correctness validation
# ==========================================

for n in "${SIZES[@]}"; do
    for variant in before after; do

        FILE="$OUT/correctness/$variant-$n.txt"

        taskset -c "$CPU" "./$variant" \
            --n "$n" --repeats 5 \
            > "$FILE"

        awk -v expected="checksum=${EXPECTED[$n]}" '
            /checksum=/ {
                count++
                if ($NF != expected)
                    bad++
            }
            END {
                if (count != 5 || bad)
                    exit 1
            }
        ' "$FILE"

        echo "Correctness PASS: $variant | n=$n"

    done
done

# ==========================================
# 5. Record memory footprints
# ==========================================

{
    echo "n,before_bytes,after_bytes"

    for n in "${SIZES[@]}"; do
        echo "$n,$((n * 128)),$((n * 4))"
    done

} > "$OUT/diagnostics/footprints.csv"

# ==========================================
# 6. Cache event capability check
# ==========================================

taskset -c "$CPU" sudo perf stat \
    -x ';' \
    -e 'cache-references:u,cache-misses:u' \
    -- ./before --n 1048576 --repeats 1 \
    > "$OUT/diagnostics/cache-probe-program.txt" \
    2> "$OUT/diagnostics/cache-probe.txt"

cat "$OUT/diagnostics/cache-probe.txt"

if grep -Eq '<not supported>|<not counted>' \
    "$OUT/diagnostics/cache-probe.txt"; then

    echo "Required cache events are unavailable."
    exit 1
fi

# ==========================================
# 7. Formal paired size-sweep measurements
# ==========================================

for n in "${SIZES[@]}"; do

    PAIR="$OUT/n-$n"
    mkdir -p "$PAIR"

    echo "========================================"
    echo "Input size: $n"
    echo "========================================"

    for trial in $(seq 1 "$TRIALS"); do

        order="before after"

        if [ $((trial % 2)) -eq 0 ]; then
            order="after before"
        fi

        for variant in $order; do

            echo "  Trial $trial/$TRIALS: $variant"

            PREFIX="$PAIR/$variant-$trial"

            ARGS=(--n "$n" --repeats "$REPEATS")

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

            # Scoped cache counters

            PERF_EVENTS='cache-references:u,cache-misses:u' \
            PERF_OUTPUT="$PREFIX-cache.csv" \
            taskset -c "$CPU" ../perf-region.sh \
                "./$variant" "${ARGS[@]}" \
                > "$PREFIX-cache.txt" \
                2> "$PREFIX-cache.log"

        done
    done
done

# ==========================================
# 8. Supplementary whole-process counters
# ==========================================

for n in "${SIZES[@]}"; do
    for variant in before after; do

        echo "Whole process: $variant | n=$n"

        PREFIX="$OUT/process/$variant-$n"

        ARGS=(--n "$n" --repeats "$REPEATS")

        taskset -c "$CPU" sudo perf stat -r 5 \
            -e '{cycles:u,instructions:u}' \
            -- "./$variant" "${ARGS[@]}" \
            > "$PREFIX-cycles.txt" 2>&1

        taskset -c "$CPU" sudo perf stat -r 5 \
            -e 'cache-references:u,cache-misses:u' \
            -- "./$variant" "${ARGS[@]}" \
            > "$PREFIX-cache.txt" 2>&1

    done
done

# ==========================================
# 9. Sampling-based profiling
# ==========================================

PROFILE_N=1048576
PROFILE_REPEATS=100

for variant in before after; do

    echo "Profiling: $variant | n=$PROFILE_N"

    PREFIX="$OUT/profiling/$variant"

    if taskset -c "$CPU" sudo perf record \
        -e cycles:u \
        -F 499 \
        --call-graph dwarf \
        -o "$PREFIX.data" \
        -- "./$variant" \
        --n "$PROFILE_N" \
        --repeats "$PROFILE_REPEATS" \
        > "$PREFIX-record.txt" 2>&1; then

        sudo perf report \
            -i "$PREFIX.data" \
            --stdio \
            > "$PREFIX-hotspots.txt" \
            2> "$PREFIX-report.log" \
            || echo "perf report failed for $variant"

        sudo perf annotate \
            -i "$PREFIX.data" \
            --stdio \
            > "$PREFIX-annotated.txt" \
            2> "$PREFIX-annotate.log" \
            || echo "perf annotate failed for $variant"

    else

        echo "Profiling failed for $variant; inspect the record log."

    fi
done

echo "Formal experiments completed."
echo "Results saved in $OUT"
