# Warmup 16: SMT interference

## Setup and prediction (complete before running)
- Names: Jessie Wang, Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags:
Intel Xeon gold 5512U (emerald rapids), 28 cores, 2 threads per core, L1d 48KB, L2 2MB per core, L3 52.5 MB shared, Ubuntu 24.04.5, linux kernel 6.8.0, g++ 13.3.0. flags are -O3 -std=c++20 -Wall -Wextra -g main.cpp -o benchmark. 
- Input size, distribution, seed, run order, and relevant placement: 
n=1048576 uint64_t values, values ix17, 20 repeats, target is pinned to CPU 2, the competing process is running on CPU 3 or 30, which are respectively on the same core and on a different core. 
- Intended difference between the two versions:
The competitor's core changes from either no competitor, or on the same physical core or another physical core. 
- Predicted result and architectural reason:
When the competitor runs on the same core, the two processes will have to share resources, and the L1 L2 cache and TLB so there would be more cache misses and lower IPC. 
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
The checksum is the same and accurate. 
- Which setup, allocation, preparation, and cleanup work is included?
the traversals were included while the setup, output and competitor results were not included. 
- Which variables did you hold constant?
target program, input, CPU, repeats and perf events. 
- Capability checks and any unsupported features:
cycles, instructions, cache reference and cache misses are all supported. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| alone | n = 1,048,576 (8 MiB), target on CPU 2 | 20 × 4 trials | 6.63 cycles/line, IPC 0.60 | CV of cycles 0% | checksum OK | alone-*-t*.csv |
| same core | same | same | 13.13 cycles/line, IPC 0.31 | CV of cycles 0% | checksum OK, competitor active | sibling-*-t*.csv |
| dif core | same | same | 6.68 cycles/line, IPC 0.60 | CV of cycles 1% | checksum OK, competitor active | other-*-t*.csv |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
The binary is the same in all three. The competitor runs are different. 
- Relevant counter, allocation, page-backing, or topology evidence:
When the competitor is on the same physical core, the cycles per line doubled. When the competitor is on the other core, there were no changes for the IPC, while the instruction and cache references were the same in both. 
- Explanation connecting the evidence to the result:
On the same core, the target spends extra cycles waiting for lines from L3 cache while the core must split its resources bewteen the two threads, while on a different core, there is no wait time as everything fits in L3. 
- Alternative explanations or confounding factors:
The workload of the program could change how the processes compete on the same core - if they were competing for execution rather than memory, the results may be different. 
- A condition under which the outcome could reverse, and how you would test it:
If the data did not fit in L3, then the case where the competitior is on a different physical core will also have to compete for memory. This could be tested with a larger n. 
- Relevance to your sorting implementation or selector:
For parallel sorting algorithms, you can put the threads on different physical cores rather than on the same core, especially for things like merging. 
## Reproduction
- Exact build and run commands:
make CXX=g++; ../topology_helper.sh to choose TARGET = 2, SIBLING = 30, OTHER = 3; correctness runs alone and with ./run.sh for each placement; ./run16.sh (4 trials, rotating order, MEASURE=region, events cycles:u,instructions:u and cache-references:u,cache-misses:u); python3 summarize16.py.
- Paths to raw results, assembly excerpts, and any modifications:
alone/sibling/other-region-t*.csv, -cache-t*.csv, alone-sched-t*.txt, run16.sh and summarize16.py. 
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
