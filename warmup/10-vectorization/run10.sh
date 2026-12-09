#!/bin/bash
set -e
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
declare -A REPS=( [2048]=5000 [1048576]=20 [10000000]=5 )
for n in 2048 1048576 10000000; do
  r=${REPS[$n]}
  for t in 1 2 3; do
    if (( t % 2 )); then order="before after"; else order="after before"; fi
    for v in $order; do
      PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="$v-n$n-t$t-region.csv" \
        taskset -c $CPU ../perf-region.sh ./$v --n $n --repeats $r > /dev/null
      PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT="$v-n$n-t$t-effect.csv" \
        taskset -c $CPU ../perf-region.sh ./$v --n $n --repeats $r > /dev/null
    done
  done
done
echo done