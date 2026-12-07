# Warmup 17: False sharing

Each worker increments its own relaxed atomic counter. The baseline places counters adjacently; the alternative gives each counter 64-byte alignment. Verify that this separates coherence lines on the actual machine. Compare one and two workers, with two distinct physical cores available for the latter. Set `LAB_WORKER_CPUS` to pin each worker explicitly as shown below. The expected total is n times the number of workers.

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
# Choose CORE_A and CORE_B on distinct physical cores using topology_helper.sh.
export LAB_WORKER_CPUS="$CORE_A,$CORE_B"
# Override the single-CPU default for this threaded example.
CPU="$CORE_A,$CORE_B"
for variant in before after; do
  # Whole-process counters: includes initialization, cleanup, and output.
  taskset -c "$CPU" sudo --preserve-env=LAB_WORKER_CPUS perf stat -r 5 -e '{cycles:u,instructions:u}' \
    -- ./"$variant" --n 1048576 --repeats 20
  taskset -c "$CPU" sudo --preserve-env=LAB_WORKER_CPUS perf stat -r 5 -e 'cache-references:u,cache-misses:u' \
    -- ./"$variant" --n 1048576 --repeats 20
  # Counter collection limited to the region named by the program's scope field.
  PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT="$variant-region.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
  PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT="$variant-effect.csv" \
    taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20
done
```

Compare one and two workers. Use explicit per-worker affinity to two different physical cores so migration does not confuse coherence effects. Normalize counts by n times threads times repeats. Generic cache misses are not a false-sharing counter; use cache-to-cache sampling where the CPU supports it to identify contended lines.

Repeat the scoped passes in alternating before/after order and give every trial a
unique output filename. The example uses n=1048576 and repeats=20; change these
together in both versions. Inspect the generated loop, not just the source:

```sh
objdump -drwC -Mintel ./before > before-assembly.txt
objdump -drwC -Mintel ./after > after-assembly.txt
size before after
```

For a single-worker reference, set `LAB_WORKER_CPUS="$CORE_A"` and use `--threads 1`
in both versions. The default above is two workers. When supported, investigate
contended cache lines in a separate sampling run:

```sh
# Check support first; this facility is not uniform across Intel and AMD CPUs.
sudo perf c2c record -e list
LAB_WORKER_CPUS="$CORE_A,$CORE_B" taskset -c "$CORE_A,$CORE_B" \
  sudo --preserve-env=LAB_WORKER_CPUS perf c2c record -o before-c2c.data -- ./before --threads 2 --n 10000000 --repeats 5
sudo perf c2c report -i before-c2c.data --stdio > before-c2c.txt
# Repeat for after and compare the lines containing the counters.
```

If cache-to-cache sampling is unavailable, use explicit placement, the one-worker
control, struct sizes/addresses, and the padded comparison; do not describe generic
cache misses as measured coherence transfers.
