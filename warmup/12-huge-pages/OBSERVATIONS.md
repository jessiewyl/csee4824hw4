# Warmup 12: Huge pages and translation

## Setup and prediction (complete before running)
- Names:Jessie Wang, Rebecca Yao 
- CPU model / microarchitecture, operating system, compiler and exact flags:
The machine has one Intel Xeon Gold 5512U processor with 28 cores ( emerald rapids), each running 2 threads. Each core has a 48 KB L1 data cache, a 32 KB L1 instruction cache and a 2 MB L2 cache, and all cores share a 52.5 MB L3 cache, all with 64-byte lines. It runs Ubuntu 24.04.5 with Linux kernel 6.8.0 and uses g++ 13.3.0 with flags -O3 -std=c++20 -Wall -Wextra -g -pthread. Normal page size = 4KB
- Input size, distribution, seed, run order, and relevant placement:
n=10448576 (8 MiB, 2048 pages), and n=10000000 (76MiB, 19532 pages). program touches 1 8 byte element every 4KB page. 20 repeats, 3 runs per size, alternating before and after.
- Intended difference between the two versions:
the before version asks for 4 KB pages while the after version has 2MB huge pages. 
- Predicted result and architectural reason:
The before version needs to get a new translation every access because it is on a different 4KB page every time. The after however, does not need to get translations from the TLB that often, or evict them - therefore the after version should have less TLB misses and page walks and costing less cycles. 
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
The checksums are the same, and the huge page aspect is also checked with mapping_AnonHugePages_kB: 0 for the before version, and = 8192kB for the huge page version. 
- Which setup, allocation, preparation, and cleanup work is included?
The page stride traversal is timed for each repeat, as everything else occurs before the timing. 
- Which variables did you hold constant?
node, compiler, flags, n, repeats, stride, values, CPU and perf events.
- Capability checks and any unsupported features:
All events including cycles, instructions, dTLB-loads and dTLB-load-misses were supported. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | n = 1M / 10M (2,048 / 19,532 pages) | 20 × 3 trials | 13.87 / 20.04 cycles per page; 0.65 / 0.98 page walks per page | CV of cycles: 1.8 / 8.2% | checksum OK, AnonHugePages = 0 | before-n*-t*-*.csv |
| After | same | 20 × 3 trials | 13.53 / 22.16 cycles per page; 0.0001 / 0.0001 page walks per page | CV of cycles: 3.0 / 11.7% | checksum OK, AnonHugePages = 8192 kB | after-n*-t*-*.csv |
## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
both binaries are the same size and the loop is the same but the madvise flag is different. 
- Relevant counter, allocation, page-backing, or topology evidence:
In before, the accesses often missed the first level translation buffer, and as the array gets larger, at n=1M there were 0.65 walks per page and at n=10M there were 0.98 walks per page. These page walks were also taking 11-15 cycles per page. The page walk dropped to 0.0001 per page in the after version with huge pages. 
- Explanation connecting the evidence to the result:
The huge pages worked for reducing page walks as the 2MB translations allow the entire array to fit, while the cycles were only a few percent faster at 1M and slower at 10M - given that the page walks overlap with the time that is spent waiting for the data from eaach access. Also even though there are larger pages now, there may be lines scattered across the L2 sets and cause conflict misses, which increase the time also. 
- Alternative explanations or confounding factors:
The 10M results have a higher CV and so is noisy, while the walk_active cycles counted include when a walk is happening rather than cycles lost to just walks. 
- A condition under which the outcome could reverse, and how you would test it:
if there is an access pattern where the page walks cannot over lap and the data is in the cache like a random access of a linked llist across many pages. 
- Relevance to your sorting implementation or selector:
Sorting can involve scattered accesses, which cause TLB misses and huge pages can reduce them as shown here but the effects depend on if TLB misses are actually the root cause of the sort. 
## Reproduction
- Exact build and run commands:
make CXX=g++; ./before and ./after with --n 1048576 --repeats 5 (checksums and AnonHugePages); the measurement loop for n = 1,048,576 and 10,000,000, 3 alternating trials each, repeats = 20, CPU 0, event sets cycles:u,instructions:u, dTLB-loads:u,dTLB-load-misses:u, and dtlb_load_misses.stlb_hit:u,walk_completed:u,walk_active:u through ../perf-region.sh; objdump of both binaries; size before after; python3 summarize12.py.
- Paths to raw results, assembly excerpts, and any modifications:
before/after-n*-t*-region.csv, -effect.csv, -walk.csv, before-assembly.txt, after-assembly.txt, summarize12.py.
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
