#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export LC_ALL=C

CPU=0
N=1048576
REPEATS=20
TRIALS=10

OUT="results/formal-$(date +%Y%m%d-%H%M%S)"

mkdir -p "$OUT"/{build,correctness,assembly,diagnostics,process,paired}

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

    objdump -drwC -Mintel \
        --disassemble='kernel(float*, float const*, float const*, unsigned long)' \
        "./$variant" \
        > "$OUT/assembly/$variant-kernel.txt"

done

size before after | tee "$OUT/assembly/code-size.txt"

diff -u "$OUT/assembly/before-kernel.txt" \
    "$OUT/assembly/after-kernel.txt" \
    > "$OUT/assembly/kernel-diff.txt" || true

# ==========================================
# 3. GCC vectorization diagnostics
# ==========================================

for variant in before after; do

    g++ -O3 -std=c++20 -Wall -Wextra -g -pthread \
        -fopt-info-vec-all="$OUT/diagnostics/$variant-vectorization.txt" \
        "$variant.cpp" \
        -o "$OUT/diagnostics/$variant-diagnostic"

done

# ==========================================
# 4. Independent checksum reference
# ==========================================

EXPECTED=$(python3 - "$N" <<'PY'
import sys

n = int(sys.argv[1])

print(sum(
    i % 121 + 3 * (i % 97)
    for i in range(n)
))
PY
)

echo "Expected checksum: $EXPECTED" \
    | tee "$OUT/correctness/reference.txt"

# ==========================================
# 5. Element-by-element validation
# ==========================================

cat > "$OUT/correctness/validate.cpp" <<'CPP'
#include <vector>
#include <cstddef>
#include <iostream>

void kernel_before(float*, const float*, const float*, std::size_t);
void kernel_after(float*, const float*, const float*, std::size_t);

int main() {
    for (std::size_t n : {1, 2, 3, 4, 5, 17, 1048576}) {
        std::vector<float> a(n), b(n);
        std::vector<float> c_before(n), c_after(n);

        for (std::size_t i = 0; i < n; ++i) {
            a[i] = float(i % 121);
            b[i] = float(i % 97);
        }

        kernel_before(
            c_before.data(), a.data(), b.data(), n
        );

        kernel_after(
            c_after.data(), a.data(), b.data(), n
        );

        for (std::size_t i = 0; i < n; ++i) {
            float expected = float(i % 121 + 3 * (i % 97));

            if (c_before[i] != expected ||
                c_after[i] != expected) {
                std::cerr << "Mismatch: n=" << n
                          << ", i=" << i << '\n';
                return 1;
            }
        }

        std::cout << "Element-wise PASS: n=" << n << '\n';
    }

    return 0;
}
CPP

g++ -O3 -std=c++20 -Wall -Wextra -g -pthread \
    -Dmain=before_main -Dkernel=kernel_before \
    -c before.cpp -o "$OUT/correctness/before.o"

g++ -O3 -std=c++20 -Wall -Wextra -g -pthread \
    -Dmain=after_main -Dkernel=kernel_after \
    -c after.cpp -o "$OUT/correctness/after.o"

g++ -O3 -std=c++20 -Wall -Wextra -g -pthread \
    "$OUT/correctness/validate.cpp" \
    "$OUT/correctness/before.o" \
    "$OUT/correctness/after.o" \
    -o "$OUT/correctness/validate"

taskset -c "$CPU" "$OUT/correctness/validate" \
    | tee "$OUT/correctness/elementwise.txt"

# ==========================================
# 6. Benchmark correctness checks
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
# 7. Check cache counter availability
# ==========================================

taskset -c "$CPU" sudo perf stat \
    -x ';' \
    -e 'cache-references:u,cache-misses:u' \
    -- ./before --n "$N" --repeats 1 \
    > "$OUT/diagnostics/cache-probe-program.txt" \
    2> "$OUT/diagnostics/cache-probe.txt"

cat "$OUT/diagnostics/cache-probe.txt"

if grep -Eq '<not supported>|<not counted>' \
    "$OUT/diagnostics/cache-probe.txt"; then
    echo "Required cache events are unavailable."
    exit 1
fi

# ==========================================
# 8. Formal paired measurements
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

        # Scoped cache counters
        PERF_EVENTS='cache-references:u,cache-misses:u' \
        PERF_OUTPUT="$PREFIX-cache.csv" \
        taskset -c "$CPU" ../perf-region.sh \
            "./$variant" "${ARGS[@]}" \
            > "$PREFIX-cache.txt" \
            2> "$PREFIX-cache.log"

    done
done

# ==========================================
# 9. Supplementary whole-process counters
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
        -e 'cache-references:u,cache-misses:u' \
        -- "./$variant" "${ARGS[@]}" \
        > "$PREFIX-cache.txt" 2>&1

done

echo "All experiments completed."
echo "Results saved in $OUT"
