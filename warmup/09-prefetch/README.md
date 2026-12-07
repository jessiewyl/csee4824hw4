# Warmup 9: Software prefetch

The supplied chain visits consecutive indices, so hardware prefetch may already work well. The software hint fetches a successor only after an address dependency is resolved. Explain the available lead time. For an extension, construct the same deterministic shuffled cycle in both files and compare it with the sequential cycle.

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
  taskset -c "$CPU" sudo perf stat -r 5 -e 'cache-references:u,cache-misses:u' \
    -- ./"$variant" --n 1048576 --repeats 20
  # Counter collection limited to the region named by the program's scope field.
  PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="$variant-region.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
  PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT="$variant-effect.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
done
```

Compare cache-miss counts and cycles per traversed link. A prefetch may reduce demand stalls without reducing all misses. Select a supported load-stall event from `perf list` for additional evidence; there is no universal Intel/AMD event for prefetch usefulness. Account for hardware prefetch on the supplied sequential chain.

Repeat the scoped passes in alternating before/after order and give every trial a
unique output filename. The example uses n=1048576 and repeats=20; change these
together in both versions. Inspect the generated loop, not just the source:

```sh
objdump -drwC -Mintel ./before > before-assembly.txt
objdump -drwC -Mintel ./after > after-assembly.txt
size before after
```
