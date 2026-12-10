# Warmup 15: NUMA placement

## Setup and prediction (complete before running)
- Names: Jessie Wang, Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags:
c220g5, 2 intel Xeon silver 4114 processors, 10 cores each with 2 threads each core (40 logical cpUs), L1d 32KB, L2 1MB, L3 13.75 MB. 2 NUMA nodes, node 0 has 96 GB and node 1 has 97 GB. Nodes are 10 local, 21 remote. g++ 13.3.0 with flags -O3 -std=c++20 -Wall -Wextra -g. 
- Input size, distribution, seed, run order, and relevant placement:
n=8388608 uint64_t values, values ix17, no seed, 20 repeats. Pinned to CPU2, 4 trials alternating order, memory bound to node 0 or 1, which were local or remote. 
- Intended difference between the two versions:
The only difference is where the memory is - local on node 0 or remote on node 1. 
- Predicted result and architectural reason:
Since the data is still read the same way the instruction count and cache misses should be the same, but if it is remote the accesses have to go between the two sockets and cost more every cycle and when there is a miss. 
## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
The checksum are the same and are accurate. Numastat shows that there was 65.9MB of memory on node 0 with membind=0, and 65.7 M of memory on node 1 for membind =1. 
- Which setup, allocation, preparation, and cleanup work is included?
Everything is included in the measurements. 
- Which variables did you hold constant?
program, input, CPU, repeats, perf events. 
- Capability checks and any unsupported features:
cycles, instructions, cache references, cache misses, and mem_load_l3_miss_retired.local_dram and mem_load_l3_miss_retired.remote_dram also were supported. 
## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | n = 8,388,608 (64 MiB) | 20 × 4 trials | 13.75 cycles/line, IPC 0.29; 0.54 local-DRAM loads/line | CV of cycles 0% | checksum OK; numastat 65.9 MB on node 0 | node-0-*-t*.* |
| After | same | same | 19.86 cycles/line, IPC 0.20; 0.57 remote-DRAM loads/line | CV of cycles 1% | checksum OK; numastat 65.7 MB on node 1 | node-1-*-t*.* |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
The binaries are the same just the memory binding differs.
- Relevant counter, allocation, page-backing, or topology evidence:
The remote memory spent 44% more cycles for every ine, while the instructions cache references and cache misses were all the same. THe DRAM source counters show that for each of the two options, the local did not load from the remote DRAM and the remote did not load from the local DRAM. 
- Explanation connecting the evidence to the result:
Though both runs had cache misses, the remote ones costed longer giving a lower IPC. The slowdown is not as large as the distance between the nodes though as the hardware prefetcher likely hid some of that latency. 
- Alternative explanations or confounding factors:
If assuming the prefetcher reduced the cost for some of the remote accesses and lessened the difference between the two versions, then it does not measure accurately the case when the prefetcher cannot predict an access pattern. 
- A condition under which the outcome could reverse, and how you would test it:
If the accesses did not have to access the DRAM, and all the data fit in L3, then there would be less of a difference in placing the data in local vs. remote. 
- Relevance to your sorting implementation or selector:
For sorting algorthms that can run in parallel, their data can be placed on remote or local, but it can be arranged so that the different workers can locally access the data for their partitioned workload instead of having to do remote access. 
## Reproduction
- Exact build and run commands:
make CXX=g++; ../topology_helper.sh; correctness runs with numactl --physcpubind=2 --membind=0 and =1; CPU=2 LOCAL_NODE=0 REMOTE_NODE=1 ./run15.sh (4 alternating trials, n = 8,388,608, repeats = 20, event sets cycles:u,instructions:u, cache-references:u,cache-misses:u, and the two mem_load_l3_miss_retired DRAM events); the numastat and numa_maps snapshots on a long run; python3 summarize15.py.
- Paths to raw results, assembly excerpts, and any modifications:
node-0/1-proc-t*.txt, -region-t*.csv, -cache-t*.csv, -numa-t*.csv, numa-maps-node0/1.txt, placement-node0/1.txt, benchmark-assembly.txt, run15.sh and summarize15.py. 
Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
