# Warmup 13: Cache warming

## Setup and prediction (complete before running)
- Names: Jessie Wang Rebecca Yao 
- CPU model / microarchitecture, operating system, compiler and exact flags:
The machine has one Intel Xeon Gold 5512U processor with 28 cores ( emerald rapids), each running 2 threads. Each core has a 48 KB L1 data cache, a 32 KB L1 instruction cache and a 2 MB L2 cache, and all cores share a 52.5 MB L3 cache, all with 64-byte lines. It runs Ubuntu 24.04.5 with Linux kernel 6.8.0 and uses g++ 13.3.0 with flags -O3 -std=c++20 -Wall -Wextra -g -pthread.
- Input size, distribution, seed, run order, and relevant placement:
n = 1048576 uint64_t element s= 8MiB, repeats = 20, size sweep: n= 4096, 65536, 1048576 and 8388608, eviction buffer = max ( 4n, 4194302 elements), values = target[i]=i, deterministic so no seed, and run order alternates between before and after 
- Intended difference between the two versions:
in before, the program reads through a separate eviction buffer before timer starts while in after the program reads through the target itself before timer starts - so one has a cache without the target and one has a cache with the targets.
- Predicted result and architectural reason:
Since the before reads through a separate eviction buffer that is not the target, which ends up pushing the target lines out of the cache, it would likely have more cache misses and the after case when the target lines are already in the cache should have fewer misses. The instructions per element should be the same though and the difference in cache misses between before and after depends on the size of the target. 
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
They should print the same checksum, which they do and btoh values are accurate. 
- Which setup, allocation, preparation, and cleanup work is included?
The timed target traversal is measured and everything else like allocating and filling target and the eviction buffer and the pass done right before are not included. 
- Which variables did you hold constant?
Node, CPU, compiler and flags, executable for the timed part, n, repeats, stride. 
- Capability checks and any unsupported features:
cycles:u, instructions:u, cache-reference:u and cache-misses:u were supported. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | n = 4K / 64K / 1M / 8M (32 KiB / 512 KiB / 8 MiB / 64 MiB) | 20 × 3 trials | 2.01 / 1.14 / 1.10 / 1.75 cycles/elem | CV of cycles: 3.0 / 4.1 / 2.1 / 10.7% | checksum OK | before-n*-t*-*.csv |
| After | same | 20 × 3 trials | 1.05 / 0.55 / 0.98 / 1.52 cycles/elem | CV of cycles: 1.0 / 2.3 / 0.3 / 1.0% | checksum OK | after-n*-t*-*.csv |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
The loop that traverses and times the traversal is the same for before and after, but the preparation is differnet as one goes to a separate evictino buffer and one reads the target. 
- Relevant counter, allocation, page-backing, or topology evidence:
THe instructions per ekement are the same in both versions across the sizes, but at 32 KiB and 512 KiB, the before has 1 L3 reference every cache line and the after has none because its data is still in L1 or L2. But for 8MiB, both versions have L3 references since the target does not fit in L2 anymore. and at 64 MiB, there are misses in L3. 
- Explanation connecting the evidence to the result:
The reading the target before the timed traversal starts leaves the target in the cache and reading the eviction buffer pushes the target out. When the target fits in L2 or L1, it is read from there in the case of after ,but in the case of before it has to be read frmo L3, taking more cycles (doubel the amount almost) At 8MiB, the target is too big and both versions use L3 and the gap is less, with before being only around 10 percent slower. 
- Alternative explanations or confounding factors:
The prefetcher may hide some misses, also the timed traversal is only timing the process after, while in an actual process, the cost of "warming" up the cache is still present. 
- A condition under which the outcome could reverse, and how you would test it:
As mentioned in the last question, if the timing were to be extended until during the preparation stage as well, the after version may not perform as well, as it is using extra resources to read the target beforehand. Or one can test with a target that is even larger and how that changes the after version's lead on the before version. 
- Relevance to your sorting implementation or selector:
If there is a timing sort, they have to have the same state - either all previously traversed targets or all not, as otherwise some would have inaccurate timings in relation to others. 
## Reproduction
- Exact build and run commands:
make CXX=g++
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
for n in 4096 65536 1048576 8388608; do for t in 1 2 3; do
  PERF_EVENTS=cycles:u,instructions:u PERF_OUTPUT=$v-n$n-t$t-region.csv \
    taskset -c $CPU ../perf-region.sh ./$v --n $n --repeats 20
  PERF_EVENTS=cache-references:u,cache-misses:u PERF_OUTPUT=$v-n$n-t$t-effect.csv \
    taskset -c $CPU ../perf-region.sh ./$v --n $n --repeats 20
done; done
python3 summarize13.py
- Paths to raw results, assembly excerpts, and any modifications:
before-n*-t*-region.csv, after-n*-t*-region.csv, 
*-effect.csv, warmup/13-cache-warming/, before-assembly.txt and after-assembly.txt, summarize13.py
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
