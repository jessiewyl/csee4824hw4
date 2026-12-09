#!/bin/bash
set -e
CPU=${CPU:-2}
N=1048576; R=100
for t in 1 2 3 4; do
  if (( t % 2 )); then order="unrestricted pinned"; else order="pinned unrestricted"; fi
  for mode in $order; do
    if [ $mode = pinned ]; then PIN="taskset -c $CPU"; else PIN=""; fi
    $PIN sudo perf stat -r 5 -e task-clock,context-switches,cpu-migrations \
      -o $mode-sched-t$t.txt -- ./benchmark --n $N --repeats $R > /dev/null
    $PIN sudo perf stat -r 5 -e '{cycles:u,instructions:u}' \
      -o $mode-proc-t$t.txt -- ./benchmark --n $N --repeats $R > /dev/null
    PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT=$mode-region-t$t.csv \
      $PIN ../perf-region.sh ./benchmark --n $N --repeats $R > /dev/null
  done
done
echo done