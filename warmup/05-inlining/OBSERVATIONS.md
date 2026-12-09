# Warmup 5: Inlining

## Setup and prediction (complete before running)
- Names: Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: Intel Xeon Silver 4114 (Skylake-SP), Ubuntu 24.04, Linux kernel 6.8.0-149-generic, GCC 13.3.0. Both versions use identical compiler flags: `-O3 -std=c++20 -Wall -Wextra -g -pthread`.
- Input size, distribution, seed, run order, and relevant placement: The workload consists of 1,048,576 iterations of a deterministic uint64_t recurrence, initialized with x=9. No random input or seed is required by the computation. Use 5 repetitions for correctness checking and 20 repetitions per measurement invocation, with 10 independent paired trials. Alternate the before/after execution order and pin both versions to logical CPU 0 (NUMA node 0).
- Intended difference between the two versions: The baseline uses the noinline attribute to prevent function inlining, while the alternative uses always_inline to force the step function to be inlined. The arithmetic, input, compiler flags, and loop structure remain identical at the source level.
- Predicted result and architectural reason: I expect the inlined version to execute fewer instructions and branches by eliminating repeated function calls and returns. Inlining may also improve register allocation and instruction scheduling across the original function boundary. However, the loop-carried dependency in x remains, potentially limiting instruction-level parallelism. Excessive inlining may also increase code size and instruction-cache pressure.

## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
  Both versions must produce the same final uint64_t value after 1,048,576 recurrence iterations. An independent Python implementation reproduces unsigned 64-bit wraparound arithmetic and produces the expected checksum of 9685146607212714244. All 10 initial correctness checks passed.

- Which setup, allocation, preparation, and cleanup work is included?
  The declared measurement scope is `setup+kernel+cleanup`. The workload primarily consists of scalar initialization and recurrence computation, without large array allocations or input generation.

- Which variables did you hold constant?
  Both versions use identical compiler flags, initial values, arithmetic operations, iteration counts, repetition counts, and CPU placement. All measurements are pinned to logical CPU 0. The intended difference is whether the step function is inlined.

- Capability checks and any unsupported features:
  The supplied CloudLab smoke test previously passed. Hardware performance counters and scoped measurements are available through sudo perf. All measurement commands completed successfully. Counter validity and running percentages will be verified during statistical analysis.


## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before (noinline) | n=1048576, x=9 | 10 x 20 | 5.894121 ms | Mean=5.894507; SD=0.001618; IQR=0.002165 ms | PASS (600/600) | results/formal-20261128-223837/summary.txt |
| After (always_inline) | n=1048576, x=9 | 10 x 20 | 1.371866 ms | Mean=1.383418; SD=0.037377; IQR=0.002389 ms | PASS (600/600) | results/formal-20261128-223837/summary.txt |

Timing statistics are calculated across 10 independent trial medians, each obtained from 20 repetitions without the perf helper. SD denotes sample standard deviation, and IQR denotes the interquartile range. All timing statistics are expressed in milliseconds.

Each configuration passed 600 checksum checks across three measurement passes: independent timing, scoped cycles/instructions, and scoped branch counters. All 10 initial, 1,200 formal, and 400 supplementary whole-process checksum checks passed.

The expected checksum was 9685146607212714244, independently calculated using Python with unsigned 64-bit wraparound arithmetic.

Evidence directory: `results/formal-20261128-223837/`.


## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
  The baseline main loop (0x2798–0x27aa) contains six instructions, including a call to step(unsigned long) at 0x279f. The separate step function (0x2b70–0x2b85) contains seven instructions, including endbr64 and ret.

  The compiler implements multiplication by 33 through a left shift by five bits followed by addition. The remaining arithmetic consists of a right shift by seven bits and an XOR operation.

  The inlined loop (0x2798–0x27b0) contains eight instructions and incorporates the arithmetic directly into main. It eliminates the function call, return, separate function entry, and argument and return-value transfer instructions. Symbol inspection identifies a separate step function in the baseline but not in the inlined executable.

  The executable text size decreases from 13,209 to 13,165 bytes, indicating that inlining does not necessarily increase static code size.

- Relevant counter, allocation, page-backing, or topology evidence:
  Median instructions per iteration decrease from 13.000571 to 8.000566 (38.46%), while branches per iteration decrease from 3.000170 to 1.000165 (66.66%).

  Cycles per iteration decrease from 14.006271 to 3.256624 (76.75%), and IPC increases from 0.928197 to 2.456707 (164.68%).

  Branch misses per iteration remain approximately 0.000025 in both configurations. Although the branch miss rate increases from 0.000832% to 0.002477%, the absolute misprediction count per iteration remains nearly unchanged.

  Supplementary whole-process measurements reproduce the same overall counter trends. All scoped performance events report 100% running time.

- Explanation connecting the evidence to the result:
  The baseline executes six instructions in the main loop and seven instructions in the called function, yielding 13 instructions per iteration. The inlined version executes eight instructions per iteration. The predicted reduction of five instructions closely matches the measured reduction of 5.000005 instructions per iteration.

  The baseline executes three control-flow instructions per iteration: call, ret, and the loop-control jump. The inlined version retains only the loop-control jump. The predicted reduction of two branches closely matches the measured reduction of 2.000004 branches per iteration.

  Inlining reduces both the dynamic instruction count and the cycle cost per instruction. The combination of fewer instructions and substantially higher IPC explains the observed reduction in cycles. Removing the function boundary also allows the compiler to organize the recurrence computation directly within the main loop, although the original loop-carried dependency remains.

  The increased branch miss rate primarily results from the reduction in executed branches rather than an increase in absolute mispredictions.

  Median execution time decreases from 5.894121 ms to 1.371866 ms, yielding a speedup of 4.296427x. The inlined version is faster in all 10 paired trials. The mean paired runtime reduction is 4.511089 ms, with a 95% confidence interval of [4.484640, 4.537537] ms. The two-sided exact sign test yields p = 0.001953, supporting a statistically significant improvement at alpha = 0.05 under the tested conditions.

- Alternative explanations or confounding factors:
  Although instruction and branch reductions are directly supported by disassembly, the individual cycle costs of function calls, returns, register transfers, instruction delivery, and scheduling were not independently measured.

  The recurrence contains a loop-carried data dependency that remains after inlining. Consequently, the measured improvement should not be interpreted as elimination of the underlying arithmetic dependency.

  The inlined timing measurements exhibit a larger standard deviation despite a relatively small IQR, suggesting that some trial medians may have been affected by transient execution variability. Nevertheless, the paired comparisons consistently favor the inlined version.

  The experiment uses a small function with a single hot call site. The results may not generalize to larger functions or workloads with substantial instruction-cache pressure.

- A condition under which the outcome could reverse, and how you would test it:
  Inlining a substantially larger function at multiple call sites could increase executable code size and instruction-cache pressure enough to outweigh the reduction in function-call overhead.

  I would construct a workload with multiple call sites and vary the size of the function body while preserving equivalent computation between the inlined and non-inlined versions. I would compare execution time, instructions, cycles, executable text size, and supported instruction-cache performance events.

- Relevance to your sorting implementation or selector:
  Sorting algorithms frequently invoke small comparison functions, key extractors, and helper routines within hot loops. Inlining these functions may reduce repeated call and return overhead and expose additional compiler optimization opportunities.

  However, aggressive inlining of large sorting routines may increase instruction-cache pressure. Inlining decisions should therefore consider function size, invocation frequency, generated assembly, and measured performance rather than assuming that all function calls should be eliminated.


## Reproduction
- Exact build and run commands:
  - `make -B CXX=g++`
  - `bash run_experiments.sh`
  - `python3 analyze_results.py results/formal-20261128-223837 | tee results/formal-20261128-223837/summary.txt`
  - `grep -n -E '\bstep\b' results/formal-20261128-223837/assembly/{before,after}-symbols.txt | tee results/formal-20261128-223837/assembly/symbol-evidence.txt`
  - `grep -n -B 10 -A 15 -E '\bcall\b.*step' results/formal-20261128-223837/assembly/{before,after}-main.txt | tee results/formal-20261128-223837/assembly/call-evidence.txt`
  - `grep -n -A 15 -E '^[[:xdigit:]]+ <step\(' results/formal-20261128-223837/assembly/before.txt | tee results/formal-20261128-223837/assembly/step-evidence.txt`
  - `grep -n -B 10 -A 12 -E '\bshr\b.*0x7\b' results/formal-20261128-223837/assembly/after-main.txt | tee results/formal-20261128-223837/assembly/inline-evidence.txt`

- Paths to raw results, assembly excerpts, and any modifications:
  - Raw experimental results: `results/formal-20261128-223837/`
  - Build logs: `results/formal-20261128-223837/build/build.txt`
  - Source comparison: `results/formal-20261128-223837/build/source-diff.txt`
  - Independent reference: `results/formal-20261128-223837/correctness/reference.txt`
  - Initial correctness logs: `results/formal-20261128-223837/correctness/`
  - Formal paired measurements: `results/formal-20261128-223837/paired/`
  - Full disassembly: `results/formal-20261128-223837/assembly/`
  - Function symbol evidence: `results/formal-20261128-223837/assembly/symbol-evidence.txt`
  - Function call evidence: `results/formal-20261128-223837/assembly/call-evidence.txt`
  - Separate function assembly: `results/formal-20261128-223837/assembly/step-evidence.txt`
  - Inlined loop assembly: `results/formal-20261128-223837/assembly/inline-evidence.txt`
  - Assembly comparison: `results/formal-20261128-223837/assembly/main-diff.txt`
  - Code sizes: `results/formal-20261128-223837/assembly/code-size.txt`
  - Statistical summary: `results/formal-20261128-223837/summary.txt`
  - Supplementary whole-process counters: `results/formal-20261128-223837/process/`
  - Environment validation: `../results/intel/cloudlab-check.txt`
  - Experiment automation: `run_experiments.sh`
  - Statistical analysis: `analyze_results.py`
  - No modifications were made to the original C++ source files or Makefile.

Performance events: `cycles:u`, `instructions:u`, `branches:u`, `branch-misses:u`.

Measurement scopes:
- Independent timing and scoped counters: `setup+kernel+cleanup`.
- Supplementary whole-process counters: complete program invocation.

Normalization denominator: n x repetitions = 1048576 x 20 = 20971520 recurrence iterations per invocation.

CPU placement: logical CPU 0 (NUMA node 0).

Event running percentage: 100% reported for all scoped counter measurements.

Reproduction note: The measurement script creates a new timestamped results directory. Pass the newly generated directory to analyze_results.py and update the assembly inspection paths when reproducing the experiments.

