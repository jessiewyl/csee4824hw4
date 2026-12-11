# Warmup 10: Vectorization

## Setup and prediction (complete before running)
- Names:
- CPU model / microarchitecture, operating system, compiler and exact flags:
Intel Xeon gold 5512U (emerald rapids), 28 cores, 2 threads per core, L1d 48KB, L2 2MB per core, L3 52.5 MB shared, Ubuntu 24.04.5, linux kernel 6.8.0, g++ 13.3.0. flags are -std=c++20 -Wall -Wextra -g -O3 -ftree-vectorize -c for after and -std=c++20 -Wall -Wextra -g -O3 -fno-tree-vectorize -c for before. 
- Input size, distribution, seed, run order, and relevant placement:
n=2048, 1048576 (12MiB and fits in L3), 10,000,000 (120 MB, DRAM). reapeats 5000,20, 5. values - a[i]=i mod 121, b[i]=i mod 97. 3 trials per size, alternating before and after order. pinned to CPU 0. 
- Intended difference between the two versions:
Main.cpp is the same, the kernel is compiled differently, before processes 1 float per instruction while after has vectorization and processes four floats per instruction. 
- Predicted result and architectural reason:
The kernel with vectorization should need 4 times less instructions because each one is handling 4 floats. The total instruction will not decrease that much because the driver does not change and the cache traffic will also be the same. The cycles will drop and drop the most when the data fits in L1. 
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
both versions printed the same checksum at every size and are accurate. 
- Which setup, allocation, preparation, and cleanup work is included?
each repeat allocates and zeroes three vectors, filling a and b and runs the kernel - summing the c into the checksum and freeing the vectors. 
- Which variables did you hold constant?
Node, compiler, driver, flags instruction sets, n, repeats, values, CPU, perf events. 
- Capability checks and any unsupported features:
cycles, instructions and cache references and cache misses are suppored, no multiplexing. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | n = 2K / 1M / 10M (24 KB / 12 MiB / 120 MB) | 5000 / 20 / 5 × 3 trials | 11.83 / 13.85 / 15.41 cycles/elem; 48.9 / 48.0 / 48.0 instr/elem | CV of cycles: 0.19 / 0.05 / 0.51% | checksum OK | before-n*-t*-*.csv |
| After | same | same | 10.14 / 13.13 / 14.96 cycles/elem; 43.9 / 43.0 / 43.0 instr/elem | CV of cycles: 0.05 / 0.28 / 0.14% | checksum OK | after-n*-t*-*.csv |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
Before version uses scalar instructions that handle one float each (mulss, addss), and after uses instructions like mulps and addps that process 4 floats at a time on 16 byte resgisters. The driver code is the same.
- Relevant counter, allocation, page-backing, or topology evidence:
Instructions dropped by 5 per element at all the sizes, this aligns with how the kernel reduces its number of instructions from 6-7 instructions per element to 1.5 (about 4 times less), while the cache references were the same for both - showing that the same data was being moved in both. They also had the same cache misses at 10M, showing that it is memory bound at that point. 
- Explanation connecting the evidence to the result:
The vectorization reduced the instructions in the kernel by 4 times, but the kernel is only a part of the measured work so the rest remained the same for both and the total instructions were dropped only by 10 percent. The cycles decrease less and less as the amount of data grew, and at 10M, the data was coming from the DRAM so the improvement in the after version was bounded by memory despite the slight decrease in instructions. 
- Alternative explanations or confounding factors:
The cache reference and miss counts at 2048 are near zero so the percentages are not that significant. The check for overlapping arrays also adds work to the vectorized version. 
- A condition under which the outcome could reverse, and how you would test it:
You could see how vectroization reduces cycles for a kernel that does more complicated math for each element or if the vectors were larger and made the kernels even cheaper, this can be tested by timing only the kernel with perf record to see how the kernel itself speeds up without the driver code. 
- Relevance to your sorting implementation or selector:
Many processes in sorting can be vectorized. However since the large inputs are still bounded by memory, vectorization might not help that much with those, but rather more with smaller inputs that fit in the cache. 
## Reproduction
- Exact build and run commands:
make CXX=g++; correctness runs of ./before and ./after at --n 1048576 --repeats 5; ./run10.sh (n = 2,048, 1,048,576 and 10,000,000 with 5,000, 20 and 5 repeats, 3 alternating trials each, CPU 0, events cycles:u,instructions:u and cache-references:u,cache-misses:u through ../perf-region.sh); python3 summarize10.py; 
- Paths to raw results, assembly excerpts, and any modifications:
before/after-n*-t*-region.csv and -effect.csv, before-assembly.txt, after-assembly.txt, run10.sh and summarize10.py. 
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
