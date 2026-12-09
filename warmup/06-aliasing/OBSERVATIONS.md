# Warmup 6: Aliasing promises

## Setup and prediction (complete before running)
- Names: Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: Intel Xeon Silver 4114 (Skylake-SP), Ubuntu 24.04, Linux kernel 6.8.0-149-generic, GCC 13.3.0. Both versions use identical compiler flags: `-O3 -std=c++20 -Wall -Wextra -g -pthread`.
- Input size, distribution, seed, run order, and relevant placement: Three separately allocated float arrays, each containing 1,048,576 elements. Inputs are deterministic and periodic, with a[i] = i % 121 and b[i] = i % 97. No random seed is required. Use 5 repetitions for correctness checking and 20 repetitions per measurement invocation, with 10 independent paired trials. Alternate execution order and pin both versions to logical CPU 0 (NUMA node 0).
- Intended difference between the two versions: The alternative adds __restrict__ qualifiers to the three kernel pointers, providing a valid no-alias promise. Both versions retain the noinline attribute and perform identical arithmetic on separately allocated arrays.
- Predicted result and architectural reason: I expect the restricted version to eliminate runtime alias checks and potentially simplify vectorization. However, GCC may already vectorize the baseline using runtime overlap checks and a scalar fallback. If both versions execute equivalent vectorized loops, performance differences may be small because the runtime checks occur only once per kernel invocation. Memory-access costs and setup overhead may further limit the benefit.

## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
  Both versions must produce identical output arrays satisfying dst[i] = a[i] + 3.0f * b[i]. An independent Python reference produces the expected checksum of 213908130 for n=1048576. All 10 initial checksum checks passed.

  Additional element-by-element validation was performed against an independent arithmetic reference for seven input sizes: 1, 2, 3, 4, 5, 17, and 1048576. All output elements from both versions matched the expected values. All arrays were separately allocated to satisfy the no-alias contract.

- Which setup, allocation, preparation, and cleanup work is included?
  The declared measurement scope is `setup+kernel+cleanup`, including array allocation, deterministic input initialization, kernel execution, checksum calculation, and array cleanup. The separate element-wise validation program is excluded from performance measurements.

- Which variables did you hold constant?
  Both versions use identical compiler flags, input sizes, input values, arithmetic operations, repetition counts, and CPU placement. All measurements are pinned to logical CPU 0. The intended difference is the addition of __restrict__ qualifiers to the kernel pointers.

- Capability checks and any unsupported features:
  The supplied CloudLab smoke test previously passed. User-space hardware performance counters and scoped measurements are available through sudo perf. The cache-references:u and cache-misses:u capability probe completed successfully, with both events reporting 100% running time. Formal counter validity and running percentages will be verified during statistical analysis.


## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before (without restrict) | n=1048576, deterministic | 10 x 20 | 12.369110 ms | Mean=12.366094; SD=0.022089; IQR=0.036078 ms | PASS (600/600) | results/formal-20261128-224640/summary.txt |
| After (with restrict) | n=1048576, deterministic | 10 x 20 | 12.345468 ms | Mean=12.364503; SD=0.039057; IQR=0.023769 ms | PASS (600/600) | results/formal-20261128-224640/summary.txt |

Timing statistics are calculated across 10 independent trial medians, each obtained from 20 repetitions without the perf helper. SD denotes sample standard deviation, and IQR denotes the interquartile range. All timing statistics are expressed in milliseconds.

Each configuration passed 600 checksum checks across three measurement passes: independent timing, scoped cycles/instructions, and scoped cache counters. All 10 initial, 1,200 formal, and 400 supplementary whole-process checksum checks passed.

Independent element-wise validation also passed for all seven tested input sizes: 1, 2, 3, 4, 5, 17, and 1048576.

The expected checksum for n=1048576 was 213908130.

Evidence directory: `results/formal-20261128-224640/`.

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
  GCC vectorization diagnostics confirm that both versions are vectorized using 16-byte and 8-byte vectors. However, only the baseline reports loop versioning because of possible aliasing.

  The baseline kernel contains two runtime alias-check sequences at 0x2e7d–0x2e9f. These sequences contain ten instructions in total and check whether the relative addresses of the destination and input arrays permit safe vectorization. If the checks fail, execution branches to a scalar fallback path at 0x2f50.

  The restricted version eliminates these runtime alias checks and the corresponding scalar fallback loop, while retaining necessary input-size checks and remainder handling.

  The baseline SIMD loop (0x2ed0–0x2eea) and restricted SIMD loop (0x2e98–0x2eb1) contain equivalent sequences of eight instructions, including movups, mulps, and addps. Both process four floats per iteration using 128-bit SIMD registers.

  For the tested non-overlapping arrays and input size divisible by four, the executed kernel-entry paths contain 27 and 13 instructions, respectively, including their alignment NOPs. The resulting reduction of 14 instructions comprises ten alias-check instructions, two register-transfer instructions, and two instructions associated with a separate singleton-size check.

  The executable text size decreases from 14,397 to 14,269 bytes, a reduction of 128 bytes.

- Relevant counter, allocation, page-backing, or topology evidence:
  Median instructions per element decrease from 43.004338 to 43.004325. Although the normalized difference is extremely small, it corresponds to approximately 14.35 instructions saved per repetition.

  Supplementary whole-process instruction counts decrease from 903,739,481 to 903,739,205. Dividing the difference by 20 repetitions gives approximately 13.8 instructions saved per repetition, independently supporting the scoped counter measurements.

  Median cycles per element decrease from 17.694105 to 17.679055 (0.09%), while IPC changes from 2.430433 to 2.432501.

  Cache references per element remain nearly identical at approximately 0.3766. Scoped cache misses per element increase from 0.054196 to 0.055862, while supplementary whole-process cache misses remain nearly unchanged at 1,055,821 and 1,055,197.

  The observed cache-counter differences do not provide consistent evidence of a systematic change in cache behavior. All scoped performance events report 100% running time.

- Explanation connecting the evidence to the result:
  The restrict qualifiers provide the compiler with a valid no-alias promise, allowing it to eliminate runtime alias checks and simplify the kernel entry and control-flow structure.

  However, the baseline already supports SIMD execution through runtime loop versioning. Because the supplied arrays are separately allocated, both versions execute equivalent vectorized loops under the tested conditions.

  The assembly predicts a reduction of 14 instructions per kernel invocation. This closely matches the measured reductions of approximately 14.35 instructions in the scoped measurements and 13.8 instructions in the supplementary whole-process measurements.

  Unlike an optimization that reduces work in every loop iteration, eliminating runtime alias checks removes a fixed amount of work per invocation. This overhead becomes negligible when amortized across 1,048,576 elements.

  Median runtime decreases from 12.369110 ms to 12.345468 ms, yielding an overall speedup of 1.001915x. The restricted version is faster in six of ten paired trials and slower in four.

  The mean paired runtime reduction is 0.001591 ms, with a 95% paired t confidence interval of [-0.022165, 0.025347] ms. The two-sided exact sign test yields p = 0.753906. Therefore, no statistically significant runtime improvement is established at alpha = 0.05.

  The compiler transformation is directly supported by diagnostics, disassembly, and instruction counts, even though its performance benefit is not statistically significant under the tested conditions.

- Alternative explanations or confounding factors:
  The measurement region includes array allocation, input initialization, kernel computation, checksum calculation, and cleanup. These unchanged operations may obscure the small benefit of eliminating runtime alias checks.

  The three float arrays occupy 12 MiB, exceeding the private L1 and L2 cache capacities but remaining slightly below the nominal 13.75 MiB shared L3 capacity of one socket. Actual cache residency is not guaranteed.

  Cache replacement behavior, memory allocation, and transient execution variability may contribute to the observed measurement variation. Their individual effects were not independently measured.

  Cache counters provide supporting evidence about memory behavior but do not directly measure pointer aliasing. The strongest evidence for the optimization comes from compiler diagnostics and disassembly.

- A condition under which the outcome could reverse, and how you would test it:
  For smaller arrays or workloads that repeatedly invoke short kernels, the fixed cost of runtime alias checks may represent a larger fraction of total execution time. Under these conditions, restrict may produce a measurable performance improvement.

  I would repeat the paired comparison across input sizes such as 4, 16, 64, 256, and 1024 elements. To better isolate alias-check overhead, I would allocate and initialize non-overlapping arrays outside the measured region and invoke the kernel repeatedly within it.

  I would compare execution time, instructions per invocation, and cycles per invocation while preserving identical inputs, compiler flags, and CPU placement. All test inputs must satisfy the no-alias contract.

- Relevance to your sorting implementation or selector:
  Sorting implementations frequently operate on key arrays, index arrays, temporary buffers, and output records. When these memory regions are guaranteed not to alias, restrict qualifiers may enable simpler generated code and remove runtime dependency checks.

  However, the benefit depends on whether the compiler can already optimize the baseline through runtime loop versioning and whether the eliminated checks constitute a meaningful fraction of execution cost.

  Restrict qualifiers should only be used when their assumptions are guaranteed by the implementation. Incorrect aliasing promises can introduce undefined behavior and invalidate correctness.


## Reproduction
- Exact build and run commands:
  - `make -B CXX=g++`
  - `bash run_experiments.sh`
  - `python3 analyze_results.py results/formal-20261128-224640 | tee results/formal-20261128-224640/summary.txt`
  - `grep -nE 'loop vectorized|versioned for vectorization|possible aliasing' results/formal-20261128-224640/diagnostics/{before,after}-vectorization.txt | tee results/formal-20261128-224640/diagnostics/vectorization-evidence.txt`
  - `cat results/formal-20261128-224640/assembly/before-kernel.txt`
  - `cat results/formal-20261128-224640/assembly/after-kernel.txt`
  - `cat results/formal-20261128-224640/assembly/kernel-diff.txt`

- Paths to raw results, assembly excerpts, and any modifications:
  - Raw experimental results: `results/formal-20261128-224640/`
  - Build logs: `results/formal-20261128-224640/build/build.txt`
  - Source comparison: `results/formal-20261128-224640/build/source-diff.txt`
  - Independent checksum reference: `results/formal-20261128-224640/correctness/reference.txt`
  - Initial correctness logs: `results/formal-20261128-224640/correctness/`
  - Element-wise validation source: `results/formal-20261128-224640/correctness/validate.cpp`
  - Element-wise validation results: `results/formal-20261128-224640/correctness/elementwise.txt`
  - Formal paired measurements: `results/formal-20261128-224640/paired/`
  - Full disassembly: `results/formal-20261128-224640/assembly/`
  - Baseline kernel: `results/formal-20261128-224640/assembly/before-kernel.txt`
  - Restricted kernel: `results/formal-20261128-224640/assembly/after-kernel.txt`
  - Kernel assembly comparison: `results/formal-20261128-224640/assembly/kernel-diff.txt`
  - Code sizes: `results/formal-20261128-224640/assembly/code-size.txt`
  - GCC vectorization diagnostics: `results/formal-20261128-224640/diagnostics/`
  - Vectorization evidence: `results/formal-20261128-224640/diagnostics/vectorization-evidence.txt`
  - Cache counter capability probe: `results/formal-20261128-224640/diagnostics/cache-probe.txt`
  - Statistical summary: `results/formal-20261128-224640/summary.txt`
  - Supplementary whole-process counters: `results/formal-20261128-224640/process/`
  - Environment validation: `../results/intel/cloudlab-check.txt`
  - Experiment automation: `run_experiments.sh`
  - Statistical analysis: `analyze_results.py`

- Source modifications and validation:
  - No modifications were made to the original C++ source files or Makefile.
  - A separate element-wise validation program was generated by the experiment script.
  - The original kernel functions were compiled under distinct symbol names for validation.
  - The validation executable and diagnostic builds were excluded from formal performance measurements.
  - All input arrays were separately allocated to satisfy the no-alias contract.

Performance events: `cycles:u`, `instructions:u`, `cache-references:u`, `cache-misses:u`.

Measurement scopes:
- Independent timing and scoped counters: `setup+kernel+cleanup`.
- Supplementary whole-process counters: complete program invocation.

Normalization denominator: n x repetitions = 1048576 x 20 = 20971520 elements per invocation.

Working set: three float arrays totaling 12 MiB.

CPU placement: logical CPU 0 (NUMA node 0).

Event running percentage: 100% reported for all scoped counter measurements.

Reproduction note: The measurement script creates a new timestamped results directory. Pass the newly generated directory to analyze_results.py and update the assembly and diagnostic inspection paths when reproducing the experiments.

