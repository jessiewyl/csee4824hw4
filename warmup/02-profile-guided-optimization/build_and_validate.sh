#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

CPU=0
N=1048576
REPEATS=5

mkdir -p results/build
mkdir -p results/correctness
mkdir -p results/assembly

# Verify identical source code
cmp before.cpp after.cpp
echo "Source comparison: PASS"

# Build baseline
make clean
make CXX=g++ 2>&1 | tee results/build/baseline.txt

# Train and build random-profile version
make pgo CXX=g++ TRAIN_DISTRIBUTION=random \
    2>&1 | tee results/build/pgo-random.txt

cp after after_random

# Train and build regular-profile version
make pgo CXX=g++ TRAIN_DISTRIBUTION=regular \
    2>&1 | tee results/build/pgo-regular.txt

cp after after_regular

# Inspect generated assembly
for variant in before after_random after_regular; do
    objdump -drwC -Mintel "./$variant" \
        > "results/assembly/$variant.txt"
done

size before after_random after_regular \
    | tee results/assembly/code-size.txt

# Correctness checks
for distribution in random regular; do
    for variant in before after_random after_regular; do

        echo "Checking $variant on $distribution"

        taskset -c "$CPU" "./$variant" \
            --n "$N" \
            --repeats "$REPEATS" \
            --distribution "$distribution" \
            | tee "results/correctness/$variant-$distribution.txt"
    done
done

echo "Build and correctness runs completed."
