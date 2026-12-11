# Warmup 8: Preallocation

## Setup and prediction (complete before running)
- Names: Jessie Wang, Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: c220g5 wisconsin, 2 intel xeon silver 4114 processorsm each with 10 cores running 2 threads (40 CPUs). Each core with 32 KB L1 data cache, each processor has 13.75 MB shared L3 cache with 64 byte lines. 2 NUMA nodes, running 24.04.5 with linux kernel 6.8.0. using g++13.3.0 with flags -O3 -std=c++20 -Wall -Wextra -g -pthread.
- Input size, distribution, seed, run order, and relevant placement:
n=1048576 uint32_t values appended per repeat, 20 repeats per run and each repeat has a new vector. The values are deterministic, 6 independent trials, alternating order. Both versions pinned to lowest allowed CPU. 
- Intended difference between the two versions:
After calls values.reserve(n) before the push_back loop while before starts just with an empty vector and grows every time capacity is hit. After allocates the 4MiB buffer at the beginning while before has to copy over the vector every time it has to grow. 
- Predicted result and architectural reason:
instructions will be the same, cycles will be lower in after and the page faults will also be lower. Since the before does not use reserve, each time push_back is called, if the vector is full, the vector requests a new block with double the capacity and copies all the elements over and then frees the old block. Each growth step costs the process more cycles, and traffic in cache and memory. 
In the before case, when it hits a growth step, there will need to be a malloc, to allocate more capacity, which will cost a lot of cycles for large blocks
Then it will need to copy the values over to the new block, which costs more cycles and puts traffic in the caches and memory since the CPU has to load the data into a register to store it into the new block, and each load and store go through the caches. 
When the vector grows to larger sizes, each growth step costs significantly more in the before run than the after run. 

## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed? They should have the same sum and they do. checksum is sufficient in this case. 
- Which setup, allocation, preparation, and cleanup work is included?
Set up is making the empty vector; allocation in after is once with values.reserve(n), and with before, there are multiple allocations every time the vector is filled up and push_back is called, as it then needs a bigger capacity block; the cleanup work is when the vector is freed at the end of each repeat. 
- Which variables did you hold constant?
machine, compiler, n, input, perf events, repeats. 
- Capability checks and any unsupported features:
cycles, instructions and page faults and minor faults were supported, each event set was running separately. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | n=1,048,576, repeats=20 | 6 trials × 5 runs | 114.69 M cycles:u; 259.07 M instr:u; IPC 2.26; 40,485 page faults | CV 0.40% cycles, 0.00% instr, 0.00% faults | checksum OK | results/n1048576/before-proc-*.txt |
| After  | n=1,048,576, repeats=20 | 6 trials × 5 runs | 99.82 M cycles:u; 258.81 M instr:u; IPC 2.59; 2,176 page faults | CV 0.07% cycles, 0.00% instr, 0.02% faults | checksum OK | results/n1048576/after-proc-*.txt |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
the loop that calls the push_backs is the same for both, and assembly is also the same, the difference is just the call of reserve(n)
- Relevant counter, allocation, page-backing, or topology evidence:
13% less cycles in after; IPC goes from 2.26 to 2.59 in after (since instructions are basically the same), page faults go down 95%. 
- Explanation connecting the evidence to the result:
The reduction page faults make sense as now there is one allocation as the reserve(n) function sets aside a fixed size of space with reserve(n) though since there are no physical mappings of the virtual addresses yet, it still hits a certain amount of page faults each time a new page needs to be opened. There is a large reduction in page faults as before, when the data needed to be copied, it required having memory for both the old and new copy, which was consuming excessive memory space. 
The reduction in cycles comes from the fact that there is no need to copy over the data every time capacity is hit, and then having to free the old space. 
The IPC went up as although there are the same amount of instructions, the after version had less cycles  

- Alternative explanations or confounding factors:
program startup, fault handling.
- A condition under which the outcome could reverse, and how you would test it:
if vector was reused between the repeats and the gap between before and after would not be so large, you can test thus by moving the vector out of the function. 
- Relevance to your sorting implementation or selector:
merge sort uses output vectors and reserving them is an option because the size is known, and can help avoid traffic in cache and memory as well as excessive page faults that can happen if containers grow. 
## Reproduction
- Exact build and run commands:
make clean && make CXX=g++
./run.sh   (N=1048576, REPS=20, TRIALS=6, CPU 0, alternating order)
python3 summarize.py results/n1048576
- Paths to raw results, assembly excerpts, and any modifications:
results/n1048576/ (proc .txt and region .csv files), before-assembly.txt,after-assembly.txt. 
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
