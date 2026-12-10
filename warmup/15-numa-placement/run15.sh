#!/bin/bash
set -e
CPU=${CPU:-2}; LOCAL=${LOCAL_NODE:-0}; REMOTE=${REMOTE_NODE:-1}
N=8388608; R=20
NUMA_EV=${NUMA_EV:-mem_load_l3_miss_retired.local_dram:u,mem_load_l3_miss_retired.remote_dram:u}
for t in 1 2 3 4; do
  if (( t % 2 )); then order="$LOCAL $REMOTE"; else order="$REMOTE $LOCAL"; fi
  for node in $order; do
    B="numactl --physcpubind=$CPU --membind=$node"
    $B sudo perf stat -r 5 -e '{cycles:u,instructions:u}' -e page-faults \
      -o node-$node-proc-t$t.txt -- ./benchmark --n $N --repeats $R > /dev/null
    PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT=node-$node-region-t$t.csv \
      $B ../perf-region.sh ./benchmark --n $N --repeats $R > /dev/null
    PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT=node-$node-cache-t$t.csv \
      $B ../perf-region.sh ./benchmark --n $N --repeats $R > /dev/null
    PERF_EVENTS=$NUMA_EV PERF_OUTPUT=node-$node-numa-t$t.csv \
      $B ../perf-region.sh ./benchmark --n $N --repeats $R > /dev/null
  done
done
echo done