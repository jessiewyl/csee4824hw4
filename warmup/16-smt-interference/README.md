# Warmup 16: SMT interference

Keep the target fixed and place the same competing workload first on its SMT sibling and then on a different physical core. Also measure the target alone. Verify topology rather than assuming adjacent CPU numbers are siblings. The supplied runner keeps a competitor active throughout the target; shared last-level cache and memory bandwidth can still cause interference across cores.

Run from this directory:

```sh
make
# Set TARGET, SIBLING, and OTHER from verified topology.
taskset -c "$TARGET" ./benchmark --n 1048576
./run.sh "$TARGET" "$SIBLING"
./run.sh "$TARGET" "$OTHER"
```

Read [the shared procedure](../README.md), then fill in [OBSERVATIONS.md](OBSERVATIONS.md). Each warmup is worth 3 points. `include/experiment.hpp` contains local declarations and includes the shared runner.

## Performance counters

Use `../topology_helper.sh` to set TARGET, SIBLING, and OTHER from the allowed
CPU topology. OTHER must be on a different physical core. The same runner works
with or without counters. With `MEASURE=1`, it measures only the target process,
not the competitor, and records full-process counters (including target setup).

```sh
make CXX=g++
# Target alone, then identical target with each competitor placement.
taskset -c "$TARGET" sudo perf stat -r 5 -e '{cycles:u,instructions:u}' \
  -e context-switches,cpu-migrations -- ./benchmark --n 1048576 --repeats 20
MEASURE=1 PERF_OUTPUT=sibling.csv ./run.sh "$TARGET" "$SIBLING"
MEASURE=1 PERF_OUTPUT=other-core.csv ./run.sh "$TARGET" "$OTHER"
# Repeat with memory events, if these aliases are supported on this CPU.
MEASURE=1 PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT=sibling-cache.csv \
  ./run.sh "$TARGET" "$SIBLING"
MEASURE=1 PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT=other-cache.csv \
  ./run.sh "$TARGET" "$OTHER"
```

Repeat each placement in alternating order across independent trials, using unique
output names. Compare target cycles per element, IPC, context switches, and cache
activity. Sibling placement can reduce IPC without increasing cache misses.
Verify the competitor remains alive; the runner rejects trials where it exits.
For scoped target counters set `MEASURE=region` instead of `MEASURE=1`; this uses
`perf-region.sh` around target traversals and excludes target setup and output.
