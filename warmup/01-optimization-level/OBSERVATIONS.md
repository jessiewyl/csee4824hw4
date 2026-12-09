# Warmup 1: Compiler optimization level

## Setup and prediction (complete before running)
- Names: Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: Intel Xeon Silver 4114 (Skylake-SP), Ubuntu 24.04, Linux kernel 6.8.0-149-generic, GCC 13.3.0. Common flags: `-std=c++20 -Wall -Wextra -g`. The driver and baseline kernel use `-O2`, while the optimized kernel uses `-O3`. 
- Input size, distribution, seed, run order, and relevant placement: 1,048,576 elements per array, with deterministic periodic inputs (`a[i] = i % 121`, `b[i] = i % 97`). No random seed is required. Use 5 repetitions for correctness checking and 20 repetitions per measurement invocation, with 10 independent paired trials. Alternate the before/after execution order between trials and pin both versions to logical CPU 0 (NUMA node 0).
- Intended difference between the two versions: Only the compiler optimization level of the arithmetic kernel changes from `-O2` to `-O3`. The driver, source code, input data, and target architecture remain identical.
- Predicted result and architectural reason: I expect the `-O3` version to execute fewer instructions and potentially require fewer CPU cycles through more aggressive loop optimization and SIMD vectorization. However, the improvement may be limited if `-O2` already generates similar instructions or if memory accesses and setup costs dominate execution.

## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
  Both versions should produce identical results for the element-wise computation. All five initial repetitions of each version produced a checksum of 213908130, matching an independently calculated Python reference. All 1,200 subsequent checksums across the formal timing and counter measurements also matched this reference. The supplied check-cloudlab.sh smoke test passed, including comparisons at n=2, 257, and 4096. These checks provide evidence of correctness, although individual output elements were not compared directly.
- Which setup, allocation, preparation, and cleanup work is included?
  The measured scope is `setup+kernel+cleanup`, including allocation of three float arrays, deterministic input initialization, kernel execution, checksum calculation, and array deallocation.
- Which variables did you hold constant?
  The CPU, compiler, common compiler flags, driver optimization level, source code, input size, input values, repetition count, and CPU placement were held constant. Both versions were pinned to logical CPU 0.
- Capability checks and any unsupported features:
  The machine supports x86-64, AVX2, AVX-512, SMT, and NUMA. Hardware performance counters were successfully accessed using sudo perf. Unprivileged perf access is restricted by perf_event_paranoid=4. No unsupported events have been identified in the initial capability test.

## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before (-O2) | n=1048576, deterministic | 10 trials x 20 reps per measurement pass | 13.6098 ms | Mean=13.6155 ms; IQR=0.0229 ms; SD=0.0175 ms | PASS (600/600) | results/formal-20261128-160315/summary.txt |
| After (-O3) | n=1048576, deterministic | 10 trials x 20 reps per measurement pass | 13.0315 ms | Mean=13.0304 ms; IQR=0.0139 ms; SD=0.0131 ms | PASS (600/600) | results/formal-20261128-160315/summary.txt |

Timing statistics are calculated across 10 independent trial medians, each obtained from 20 repetitions without the perf helper. IQR is the difference between the 75th and 25th percentiles. SD denotes sample standard deviation. Each configuration passed 600 checksum checks across three separate measurement passes: timing, cycles/instructions, and branch counters.

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
  The -O2 kernel uses a scalar loop (0x18–0x32) with movss, mulss, and addss instructions, processing one float per iteration. The -O3 kernel uses a 128-bit SSE vectorized loop (0x70–0x8a) with movups, mulps, and addps, processing four floats per iteration. Runtime alias checks, remainder handling, and a scalar fallback increase the reported kernel object text size from 137 to 378 bytes.
- Relevant counter, allocation, page-backing, or topology evidence:
  Median instructions per element decreased from 48.0043 to 43.0044 (10.42%), cycles per element decreased from 20.4737 to 19.1402 (6.51%), and branches per element decreased from 4.0026 to 3.2526 (18.74%). IPC decreased from 2.3447 to 2.2468. Branch miss rates remained very low at approximately 0.0018% and 0.0022%. All measured events reported 100% running time. Supplementary whole-process measurements confirm the scoped results. Instructions decreased from 1,008,596,467 to 903,739,315, cycles decreased from 431,056,384 to 402,659,168, and branches decreased from 84,271,236 to 68,542,686. Absolute branch misses remained nearly unchanged (17,389 vs. 17,386), suggesting that the higher branch miss rate primarily resulted from fewer executed branches rather than increased mispredictions.
- Explanation connecting the evidence to the result:
  The scalar loop executes seven instructions per element, whereas the vectorized loop executes eight instructions per four elements, predicting a reduction of five instructions per element. The measured reduction of 4.9999 instructions per element closely matches this prediction. Similarly, the measured reduction of 0.75 branches per element matches the reduction in loop iterations. Median execution time decreased by 4.25%, yielding a 1.0444x speedup. Despite lower IPC, the optimized version completes the same work with fewer instructions and cycles. The optimized version was faster in all 10 paired trials. The mean paired runtime reduction was 0.585053 ms, with a 95% paired t confidence interval of [0.568650, 0.601457] ms. A two-sided exact sign test yielded p = 0.001953, supporting a statistically significant improvement at alpha = 0.05 under the tested conditions.
- Alternative explanations or confounding factors:
  The measured region includes allocation, input initialization, checksum calculation, and cleanup. These unchanged operations can dilute the performance improvement of the vectorized kernel. Memory bandwidth and instruction delivery may also limit performance. The current measurements do not independently quantify these effects.
- A condition under which the outcome could reverse, and how you would test it:
  For very small input sizes, runtime alias checks and remainder handling may outweigh the benefits of vectorization. I would repeat the controlled comparison across smaller input sizes, such as 2, 3, 4, 16, 64, and 256 elements, using sufficiently many repetitions to obtain stable measurements.
- Relevance to your sorting implementation or selector:
  Compiler optimization and vectorization may improve regular operations in sorting algorithms, such as copying, merging, and key extraction. However, data-dependent comparisons and memory accesses may limit these benefits. Compiler settings should therefore remain consistent when comparing sorting algorithms, and their effects should be evaluated empirically.

## Reproduction
- Exact build and run commands:
  - `make CXX=g++`
  - `bash run_experiments.sh`
  - `python3 analyze_results.py | tee results/formal-20261128-160315/summary.txt`
  - `objdump -drwC -Mintel before.o`
  - `objdump -drwC -Mintel after.o`
  - `size before after before.o after.o`

- Paths to raw results, assembly excerpts, and any modifications:
  - Raw measurements: `results/formal-20261128-160315/`
  - Statistical summary: `results/formal-20261128-160315/summary.txt`
  - Assembly: `results/before-kernel.txt`, `results/after-kernel.txt`
  - Code sizes: `results/code-size.txt`
  - Correctness logs: `results/before-correctness.txt`, `results/after-correctness.txt`
  - Experiment automation: `run_experiments.sh`
  - Statistical analysis: `analyze_results.py`
  - No modifications were made to the original kernel or driver.

- Supplementary measurement and statistical analysis commands:
  - `bash run_process_counters.sh`
  - `python3 check_significance.py | tee results/formal-20261128-160315/significance.txt`

- Additional evidence files:
  - `results/formal-20261128-160315/before-process-cycles.txt`
  - `results/formal-20261128-160315/after-process-cycles.txt`
  - `results/formal-20261128-160315/before-process-branches.txt`
  - `results/formal-20261128-160315/after-process-branches.txt`
  - `results/formal-20261128-160315/significance.txt`
  
- Reproduction note: Run all commands from the 01-optimization-level directory. The experiment script creates a new timestamped results directory. For a fresh experiment, update RESULTS in analyze_results.py, OUT in run_process_counters.sh, and the output paths in the analysis commands to match the newly generated directory.
- Environment validation: From the parent warmup directory, run `./check-cloudlab.sh`. The original validation log is saved in `../results/intel/cloudlab-check.txt`.

Performance events: `cycles:u`, `instructions:u`, `branches:u`, `branch-misses:u`.

Measurement scopes:
- Independent timing and scoped counters: `setup+kernel+cleanup`.
- Supplementary whole-process counters: complete program invocation, including startup and output.

Normalization denominator: n x repetitions = 1048576 x 20 = 20971520 elements per invocation.

CPU placement: logical CPU 0 (NUMA node 0).

Event running percentage: 100% for all formal scoped counter measurements.