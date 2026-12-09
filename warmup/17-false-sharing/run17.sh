#!/bin/bash
set -e
A=2; B=3; N=1048576; R=20
for threads in 1 2; do
  if [ $threads = 1 ]; then CPUS=$A; else CPUS=$A,$B; fi
  export LAB_WORKER_CPUS=$CPUS
  for t in 1 2 3 4; do
    if (( t % 2 )); then order="before after"; else order="after before"; fi
    for v in $order; do
      PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT=$v-th$threads-t$t-region.csv \
        taskset -c $CPUS ../perf-region.sh ./$v --threads $threads --n $N --repeats $R > /dev/null
      PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT=$v-th$threads-t$t-effect.csv \
        taskset -c $CPUS ../perf-region.sh ./$v --threads $threads --n $N --repeats $R > /dev/null
    done
  done
done
echo done