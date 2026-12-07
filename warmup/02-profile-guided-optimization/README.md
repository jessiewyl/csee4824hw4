# Warmup 2: Profile-guided optimization

The two source files are identical. Build the ordinary binary with `make`; use `make pgo CXX=g++` with an actual GCC compiler to train and build `after`. Keep the build output and verify that profile data were consumed without missing-profile warnings. Repeat training with `make pgo TRAIN_DISTRIBUTION=regular`, then evaluate both input distributions with fresh runs. These distributions have the same approximate branch frequency but different ordering: explain why this may produce little difference. Training output is not optimized-binary performance.

Run from this directory:

```sh
make CXX=g++
make pgo CXX=g++
./before --n 1048576 --distribution random
./after --n 1048576 --distribution random
```

Read [the shared procedure](../README.md), then fill in [OBSERVATIONS.md](OBSERVATIONS.md). Each warmup is worth 3 points. `include/experiment.hpp` contains local declarations and includes the shared runner.

## Performance counters

Run on the CloudLab Linux x86_64 node. Read [the measurement procedure](../MEASUREMENT.md)
first. Choose CPU from the allowed topology, check event support with `perf list`,
and run each event set separately to avoid excessive counter multiplexing.

```sh
make CXX=g++
make pgo CXX=g++
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
for variant in before after; do
  # Whole-process counters: includes initialization, cleanup, and output.
  taskset -c "$CPU" sudo perf stat -r 5 -e '{cycles:u,instructions:u}' \
    -- ./"$variant" --n 1048576 --repeats 20
  taskset -c "$CPU" sudo perf stat -r 5 -e 'branches:u,branch-misses:u' \
    -- ./"$variant" --n 1048576 --repeats 20
  # Counter collection limited to the region named by the program's scope field.
  PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="$variant-region.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
  PERF_EVENTS=branches:u,branch-misses:u PERF_OUTPUT="$variant-effect.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
done
```

Measure only the ordinary and final profile-use binaries, never the instrumented training binary. Compare branch-miss rate (branch-misses/branches), instructions per element, and cycles per element for both input distributions. Confirm profile-use diagnostics and inspect layout. The supplied distributions have similar branch frequency, so differences may be small.

Repeat the scoped passes in alternating before/after order and give every trial a
unique output filename. The example uses n=1048576 and repeats=20; change these
together in both versions. Inspect the generated loop, not just the source:

```sh
objdump -drwC -Mintel ./before > before-assembly.txt
objdump -drwC -Mintel ./after > after-assembly.txt
size before after
```
