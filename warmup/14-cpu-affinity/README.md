# Warmup 14: CPU affinity

Use the same executable with and without a single-CPU affinity mask. Run `../topology_helper.sh` to find an allowed CPU. Record migrations and context switches. An unrestricted process may never migrate; pinning also does not reserve the CPU exclusively.

Run from this directory:

```sh
make
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
./benchmark --n 1048576
taskset -c "$CPU" ./benchmark --n 1048576
```

The example CPU number is only a placeholder.

Read [the shared procedure](../README.md), then fill in [OBSERVATIONS.md](OBSERVATIONS.md). Each warmup is worth 3 points. `include/experiment.hpp` contains local declarations and includes the shared runner.

## Performance counters

Choose CPU from `../topology_helper.sh`. In the unrestricted run, preserve the
job’s initial allowed mask; do not launch that run from a shell already pinned
to one CPU.

```sh
make CXX=g++
sudo perf stat -r 5 -e task-clock,context-switches,cpu-migrations \
  -- ./benchmark --n 1048576 --repeats 100
taskset -c "$CPU" sudo perf stat -r 5 -e task-clock,context-switches,cpu-migrations \
  -- ./benchmark --n 1048576 --repeats 100
sudo perf stat -r 5 -e '{cycles:u,instructions:u}' \
  -- ./benchmark --n 1048576 --repeats 100
taskset -c "$CPU" sudo perf stat -r 5 -e '{cycles:u,instructions:u}' \
  -- ./benchmark --n 1048576 --repeats 100
PERF_OUTPUT=unrestricted-region.csv ../perf-region.sh ./benchmark --n 1048576 --repeats 100
PERF_OUTPUT=pinned-region.csv taskset -c "$CPU" \
  ../perf-region.sh ./benchmark --n 1048576 --repeats 100
```

Use whole-process software events to detect migrations and switches over the
invocation; use scoped cycles/instructions for the traversals. A run with zero
migrations cannot demonstrate a reduction in migration cost. Report variation
and cycles per accessed line (`ceil(n/8)` times repeats), not just a best run.
