# Warmup experiments

There are 17 warmups, worth 3 points each. Enter an experiment directory, read
its README, build it, and complete its observation sheet.
Most warmups have explicit `before.cpp`
and `after.cpp` files. Warmups 1 and 10 deliberately compile one kernel twice;
warmup 2 uses identical sources with and without profile feedback. Warmups 14–16
use one executable with different process placement.

`include/runner.hpp` supplies argument parsing, deterministic inputs, output, and
measurement support. Each experiment also has its own `include/experiment.hpp`.
Read the kernel source as well as the runner so that you know what is measured.
The `ns` field reports elapsed nanoseconds; `scope` names the measured region.
Most small examples include setup and cleanup. Warmups 12–16 measure traversal
separately. A matching checksum is a useful smoke check, not proof of equivalence.

All assignment work runs on **CloudLab Linux x86_64**. Build with `make -j4 CXX=g++`,
then run `make -C 02-profile-guided-optimization pgo CXX=g++`. Read
[MEASUREMENT.md](MEASUREMENT.md) for node setup, counter permissions, scoped
measurement, and event selection. Each exercise README includes its own perf
commands and interpretation. `check-cloudlab.sh` checks builds and execution on
the teaching platform. Use GCC 12 or newer and a recent Linux perf build.

For a controlled comparison, keep input, compiler settings (except the setting
under study), placement, and measured scope fixed. Alternate before/after order
across independent runs and report a median and a defined measure of variation.
Inspect generated code before interpreting source-level changes. Collect relevant
hardware counters separately where available; record unsupported counters. A
process-level `perf stat` includes setup even when a program's internal timer does
not. Use raw results to explain slowdowns and unchanged outcomes as carefully as
speedups. Larger inputs may require substantial memory, especially warmup 7.

A useful Linux command, from an individual experiment directory, is:

```sh
sudo perf stat -e cycles,instructions,branches,branch-misses ./before --n 1048576
objdump -drwC ./before > before-assembly.txt
objdump -drwC ./after > after-assembly.txt
```

Counter names and definitions differ between Intel and AMD. Inspect `perf list`
and verify topology, page backing, and placement on the actual allocated node.
Choose another suitable CloudLab node if NUMA or SMT facilities needed for an
exercise are absent. All three sorting project options require two distinct
microarchitectures.

## Experiments

1. [Compiler optimization level](01-optimization-level/README.md)
2. [Profile-guided optimization](02-profile-guided-optimization/README.md)
3. [Branch probability hints](03-branch-hints/README.md)
4. [Conditional branches and selection](04-branchless-selection/README.md)
5. [Inlining](05-inlining/README.md)
6. [Aliasing promises](06-aliasing/README.md)
7. [Record and key layout](07-data-layout/README.md)
8. [Preallocation](08-preallocation/README.md)
9. [Software prefetch](09-prefetch/README.md)
10. [Vectorization](10-vectorization/README.md)
11. [Array alignment](11-alignment/README.md)
12. [Huge pages and translation](12-huge-pages/README.md)
13. [Cache warming](13-cache-warming/README.md)
14. [CPU affinity](14-cpu-affinity/README.md)
15. [NUMA placement](15-numa-placement/README.md)
16. [SMT interference](16-smt-interference/README.md)
17. [False sharing](17-false-sharing/README.md)

## Run every comparison and summarize counters

From `warmup/` on CloudLab:

```sh
python3 run-all.py
```

The runner builds all warmups, including the PGO version, and obtains sudo access
for perf. Defaults are 1,048,576 elements, five repetitions per process, and three
independent trials. It alternates variant order and measures small event sets in
separate passes: cycles/instructions, branches, cache events, data TLB events,
and scheduling/page fault events. Unsupported events remain explicitly marked.

The printed results directory contains `summary.md` (readable table),
`summary.csv` (median, standard deviation, valid trial count, and counter running
percentage), `trials.csv`, machine/topology details, and all raw perf files and
program logs. Counts are totals per invocation, not per element. Hardware counts
use each program's declared region by default; scheduling and page fault counts
cover the whole process. Use `--scope process` for whole-process hardware counts.
The summary does not treat missing measurements as zeros or declare a winner.

Warmups 14–16 use placement variants of their single executable: unrestricted
versus pinned, local versus remote NUMA memory, and alone versus SMT sibling
versus other-core interference. The runner discovers allowed topology, records
its choices, and marks a warmup skipped if the required facilities are absent.
For warmup 17, it pins the two workers to distinct physical cores. A skipped
warmup still needs a suitable machine to complete the assignment. The README's
additional working set, placement verification, and specialized event studies
remain relevant; this command is a common starting measurement sweep.

For example, run a longer sweep or a selected subset:

```sh
python3 run-all.py --trials 5 --repeats 20 --n 1048576
python3 run-all.py --only 1,7,17 --no-build
```

Each invocation creates a new timestamped directory under `results/`. To choose
a new output directory explicitly, add `--output results/my-run`.
