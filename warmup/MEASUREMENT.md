# Measuring the warmups on CloudLab x86_64

## Prepare the node

All assignment measurements use CloudLab Linux x86_64 machines. Use a recent
Ubuntu image with GCC 12 or newer, GNU make, binutils, Python 3, numactl, and a
`perf` build compatible with the running kernel. On an Ubuntu reservation:

```sh
sudo apt-get update
sudo apt-get install build-essential binutils python3 numactl linux-tools-common linux-tools-generic
# Install matching tools when the image repository provides this kernel package.
sudo apt-get install "linux-tools-$(uname -r)"
uname -m                  # must report x86_64
g++ --version
sudo perf --version
lscpu
./topology_helper.sh      # from warmup/
cat /proc/sys/kernel/perf_event_paranoid
sudo perf stat -e cycles:u,instructions:u -- /bin/true
sudo perf list > perf-events.txt
```

If the kernel-specific tools package is absent, use an image with matching tools
or obtain the matching build from the image's administrator. A permission error
or `<not supported>` is a failed measurement, not zero events. Have the course
staff enable access on the reservation; do not silently change event definitions.
Run perf commands with sudo on these CloudLab reservations. The scoped
`perf-region.sh` helper invokes sudo itself and preserves its FIFO control paths
and `LAB_WORKER_CPUS`. Set `PERF_EVENTS` and `PERF_OUTPUT` on the helper as shown;
it passes their values to perf. Its CSV files may be owned by root. Rebuild the
programs after changing a shared header: run `make -j4 CXX=g++` and then
`make -C 02-profile-guided-optimization pgo CXX=g++` from `warmup/`.
Use user-space hardware events (`:u`) where appropriate. Software fault and
scheduler events are shown without that modifier in the exercises.

Choose machines with the required facilities. For example, the CloudLab hardware
catalog lists Intel dual-socket c6220 nodes and AMD EPYC c6525 nodes. They are
examples of different microarchitectures, not a guarantee of available
reservations or exposed NUMA topology. Inspect the allocated node; select a node
with multiple usable memory nodes for warmup 15 and enabled, allowed SMT siblings
for warmup 16. See [CloudLab's hardware catalog](https://docs.cloudlab.us/hardware.html).

## Build and verify before collecting counters

```sh
make -j4 CXX=g++
make -C 02-profile-guided-optimization pgo CXX=g++
./check-cloudlab.sh       # compile and checksum checks for all 17 on Linux x86_64
```

The PGO training build and final build use the same source and output paths.
Missing-profile warnings are fatal. This follows the filename requirements in
[GCC's instrumentation documentation](https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html).
No AVX, AVX2, or AVX-512 requirement is imposed by the default Makefiles. If you add
`-march=native`, rebuild separately on each node and record that policy.

## Distinguish two measurement scopes

- **Whole process:** `perf stat ... -- ./before ...` counts the invocation,
  including input generation, allocation, preparation, and output. This is useful
  for total work, faults, context switches, and migrations.
- **Declared region:** `../perf-region.sh ./before ...` enables counters at
  `lab::start_measurement()` and disables them in `lab::result()` before output.
  It follows the program's `scope` field. Warmups 12–16 exclude initialization
  and preparation. Other warmups include the setup and cleanup inside their
  benchmark callback; the helper does not magically turn that into kernel-only
  counting. If you isolate a loop further, change the boundaries identically in
  both versions and document them.

The helper uses `perf stat --delay=-1 --control=fifo:...` with acknowledgements,
as documented in the [perf stat manual](https://www.man7.org/linux/man-pages/man1/perf-stat.1.html).
Its output aggregates all enabled regions in the invocation. Counter-control
calls add boundary overhead and may perturb caches. Use sufficiently large
regions, compare with a matching empty-region control when that overhead could
matter, and collect elapsed-time results in separate runs without the helper.
Do not interpret `perf`'s whole-command elapsed time as the region's duration.

For warmup 13, whole-process cache misses include the eviction sweep: they cannot
establish target-only misses. For warmup 12, first-touch faults occur before the
traversal. These are reasons to use the scoped helper rather than simply choosing
more counter names.

## Select and interpret events

Each exercise supplies concrete commands for cycles/instructions and a second
small event set. Probe event support first. Generic cache aliases do not denote
the same cache level or exact behavior on every CPU. dTLB aliases and specialized
frontend, split-load, remote-memory, and coherence events require particular
care. Read the event description in `perf list --details` on the node and record
the full name. Do not transfer raw event numbers between Intel and AMD.

Use small event sets. Inspect the reported running percentage: multiplexed counts
are scaled estimates. If events do not run continuously, split them into further
passes and rerun. A grouped cycles/instructions pass helps compute IPC over the
same intervals. Event groups may fail if the requested events cannot be scheduled
together; report the failure and use separate small passes rather than assuming
missing counts are valid.

Report cycles per processed element, instructions per element, branch misses per
branch, and cache/TLB events per relevant access, as appropriate. With n elements
and R repetitions, most warmups use n*R as the denominator. The stream kernel in
14–16 uses ceil(n/8)*R, the page-stride kernel in 12 uses
ceil(n/(page_bytes/8))*R, and the counters in 17 use n*threads*R. Counts that include
setup include work beyond those operations: name them accordingly.

## Retain repeatable trials and inspect the code

The example `perf stat -r 5` commands summarize five independent processes. For
analysis, preserve individual trial files too, alternate before/after order, and
use the same sizes, seeds, distributions, placement, and compiler policy except
for the factor being studied. Run the following from a paired exercise directory:

```sh
mkdir -p results
for trial in $(seq 1 10); do
  order='before after'
  if [ $((trial % 2)) -eq 0 ]; then order='after before'; fi
  for variant in $order; do
    PERF_EVENTS=cycles:u,instructions:u \
      PERF_OUTPUT="results/$variant-$trial.csv" \
      taskset -c "$CPU" ../perf-region.sh ./"$variant" --n 1048576 --repeats 20 \
      > "results/$variant-$trial.txt"
  done
done
objdump -drwC -Mintel ./before > results/before-assembly.txt
objdump -drwC -Mintel ./after > results/after-assembly.txt
# Sampling is a separate whole-process diagnostic, not a scoped counter run.
taskset -c "$CPU" sudo perf record -e cycles:u --call-graph dwarf -o results/before.data \
  -- ./before --n 1048576 --repeats 100
sudo perf report -i results/before.data --stdio > results/before-hotspots.txt
sudo perf annotate -i results/before.data --stdio > results/before-annotated.txt
```

For the placement exercises use their specific command sequences instead. Report
variation and retain unsuccessful comparisons. Attribute a change only after
checking the actual instructions and the measurement scope. The false-sharing
exercise also gives optional `perf c2c` commands; the
[perf c2c documentation](https://www.man7.org/linux/man-pages/man1/perf-c2c.1.html)
describes platform restrictions. It is additional evidence, not a universal
Intel/AMD prerequisite for running the counter-padding comparison.
