#!/bin/bash
set -e
T=2; S=30; O=3; N=1048576; R=20
for t in 1 2 3 4; do
  case $((t % 3)) in
    1) order="alone sibling other";;
    2) order="sibling other alone";;
    0) order="other alone sibling";;
  esac
  for mode in $order; do
    case $mode in
      alone)
        PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT=alone-region-t$t.csv \
          taskset -c $T ../perf-region.sh ./benchmark --n $N --repeats $R > /dev/null
        PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT=alone-cache-t$t.csv \
          taskset -c $T ../perf-region.sh ./benchmark --n $N --repeats $R > /dev/null
        taskset -c $T sudo perf stat -e context-switches,cpu-migrations \
          -o alone-sched-t$t.txt -- ./benchmark --n $N --repeats $R > /dev/null ;;
      sibling|other)
        C=$S; [ $mode = other ] && C=$O
        MEASURE=region PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT=$mode-region-t$t.csv \
          ./run.sh $T $C > /dev/null
        MEASURE=region PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT=$mode-cache-t$t.csv \
          ./run.sh $T $C > /dev/null ;;
    esac
  done
done
echo done