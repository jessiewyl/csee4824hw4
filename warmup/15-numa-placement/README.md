# Warmup 15: NUMA placement

Keep the CPU fixed and change only memory placement between its local NUMA node and an accessible remote node. Use the same executable and input. Check allowed CPUs and memory nodes and retain allocation failures. Two NUMA nodes are required; two logical CPUs are not evidence of two memory nodes.

Run from this directory:

```sh
make
# Set CPU, LOCAL_NODE, and REMOTE_NODE from verified topology.
numactl --physcpubind="$CPU" --membind="$LOCAL_NODE" ./benchmark --n 8388608
numactl --physcpubind="$CPU" --membind="$REMOTE_NODE" ./benchmark --n 8388608
```

Read [the shared procedure](../README.md), then fill in [OBSERVATIONS.md](OBSERVATIONS.md). Each warmup is worth 3 points. `include/experiment.hpp` contains local declarations and includes the shared runner.

## Performance counters

Select an allowed CPU, its LOCAL_NODE, and an allowed REMOTE_NODE using
`../topology_helper.sh`. Keep CPU binding fixed. On a node with only one usable
memory node, select another CloudLab node for this experiment.

```sh
make CXX=g++
for node in "$LOCAL_NODE" "$REMOTE_NODE"; do
  numactl --physcpubind="$CPU" --membind="$node" \
    sudo perf stat -r 5 -e '{cycles:u,instructions:u}' -e page-faults \
    -- ./benchmark --n 8388608 --repeats 20
  PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="node-$node-region.csv" \
    numactl --physcpubind="$CPU" --membind="$node" \
    ../perf-region.sh ./benchmark --n 8388608 --repeats 20
  PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT="node-$node-cache.csv" \
    numactl --physcpubind="$CPU" --membind="$node" \
    ../perf-region.sh ./benchmark --n 8388608 --repeats 20
done
sudo perf list | grep -Ei 'remote|local.*dram|offcore|ibs|node-load|numa'
# Verify physical placement while a longer instance is alive.
numactl --physcpubind="$CPU" --membind="$REMOTE_NODE" \
  ./benchmark --n 8388608 --repeats 10000 > placement-output.txt &
job=$!
numastat -p "$job"
cat "/proc/$job/numa_maps" > numa-maps.txt
wait "$job"
```

Capture placement after the benchmark mapping has been touched; repeat the
snapshot if initialization is still in progress. Reject allocation/binding
failures. The scoped denominator is `ceil(n/8)` times repeats because this kernel
loads one 64-bit word per eight elements. Compare cycles per accessed line; local
and remote accesses can have similar cache-miss counts but different cost. No
portable event counts all remote DRAM accesses on both Intel and AMD: select an
appropriate documented event from the local list and run it in a separate pass.
