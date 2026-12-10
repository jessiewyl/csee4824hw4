# Warmup 9: Software prefetch

## Setup and prediction (complete before running)
- Names:
- CPU model / microarchitecture, operating system, compiler and exact flags:
Intel Xeon gold 5512U (emerald rapids), 28 cores, 2 threads per core, L1d 48KB, L2 2MB per core, L3 52.5 MB shared, Ubuntu 24.04.5, linux kernel 6.8.0, g++ 13.3.0. flags are -std=c++20 -Wall -Wextra -g -O3 -ftree-vectorize -c. 
- Input size, distribution, seed, run order, and relevant placement:
n=1048576, 10,000,000. next[i]=i+1, 20 repeats 3 trials per size and alternating between the two 
- Intended difference between the two versions:
both versions follow the same chain but after adds a prefetch of the entry two steps ahead for each iteration. 
- Predicted result and architectural reason:
There might be no benefit from the prefetch on the software side as the hardware side already has a sequential chain, and the prefetch is only starting after next[p] is loaded so it only gains one iteration but adds an instruction for each step. 
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
Both versions print the same checksum. 
- Which setup, allocation, preparation, and cleanup work is included?
allocation and filling of the next element is included, the traversal and freeing of the elements as well. 
- Which variables did you hold constant?
node, compiler, flags, chain, n, repeats, cpu, perf events. 
- Capability checks and any unsupported features:
cycles, instructions, cache references, cache misses, stalls l2 miss and stalls l3 miss are supported. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | n = 1M / 10M (4 MiB / 40 MB) | 20 × 3 trials | 15.54 / 16.45 cycles per link; 12.0 instr per link | CV of cycles: 0.01 / 0.00% | checksum OK | before-n*-t*-*.csv |
| After | same | 20 × 3 trials | 15.54 / 16.44 cycles per link; 13.0 instr per link | CV of cycles: 0.01 / 0.04% | checksum OK | after-n*-t*-*.csv |
## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
Both binaries are the same size and the loop for the version with the pre fetch has the extra instruction of prefetching the next pointer. 
- Relevant counter, allocation, page-backing, or topology evidence:
the instructions went up by 1 per element, and cycles were unchanged. cache references were the same, cache misses and L2/L3 miss stall cycles were near 0 for both. 
- Explanation connecting the evidence to the result:
The prefetch had virtually no effect since the chain it is fetching from is the doing the same job as the hardware prefetch, and the CPU rarely stalled on a miss. The prefetch also had to wait util the next element to be loaded to be issued, so instead of a +2 headstart it is a +1 headstart. This waiting around also leaves idle slots - costing extra cycles. 
- Alternative explanations or confounding factors:
You can try to test this with DRAM, as both parts of this currently fit in L3 and the effects with DRAm are not clear. 
- A condition under which the outcome could reverse, and how you would test it:
If the chain was not sequential and the hardware prefetcher would not be as competent in predicting the next address, so there would be more misses and stalls, then perhaps the software prefetch could lead to a reduction in cycles, though there is still dependence between the elements of the chain. This can be tested with a chain that has a shuffled order. 
- Relevance to your sorting implementation or selector:
prefetch could help speed up the sorting process by just reducing misses and stalls. 
## Reproduction
- Exact build and run commands:
make CXX=g++, the correctness runs, ./run9.sh (n = 1M and 10M, 3 alternating trials each, repeats = 20, CPU 0, three event sets), python3 summarize9.py, objdump and size. 
- Paths to raw results, assembly excerpts, and any modifications:
Results in before/after-n*-t*-region/effect/stall.csv and the assembly files. No source changes.
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
