# Warmup 4: Conditional branches and selection

## Setup and prediction (complete before running)
- Names: Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: Intel Xeon Silver 4114 (Skylake-SP), Ubuntu 24.04, Linux kernel 6.8.0-149-generic, GCC 13.3.0. Both versions use `-O3 -std=c++20 -Wall -Wextra -g -pthread`.
- Input size, distribution, seed, run order, and relevant placement: Both input arrays contain 1,048,576 elements. The array y contains the constant value n/2, while x contains either pseudorandom uint32_t values or sequential integers. The random seed is 314159, reset before each repetition. Use 5 repetitions for correctness checking and 20 repetitions per measurement invocation, with 10 independent paired trials for each distribution. Alternate execution order and pin both versions to logical CPU 0 (NUMA node 0).
- Intended difference between the two versions: The baseline uses an explicit if-else statement to select the larger of x[i] and y[i], while the alternative uses a ternary conditional expression. Both versions perform the same computation.
- Predicted result and architectural reason: I expect the compiler to potentially generate equivalent machine instructions for both source forms, resulting in little performance difference. If the ternary expression generates branchless selection while the baseline retains a conditional branch, performance may depend on branch predictability and data dependencies. The supplied random workload has highly biased comparison outcomes, while the regular workload has only one outcome transition. Therefore, neither workload necessarily produces frequent branch mispredictions.

## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
  Both versions should produce the same sum of element-wise maximum values. All 20 initial checksum checks passed. The expected checksums were 2249108850956366 for random inputs and 687194505216 for regular inputs.
- Which setup, allocation, preparation, and cleanup work is included?
  The declared measurement scope is `setup+kernel+cleanup`, including vector allocation, input initialization, maximum selection, summation, and vector deallocation.
- Which variables did you hold constant?
  Both versions use identical compiler flags, input size, input distribution, random seed, repetition count, and CPU placement. All evaluation runs are pinned to logical CPU 0. The intended difference is the source-level implementation of conditional selection.
- Capability checks and any unsupported features:
  The supplied CloudLab smoke test previously passed. Hardware performance counters and scoped measurements are available through sudo perf. All measurement commands completed successfully. Counter validity and running percentages will be checked during statistical analysis.


## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | Random, n=1048576 | 10 x 20 | 9.119974 ms | Mean=9.124415; SD=0.015680; IQR=0.021537 ms | PASS (600/600) | summary.txt |
| After | Random, n=1048576 | 10 x 20 | 7.971243 ms | Mean=7.972547; SD=0.010208; IQR=0.009432 ms | PASS (600/600) | summary.txt |
| Before | Regular, n=1048576 | 10 x 20 | 7.782017 ms | Mean=7.784576; SD=0.017090; IQR=0.014050 ms | PASS (600/600) | summary.txt |
| After | Regular, n=1048576 | 10 x 20 | 6.639068 ms | Mean=6.637828; SD=0.011393; IQR=0.016664 ms | PASS (600/600) | summary.txt |

Timing statistics are calculated across 10 independent trial medians, each obtained from 20 repetitions without the perf helper. SD denotes sample standard deviation, and IQR denotes the interquartile range. All timing statistics are expressed in milliseconds.

Each configuration passed 600 checksum checks across three measurement passes: independent timing, scoped cycles/instructions, and scoped branch counters. All 2,400 formal and 800 supplementary whole-process checksum checks passed.

Evidence directory: `results/formal-20261128-214649/`.


## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
  Both versions eliminate the data-dependent conditional branch in the selection loop, but they use different selection mechanisms. The baseline loop (0x2960–0x297f) uses scalar conditional selection through cmp and cmovb, computing both candidate accumulation results and selecting one. It processes one element per iteration.

  The alternative loop (0x2980–0x29ce) uses 128-bit SIMD instructions to process four elements per iteration. It uses psubd and pcmpgtd to implement unsigned comparisons, selects maximum values through pand, pandn, and por, and widens the selected values to 64-bit integers using punpckldq and punpckhdq before accumulating them with paddq.

  The alternative also performs horizontal reduction and includes scalar remainder handling using cmovb. Since the tested input size is divisible by four, no remainder elements need to be processed.

  The executable text size increases from 14,085 to 14,277 bytes. Therefore, the experiment compares scalar branchless selection with vectorized branchless selection rather than branching with branchless execution.

- Relevant counter, allocation, page-backing, or topology evidence:
  For random inputs, instructions per element decrease from 26.628794 to 21.128806 (20.65%), cycles per element decrease from 10.344228 to 7.644300 (26.10%), and branches per element decrease from 2.127380 to 1.377380 (35.25%). IPC increases from 2.574266 to 2.764000.

  For regular inputs, instructions per element decrease from 12.878796 to 7.378806 (42.71%), cycles per element decrease from 7.175151 to 4.478419 (37.58%), and branches per element decrease from 1.377380 to 0.627380 (54.45%). IPC decreases from 1.794916 to 1.647636.

  Branch misses per element remain approximately 0.000062 across all configurations. Although branch miss rates increase by 54.69% and 119.80% for random and regular inputs, respectively, the absolute number of mispredictions per element remains nearly unchanged.

  Supplementary whole-process measurements reproduce the same overall counter trends. All scoped performance events report 100% running time.

- Explanation connecting the evidence to the result:
  The baseline selection loop executes 10 instructions per element, while the alternative executes 18 instructions per four elements. This predicts a reduction of 5.5 instructions per element. The measured reductions are 5.499988 for random inputs and 5.499990 for regular inputs, closely matching the theoretical prediction.

  Similarly, processing four elements per iteration reduces loop-control branches from one per element to one per four elements. The predicted reduction of 0.75 branches per element matches the measured reduction of 0.750000 for both distributions.

  These results directly connect the observed reduction in dynamic instructions and branches to the SIMD transformation. Vectorized accumulation also changes the loop-carried dependency structure, which may further improve throughput.

  The alternative reduces median execution time by 12.60% for random inputs and 14.69% for regular inputs, yielding speedups of 1.144109x and 1.172155x, respectively.

  The increased branch miss rates primarily result from fewer executed branches rather than more mispredictions. Furthermore, the regular workload achieves a speedup despite lower IPC because the reduction in executed instructions outweighs the decrease in IPC.

  The alternative is faster in all 10 paired trials for both distributions. The mean paired runtime reductions are 1.151869 ms and 1.146749 ms, with respective 95% confidence intervals of [1.137597, 1.166140] ms and [1.130421, 1.163077] ms. Both comparisons yield a two-sided exact sign-test p-value of 0.001953 and remain significant after Bonferroni correction.

- Alternative explanations or confounding factors:
  The measurement region includes allocation, input initialization, selection, summation, and cleanup. Consequently, the reported speedups do not isolate the selection loop.

  Random input generation introduces additional computational work, which may dilute the relative benefit of vectorization. Both supplied distributions also have highly predictable selection outcomes, and neither compiled selection loop contains a data-dependent conditional jump.

  The reduction in user-space cycles is larger than the reduction in elapsed execution time. Kernel-mode activity, memory management, page faults, and processor frequency may contribute to this difference, but their individual effects were not directly measured.

  Although the assembly and counter differences strongly support vectorization as the primary explanation, its isolated contribution to runtime was not measured independently.

- A condition under which the outcome could reverse, and how you would test it:
  For small input sizes, SIMD initialization, horizontal reduction, and scalar remainder handling may outweigh the benefits of vectorization. I would repeat the paired measurements across smaller input sizes, including sizes that are not multiples of four.

  As an additional controlled experiment, I would compile both versions with -fno-tree-vectorize and inspect their assembly again. Comparing these results against the original -O3 builds would help distinguish the effect of vectorization from other compiler transformations.

- Relevance to your sorting implementation or selector:
  Sorting performance depends not only on eliminating data-dependent branches but also on whether the resulting computation can exploit SIMD parallelism. Expressing selection as a value computation may expose vectorization opportunities that are less apparent when selection is embedded in conditional accumulation.

  Regular operations such as key comparisons, partitioning, and merging may benefit from SIMD instructions when data dependencies and memory-access patterns permit them. However, source-level branchless expressions do not guarantee a particular machine-code implementation.

  Sorting optimizations should therefore be evaluated using generated assembly, dynamic instruction counts, branch counts, and execution time rather than relying solely on source-level syntax or branch miss rates.



## Reproduction
- Exact build and run commands:
  - `make -B CXX=g++`
  - `bash run_experiments.sh`
  - `python3 analyze_results.py results/formal-20261128-214649 | tee results/formal-20261128-214649/summary.txt`
  - `cat results/formal-20261128-214649/assembly/main-diff.txt`
  - `cat results/formal-20261128-214649/assembly/code-size.txt`
  - `grep -n -B 8 -A 12 -E '\b(cmov[a-z]+|v?pmax[a-z]+|v?pcmpgt[a-z]+)\b' results/formal-20261128-214649/assembly/{before,after}-main.txt | tee results/formal-20261128-214649/assembly/selection-evidence.txt`

- Paths to raw results, assembly excerpts, and any modifications:
  - Raw experimental results: `results/formal-20261128-214649/`
  - Build logs: `results/formal-20261128-214649/build/build.txt`
  - Source comparison: `results/formal-20261128-214649/build/source-diff.txt`
  - Initial correctness logs: `results/formal-20261128-214649/correctness/`
  - Full disassembly: `results/formal-20261128-214649/assembly/`
  - Baseline main function: `results/formal-20261128-214649/assembly/before-main.txt`
  - Alternative main function: `results/formal-20261128-214649/assembly/after-main.txt`
  - Assembly comparison: `results/formal-20261128-214649/assembly/main-diff.txt`
  - Selection evidence: `results/formal-20261128-214649/assembly/selection-evidence.txt`
  - Code sizes: `results/formal-20261128-214649/assembly/code-size.txt`
  - Statistical summary: `results/formal-20261128-214649/summary.txt`
  - Supplementary whole-process counters: `results/formal-20261128-214649/process/`
  - Environment validation: `../results/intel/cloudlab-check.txt`
  - Experiment automation: `run_experiments.sh`
  - Statistical analysis: `analyze_results.py`
  - No modifications were made to the original C++ source files or Makefile.

Performance events: `cycles:u`, `instructions:u`, `branches:u`, `branch-misses:u`.

Measurement scopes:
- Independent timing and scoped counters: `setup+kernel+cleanup`.
- Supplementary whole-process counters: complete program invocation.

Normalization denominator: n x repetitions = 1048576 x 20 = 20971520 elements per invocation.

CPU placement: logical CPU 0 (NUMA node 0).

Event running percentage: 100% reported for all scoped counter measurements.

Reproduction note: The measurement script creates a new timestamped results directory. Pass the newly generated directory to analyze_results.py and update the assembly inspection paths when reproducing the experiments.

