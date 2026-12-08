# Warmup 11: Array alignment

## Setup and prediction (complete before running)
- Names:
- CPU model / microarchitecture, operating system, compiler and exact flags:
The machine has one Intel Xeon Gold 5512U processor with 28 cores ( emerald rapids), each running 2 threads. Each core has a 48 KB L1 data cache, a 32 KB L1 instruction cache and a 2 MB L2 cache, and all cores share a 52.5 MB L3 cache, all with 64-byte lines. It runs Ubuntu 24.04.5 with Linux kernel 6.8.0 and uses g++ 13.3.0 with flags -O3 -std=c++20 -Wall -Wextra -g -pthread. 
- Input size, distribution, seed, run order, and relevant placement:
1048576 elements x 8 bytes = 8MB, repeats 20, run order - alernating before and after in 6 trials, placement 
- Intended difference between the two versions:
In before the array start is aligned with the 64 byte boundary, but for after it is 8 byte shifted past that boundary.
- Predicted result and architectural reason:
The difference should be small across different measurements like cache misses and other things, but it might split loads and stores across cache lines - requiring two accesses instead of 1, requiring slightly higher cycles, and lower IPC in the shifted after version.
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
The results do agree. Both results print the same checksum, and are both accurage. The start addresses also align - 0 for before and 8 for the after.
- Which setup, allocation, preparation, and cleanup work is included?
The set up is allocating the vector and initializing it with zeros, then finding the pointer which is aligned in the before case and shfited in the after case. The kernel is the loop that sets p[i]=i, and consume (p,n), the cleanup is destroying the vector. 
- Which variables did you hold constant?
everything was the same (node, compiler, flags, n, repeat, CPU, perf events) except the offset of the array. 
- Capability checks and any unsupported features:
cycles, cache references and cache misses were supported. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
|Before| n = 1,048,576 | 20 per run; 6 trials × 5 runs | 66.92 M cycles:u<br>117.25 M instructions:u<br>IPC 1.75<br>7,647,000 cache references<br>776 cache misses<br>≈3.19 cycles/element (cycles ÷ (n × repeats)) | CV (std. dev. ÷ mean): cycles 0.13%, instructions 0.00%, cache references 0.01%, cache misses 137% | Checksum OK | results/node0/n1048576/ |
|After| n = 1,048,576 | 20 per run; 6 trials × 5 runs | 64.30 M cycles:u<br>91.04 M instructions:u<br>IPC 1.42<br>7,646,812 cache references<br>121 cache misses<br>≈3.07 cycles/element | CV : cycles 0.04%, instructions 0.00%, cache references 0.01%, cache misses 61% | Checksum OK | same as before |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
The loop that sums uses instructions that add 2 numbers, and they work only on 16 byte aligned addresses but the after version ran the same as the before version, so the compiler likely did 1 element separately from the rest and teh other lines were able to line up. 
- Relevant counter, allocation, page-backing, or topology evidence:
cache references were the same so the same amount of data was moved around, and the cache misses were to few. 
- Explanation connecting the evidence to the result:
shifting by 8 bytes did not change how much memory was used but it changed how the compiler ended up having different loops for the two cases and the after version ended up executing 22 percent less instructions. Since the vector accesses were aligned by the compiler, the split loads and stores did not happen. 
- Alternative explanations or confounding factors:
The instruction difference may be able to be changed on a different compiler version or different flags. 
- A condition under which the outcome could reverse, and how you would test it:
if the compiler used the unaligned vector loads and stores, the shifted version would split its accesses, and that would likely make the shifted version slower. This can e tested by testing on wider instructions. 
- Relevance to your sorting implementation or selector:
Can use sorting arrays and scratch buffers on 64 byte boundaries so vectorized loops can run without split access. 
## Reproduction
- Exact build and run commands:
make clean && make CXX=g++
./before --n 1048576 --repeats 5
./after  --n 1048576 --repeats 5
./run11.sh
python3 summarize.py results/node0/n1048576
objdump -drwC -Mintel ./before > before-assembly.txt
objdump -drwC -Mintel ./after  > after-assembly.txt
size before after
- Paths to raw results, assembly excerpts, and any modifications:
11-alignment/results/node0/n1048576
11-alignment/before-assembly.txt
11-alignment/after-assembly.txt

Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
