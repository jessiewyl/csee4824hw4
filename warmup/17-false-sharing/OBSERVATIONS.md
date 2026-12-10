# Warmup 17: False sharing

## Setup and prediction (complete before running)
- Names:Jessie Wang, Rebecca Yao 
- CPU model / microarchitecture, operating system, compiler and exact flags: 
Intel Xeon gold 5512U (emerald rapids), 28 cores, 2 threads per core, L1d 48KB, L2 2MB per core, L3 52.5 MB shared, Ubuntu 24.04.5, linux kernel 6.8.0, g++ 13.3.0. flags are -O3 -std=c++20 -Wall -Wextra -g -pthread. 
- Input size, distribution, seed, run order, and relevant placement:n=1048576 increments per thread and has 20 repeats, 1 or 2 threads. The workers aer pinned - thread 0 on CPU2, thread 1 ib CPU3 which have different physical cores. 4 trials per thread count, alternating before and after. 

- Intended difference between the two versions:
In before, the threads are incremented with 8 byte counters and are in a 64 byte cache line while in after, the counters have their own cache lines. 
- Predicted result and architectural reason:
With one thread, the before and after are around the same, because there is no sharing possible for the line. For two threads, the before would be slower than the after because the core needs to have full ownership of the line to do an add atomically, and so the line switches in between thread 0 and 1, while for the after the counter each has its own line and the cores do not have to switch out lines. 
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
The total should be n*threads for both versions and the counter layout should be checked with sizeof(cell), and should be 8 bytes in the before and 64 in the after. 
- Which setup, allocation, preparation, and cleanup work is included?
creating, pinning for threads, incrementing loop, joining and summing the counters are included. 
- Which variables did you hold constant?
The flags, node, compiler, n, repeats, thread count, CPUs, and perf events. 
- Capability checks and any unsupported features:
Cycles, instructions, cache references and cache misses are supported. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | n = 1,048,576 per thread; 1 / 2 threads on CPUs 2 / 2,3 | 20 × 4 trials | 18.0 / 109.8 cycles per increment; 8.0 instr per increment | CV of cycles: 0.0 / 1.2% | total = n × threads | before-th*-t*.csv |
| After | same | same | 25.0 / 25.0 cycles per increment; 9.0 instr per increment | CV of cycles: 0.0 / 0.0% | total = n × threads | after-th*-t*.csv |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
Both loops have an atomic increment, and after has 1 extra instruction per increment. 
- Relevant counter, allocation, page-backing, or topology evidence:
There are the same amount of instruction counts between before and after except for the extra instruction in after. After akes 77% less cycles than before. Before was much slower with 2 threads than it was with 1, and for after, the 1 vs 2 threads were similar in cycles. 
- Explanation connecting the evidence to the result:
Since in before, the cache line goes between the 2 cores, there ends up being 85 more cycles per increment while in after, the counters have their won line, allowing the 2 thread case to run essentially at the same cycles as single thread. 
- Alternative explanations or confounding factors:
The extra instruction per increment makes after slower for single thread, since it adds ~7cycles every increment. 
- A condition under which the outcome could reverse, and how you would test it:
If two threads ran as siblings on the same core, they would also share the L1 cache, and the line would nto have to travel between the cores, so the cost would be less for this sharing. To test this, you can set the CPU options to 2 CPUs on the same core. 
- Relevance to your sorting implementation or selector:
For algorithms that have a counter for each thread like radix sort, and if the counters are close to each other, their updates may slow down the process becaause the cache lines will be clashing. 
## Reproduction
- Exact build and run commands:
make CXX=g++; correctness runs with LAB_WORKER_CPUS=2,3 and --threads 2; ./run17.sh (1 and 2 threads, 4 alternating trials each, n = 1,048,576, repeats = 20, events cycles:u,instructions:u and cache-references:u,cache-misses:u through ../perf-region.sh); python3 summarize17.py; objdump and size
- Paths to raw results, assembly excerpts, and any modifications:
before/after-th*-t*-region.csv, -effect.csv, before-assembly.txt, after-assembly.txt, run17.sh and summarize17.py
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
