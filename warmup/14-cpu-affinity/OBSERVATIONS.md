# Warmup 14: CPU affinity

## Setup and prediction (complete before running)
- Names: Jessie Wang Rebecca Yao 
- CPU model / microarchitecture, operating system, compiler and exact flags:
Intel Xeon gold 5512U (emerald rapids), 28 cores, 2 threads per core, L1d 48KB, L2 2MB per core, L3 52.5 MB shared, Ubuntu 24.04.5, linux kernel 6.8.0, g++ 13.3.0. with flags: -O3 -std=c++20 -Wall -Wextra -g main.cpp -o benchmark
- Input size, distribution, seed, run order, and relevant placement:
n=1048576 uint64_t values, values ix17, 100 repeats, 4 trials, alternating between unrestricted and pinned, the pinned ones use CPU 2 while the unrestricted ones use CPUs0-55. 
- Intended difference between the two versions:
THey run the same program but one is unrestricted one is pinned to CPU2. 
- Predicted result and architectural reason:
The machine being mostly idel, the system should not have reason to move the program that is single threaded to different CPUs, so they should be the same results. 
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
The checksums are the same and are accurate. 
- Which setup, allocation, preparation, and cleanup work is included?
The scoped measurement is only the traversal part of the run, but the other measurements like task clock and cycles include the full run. 
- Which variables did you hold constant?
executable, n, repeats, data, perf events.
- Capability checks and any unsupported features:
all events used were supported. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | n = 1,048,576 (8 MiB) | 100 × 4 trials (proc: × 5 runs) | 6.30 region cycles per accessed line; 0 migrations; 0 context switches; 26.50 ms task-clock | CV of region cycles 4.4% | checksum OK | unrestricted-*-t*.* |
| After | same | same | 6.63 region cycles per accessed line; 0 migrations; 1 context switch; 26.95 ms task-clock | CV of region cycles 0.0% | checksum OK | pinned-*-t*.* |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
same binary for both runs.
- Relevant counter, allocation, page-backing, or topology evidence:
Context switches were 0 and 1, the instruction counts were identical and region cycles per line did not differ much but was 0.36 higher for the pinned. 
- Explanation connecting the evidence to the result:
For the unrestricted run, it was never migrated since the machine was idle so the differences between the two runs is mainly on the consistency of the pinned version. The unrestricted could start on different cores with different neighbors and caches while the pinned had to stay on CPU2. 
- Alternative explanations or confounding factors:
The pinned CPU 2 also shares its core with another CPU so the activity on the other CPU could slow the pinned runs. 
- A condition under which the outcome could reverse, and how you would test it:
on a machine where migration might occur - if it is more busy and there are other programs asking for CPUs, the operating system would have to move or pause the unrestricted program, and you could observe the benefits of pinning on speed and consistency. This could be tested by running a load on several CPUs and do it for both modes. 
- Relevance to your sorting implementation or selector:
The soring process can be pinned to a CPU or set to unrestricted depending on the type of sorting algorithms. For example if the sort can be parallel, the different threads can be run on differnt cores and for sorts that require measuring benchmarks, pinned runs will ensure consistency better than unrestricted. 
## Reproduction
- Exact build and run commands:
make CXX=g++; ../topology_helper.sh; check that taskset -p $$ covers all CPUs; correctness runs with and without taskset -c 2; CPU=2 ./run14.sh (4 alternating trials, n = 1,048,576, repeats = 100, with whole-process task-clock, context-switches and cpu-migrations, whole-process cycles:u,instructions:u, and the region cycles:u,instructions:u through ../perf-region.sh); python3 summarize14.py.
- Paths to raw results, assembly excerpts, and any modifications:
unrestricted/pinned-sched-t*.txt, -proc-t*.txt, -region-t*.csv, run14.sh and summarize14.py. 
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
