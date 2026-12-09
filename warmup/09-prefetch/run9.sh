#!/bin/bash
set -e
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
STALL=${STALL:-cycle_activity.stalls_l2_miss:u,cycle_activity.stalls_l3_miss:u}
for n in 1048576 10000000; do for t in 1 2 3; do
  if (( t % 2 )); then order="before after"; else order="after before"; fi
  for v in $order; do
    PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="$v-n$n-t$t-region.csv" \
      taskset -c $CPU ../perf-region.sh ./$v --n $n --repeats 20 > /dev/null
    PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT="$v-n$n-t$t-effect.csv" \
      taskset -c $CPU ../perf-region.sh ./$v --n $n --repeats 20 > /dev/null
    PERF_EVENTS=$STALL PERF_OUTPUT="$v-n$n-t$t-stall.csv" \
      taskset -c $CPU ../perf-region.sh ./$v --n $n --repeats 20 > /dev/null
  done
done; done
echo done