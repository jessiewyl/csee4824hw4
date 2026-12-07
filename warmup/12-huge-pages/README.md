# Warmup 12: Huge pages and translation

This warmup requires Linux. Both programs request anonymous memory and touch the same page-stride locations. They differ only in MADV_NOHUGEPAGE versus MADV_HUGEPAGE. The operating system may ignore or fail to satisfy the request. Record the printed AnonHugePages value and supported TLB/page-walk events. Zero confirmed backing means the intended page-size contrast was not established. Allocation and first touch are outside the reported traversal.

Run from this directory:

```sh
make
./before --n 1048576 --repeats 5
./after --n 1048576 --repeats 5
```

Read [the shared procedure](../README.md), then fill in [OBSERVATIONS.md](OBSERVATIONS.md). Each warmup is worth 3 points. `include/experiment.hpp` contains local declarations and includes the shared runner.

## Performance counters

Run on the CloudLab Linux x86_64 node. Read [the measurement procedure](../MEASUREMENT.md)
first. Choose CPU from the allowed topology, check event support with `perf list`,
and run each event set separately to avoid excessive counter multiplexing.

```sh
make CXX=g++
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
for variant in before after; do
  # Whole-process counters: includes initialization, cleanup, and output.
  taskset -c "$CPU" sudo perf stat -r 5 -e '{cycles:u,instructions:u}' \
    -- ./"$variant" --n 1048576 --repeats 20
  taskset -c "$CPU" sudo perf stat -r 5 -e 'dTLB-loads:u,dTLB-load-misses:u' \
    -- ./"$variant" --n 1048576 --repeats 20
  # Counter collection limited to the region named by the program's scope field.
  PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="$variant-region.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
  PERF_EVENTS=dTLB-loads:u,dTLB-load-misses:u PERF_OUTPUT="$variant-effect.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
done
sudo perf list | grep -Ei 'dtlb|tlb.*walk|page.walk'
getconf PAGESIZE
cat /sys/kernel/mm/transparent_hugepage/enabled
```

Use the scoped pass for page traversal: whole-process fault and TLB counts include allocation and first touch. Normalize traversal events by `ceil(n / (page_bytes/8))` times repeats, not by n. Generic dTLB aliases differ across PMUs; if unsupported, choose a documented page-walk or TLB event from the local list. Record `mapping_AnonHugePages_kB`; the hint alone does not establish backing.

Repeat the scoped passes in alternating before/after order and give every trial a
unique output filename. The example uses n=1048576 and repeats=20; change these
together in both versions. Inspect the generated loop, not just the source:

```sh
objdump -drwC -Mintel ./before > before-assembly.txt
objdump -drwC -Mintel ./after > after-assembly.txt
size before after
```
