#!/bin/bash
set -e
N=${N:-1048576}; REPS=${REPS:-20}; TRIALS=${TRIALS:-6}
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
OUT=results/$(hostname -s)/n$N; mkdir -p "$OUT"
for t in $(seq 1 $TRIALS); do
  if (( t % 2 )); then order="before after"; else order="after before"; fi
  for v in $order; do
    # Whole-process
    taskset -c "$CPU" sudo perf stat -r 5 -e '{cycles:u,instructions:u}' \
      -o "$OUT/$v-proc-cycles-t$t.txt" -- ./"$v" --n $N --repeats $REPS
    taskset -c "$CPU" sudo perf stat -r 5 -e 'cache-references:u,cache-misses:u' \
      -o "$OUT/$v-proc-cache-t$t.txt" -- ./"$v" --n $N --repeats $REPS
    # Region only
    PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="$OUT/$v-region-t$t.csv" \
      taskset -c "$CPU" ../perf-region.sh ./"$v" --n $N --repeats $REPS
    PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT="$OUT/$v-effect-t$t.csv" \
      taskset -c "$CPU" ../perf-region.sh ./"$v" --n $N --repeats $REPS
  done
done
echo "Done: $OUT"