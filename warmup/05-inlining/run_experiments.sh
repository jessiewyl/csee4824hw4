#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export LC_ALL=C

CPU=0
N=1048576
REPEATS=20
TRIALS=10

OUT="results/formal-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"/{build,correctness,assembly,process,paired}

sudo -v

# ==========================================
# 1. Build
# ==========================================

make -B CXX=g++ 2>&1 | tee "$OUT/build/build.txt"

diff -u before.cpp after.cpp \
    > "$OUT/build/source-diff.txt" || true

# ==========================================
# 2. Assembly and code size
# ==========================================

for variant in before after; do

    objdump -drwC -Mintel "./$variant" \
        > "$OUT/assembly/$variant.txt"

    objdump -drwC -Mintel --disassemble=main "./$variant" \
        > "$OUT/assembly/$variant-main.txt"

    nm -C "./$variant" \
        > "$OUT/assembly/$variant-symbols.txt"

done

size before after | tee "$OUT/assembly/code-size.txt"

diff -u "$OUT/assembly/before-main.txt" \
    "$OUT/assembly/after-main.txt" \
    > "$OUT/assembly/main-diff.txt" || true

# ==========================================
# 3. Independent Python reference
# ==========================================

EXPECTED=$(python3 - "$N" <<'PY'
import sys

n = int(sys.argv[1])
mask = (1 << 64) - 1
x = 9

for _ in range(n):
    x = ((x * 33) ^ (x >> 7)) & mask

print(x)
PY
)

echo "Expected checksum: $EXPECTED" \
    | tee "$OUT/correctness/reference.txt"

# ==========================================
# 4. Correctness validation
# ==========================================

for variant in before after; do

    FILE="$OUT/correctness/$variant.txt"

    taskset -c "$CPU" "./$variant" \
        --n "$N" --repeats 5 \
        > "$FILE"

    awk -v expected="checksum=$EXPECTED" '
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

    echo "Correctness PASS: $variant"

done

# ==========================================
# 5. Formal paired measurements
# ==========================================

for trial in $(seq 1 "$TRIALS"); do

    order="before after"

    if [ $((trial % 2)) -eq 0 ]; then
        order="after before"
    fi

    for variant in $order; do

        echo "Trial $trial/$TRIALS: $variant"

        PREFIX="$OUT/paired/$variant-$trial"

        ARGS=(--n "$N" --repeats "$REPEATS")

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

# ==========================================
# 6. Supplementary whole-process counters
# ==========================================

for variant in before after; do

    echo "Whole process: $variant"

    PREFIX="$OUT/process/$variant"

    ARGS=(--n "$N" --repeats "$REPEATS")

    taskset -c "$CPU" sudo perf stat -r 5 \
        -e '{cycles:u,instructions:u}' \
        -- "./$variant" "${ARGS[@]}" \
        > "$PREFIX-cycles.txt" 2>&1

    taskset -c "$CPU" sudo perf stat -r 5 \
        -e 'branches:u,branch-misses:u' \
        -- "./$variant" "${ARGS[@]}" \
        > "$PREFIX-branches.txt" 2>&1

done

echo "All experiments completed."
echo "Results saved in $OUT"
