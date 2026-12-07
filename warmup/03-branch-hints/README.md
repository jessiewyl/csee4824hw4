# Warmup 3: Branch probability hints

The only intended difference is a compiler probability hint. Both distributions produce approximately 95% true outcomes, although their ordering differs. Inspect whether a branch survives compilation and whether layout changes. As a follow-up, change the input generator identically in both files to make the hint inaccurate; report that change.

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
  taskset -c "$CPU" sudo perf stat -r 5 -e 'branches:u,branch-misses:u' \
    -- ./"$variant" --n 1048576 --repeats 20
  # Counter collection limited to the region named by the program's scope field.
  PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="$variant-region.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
  PERF_EVENTS=branches:u,branch-misses:u PERF_OUTPUT="$variant-effect.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
done
```

Use branch-misses/branches and cycles per element together with assembly. A compiler hint may change layout without changing miss rate, or may have no effect. Repeat on `--distribution regular`; retain both results. The supplied random and regular inputs have similar branch frequency.

Repeat the scoped passes in alternating before/after order and give every trial a
unique output filename. The example uses n=1048576 and repeats=20; change these
together in both versions. Inspect the generated loop, not just the source:

```sh
objdump -drwC -Mintel ./before > before-assembly.txt
objdump -drwC -Mintel ./after > after-assembly.txt
size before after
```
