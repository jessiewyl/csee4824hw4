# Warmup 3: Branch probability hints

## Setup and prediction (complete before running)
- Names: Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: Intel Xeon Silver 4114 (Skylake-SP), Ubuntu 24.04, Linux kernel 6.8.0-149-generic, GCC 13.3.0. Both versions use identical compiler flags: `-O3 -std=c++20 -Wall -Wextra -g -pthread`.
- Input size, distribution, seed, run order, and relevant placement: 1,048,576 elements per input. Evaluate random and regular distributions using both accurate and inaccurate hints. Random inputs use the fixed seed 314159, reset before each repetition. The original generator produces values from 0 to 99, while the modified generator adds 90 to produce values from 90 to 189. Use 5 repetitions for correctness checking and 20 repetitions per measurement invocation, with 10 independent paired trials per comparison. Alternate execution order and pin both versions to logical CPU 0 (NUMA node 0).
- Intended difference between the two versions: The only difference within each paired comparison is the compiler probability hint `__builtin_expect(value < 95, 1)`. The follow-up experiment modifies both input generators identically to reverse the expected branch outcome frequency from approximately 95% true to 5% true.
- Predicted result and architectural reason: An accurate branch probability hint may improve code layout and instruction delivery, reducing execution time and CPU cycles. An inaccurate hint may cause less favorable code placement and degrade performance. However, the compiler may generate equivalent or branchless code, in which case the hint may have little effect. I do not expect the hint to directly modify hardware branch predictor behavior.

## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
  Both versions must produce identical checksums for the same workload. All 40 initial correctness checks passed. The expected checksums were 112729629 and 112926300 for the original random and regular inputs, and 1843340241 and 1843698000 for the modified random and regular inputs, respectively.

- Which setup, allocation, preparation, and cleanup work is included?
  The measured scope is `setup+kernel+cleanup`, including vector allocation, input generation, conditional summation, and vector deallocation. Program startup and result printing are outside the declared region.

- Which variables did you hold constant?
  Within each paired comparison, both versions use identical compiler flags, input size, input generation, random seed, repetition count, and CPU placement. All runs are pinned to logical CPU 0. The only intended difference is the compiler probability hint.

- Capability checks and any unsupported features:
  The supplied CloudLab smoke test previously passed. User-space hardware performance counters and scoped measurements are available through sudo perf. All measurement commands completed successfully. Counter running percentages will be verified during statistical analysis.


## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | Accurate, random | 10 x 20 | 4.778696 ms | Mean=4.771790; SD=0.016584; IQR=0.005496 ms | PASS (600/600) | summary.txt |
| After | Accurate, random | 10 x 20 | 4.708958 ms | Mean=4.705525; SD=0.012363; IQR=0.011758 ms | PASS (600/600) | summary.txt |
| Before | Accurate, regular | 10 x 20 | 2.811929 ms | Mean=2.812632; SD=0.002050; IQR=0.002098 ms | PASS (600/600) | summary.txt |
| After | Accurate, regular | 10 x 20 | 2.677769 ms | Mean=2.677720; SD=0.001995; IQR=0.002496 ms | PASS (600/600) | summary.txt |
| Before_wrong | Inaccurate, random | 10 x 20 | 4.857519 ms | Mean=4.858076; SD=0.003719; IQR=0.004577 ms | PASS (600/600) | summary.txt |
| After_wrong | Inaccurate, random | 10 x 20 | 5.580149 ms | Mean=5.574797; SD=0.020296; IQR=0.005807 ms | PASS (600/600) | summary.txt |
| Before_wrong | Inaccurate, regular | 10 x 20 | 3.035594 ms | Mean=3.035609; SD=0.005552; IQR=0.007593 ms | PASS (600/600) | summary.txt |
| After_wrong | Inaccurate, regular | 10 x 20 | 3.713327 ms | Mean=3.713253; SD=0.000542; IQR=0.000835 ms | PASS (600/600) | summary.txt |

All configurations use n=1048576. Timing statistics are calculated across 10 independent trial medians, each obtained from 20 repetitions without the perf helper. SD denotes sample standard deviation, and IQR denotes the interquartile range. All timing statistics are in milliseconds.

Each configuration passed 600 checksum checks across three measurement passes: independent timing, scoped cycles/instructions, and scoped branch counters. All 4,800 formal and 1,600 supplementary whole-process checksum checks passed.

Evidence directory: `results/formal-20261128-203707/`.


## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
  Both versions retain a data-dependent conditional branch in the summation loop. The baseline loop (0x2890–0x28a7) uses jbe at 0x2895 to skip two lea instructions that compute 13 * value. The hinted version (0x2890–0x28a5) replaces jbe with ja, directing the false outcome to an out-of-line block at 0x2a00 while allowing the expected true outcome to fall through directly to the summation instructions.
  The out-of-line block at 0x2a00–0x2a06 was further inspected in both hinted binaries. It contains two lea instructions computing 13 * value, followed by an unconditional jump (jmp 289b) back to the main loop. This directly confirms that every false outcome introduces one additional branch instruction relative to the baseline.

  The inaccurate-hint binaries retain the same respective summation-loop structures. The executable text size increases from 13,853 to 13,869 bytes in both comparisons. The hint therefore changes branch direction and code layout rather than eliminating the conditional branch.

- Relevant counter, allocation, page-backing, or topology evidence:
  With accurate hints, runtime decreases by 1.46% for random inputs and 4.77% for regular inputs. Cycles per element decrease by 1.33% and 4.68%, respectively, despite slightly higher instruction counts and branch miss rates.

  With inaccurate hints, runtime increases by 14.88% for random inputs and 22.33% for regular inputs. Cycles per element increase from 11.670695 to 13.344433 and from 7.323782 to 8.939449, respectively.

  Branches per element increase by approximately 0.05 with accurate hints and 0.95 with inaccurate hints. Instructions per element increase by approximately the same amounts. These increments closely match the frequency of the false outcome.

  Although the inaccurate hints reduce branch miss rates by approximately 24–25%, absolute branch misses per element decrease by only 1.11% and 0.24%. Supplementary whole-process counters exhibit the same overall trends. All scoped events report 100% running time.

- Explanation connecting the evidence to the result:
  The compiler probability hint changes the static arrangement of the summation loop without directly supplying predictions to the hardware branch predictor. When the hint is accurate, the frequently executed true outcome becomes a contiguous fall-through path, potentially improving instruction delivery and reducing control-flow overhead.

  When the hint is inaccurate, approximately 95% of elements follow the out-of-line path. The measured increases in branches and instructions per element are consistent with an additional jump executed for each false outcome. This less favorable control-flow arrangement increases cycle costs and reduces IPC.

  The lower branch miss rate under inaccurate hints is primarily explained by the increase in total executed branches rather than a substantial reduction in absolute mispredictions. Consequently, branch miss rate alone is insufficient to explain performance.

  The measured speedups are 1.014810x and 1.050102x for accurate random and regular inputs, respectively, compared with 0.870500x and 0.817486x for inaccurate random and regular inputs.

  All four comparisons are statistically significant under the tested conditions. The hinted version is faster in all 10 paired trials for each accurate workload and slower in all 10 paired trials for each inaccurate workload. Each comparison yields a two-sided exact sign-test p-value of 0.001953, remaining significant after Bonferroni correction.

- Alternative explanations or confounding factors:
  The measured region includes allocation, input generation, summation, and cleanup, so the measured speedups do not isolate the summation loop. Random input generation introduces additional instructions that may dilute the relative impact of changes to the summation loop. Instruction-cache behavior, branch throughput, and front-end stalls may also contribute, but their individual effects were not directly measured.

  The additional unconditional jump is directly confirmed by disassembly, and its expected execution frequency closely matches the measured increases in instructions and branches per element. However, its isolated contribution to execution time was not independently measured.

- A condition under which the outcome could reverse, and how you would test it:
  The follow-up experiments demonstrate a reversal when the expected true-outcome frequency decreases from approximately 95% to 5%. To identify the crossover point, I would vary the fraction of values below 95 across both regular and randomized orderings, while keeping input size, compiler flags, CPU placement, and repetition count constant. I would compare runtime, branch counts, absolute branch misses, and cycles per element at each frequency.

- Relevance to your sorting implementation or selector:
  Sorting algorithms frequently contain data-dependent comparisons whose outcome frequencies depend on input ordering and key distributions. Branch probability hints may improve performance when these frequencies are predictable, but inaccurate hints can introduce unfavorable control flow. Hints should therefore be used only when supported by representative workload measurements. Sorting comparisons should consider absolute branch misses, total branches, instruction counts, and cycles together rather than relying solely on branch miss rates.


## Reproduction
- Exact build and run commands:
  - `make -B CXX=g++`
  - `bash run_experiments.sh`
  - `python3 analyze_results.py results/formal-20261128-203707 | tee results/formal-20261128-203707/summary.txt`
  - `grep -n -B 2 -A 12 -E '^[[:space:]]*2a00:' results/formal-20261128-203707/assembly/{after,after_wrong}.txt | tee results/formal-20261128-203707/assembly/out-of-line-evidence.txt`

- Source modifications:
  - The original before.cpp and after.cpp files were preserved.
  - The script generates before_wrong.cpp and after_wrong.cpp by replacing the input generator in both versions with:
    `x[i] = (o.random ? lab::random() % 100 : i % 100) + 90;`
  - This changes the expected true-outcome frequency from approximately 95% to 5%.
  - The original probability hint remains unchanged.
  - All four executables use identical compiler flags: `-O3 -std=c++20 -Wall -Wextra -g -pthread`.

- Paths to raw results, assembly excerpts, and any modifications:
  - Raw experimental results: `results/formal-20261128-203707/`
  - Build logs and modified source copies: `results/formal-20261128-203707/build/`
  - Initial correctness logs: `results/formal-20261128-203707/correctness/`
  - Full disassembly: `results/formal-20261128-203707/assembly/`
  - Branch evidence: `results/formal-20261128-203707/assembly/branch-evidence.txt`
  - Out-of-line branch evidence: `results/formal-20261128-203707/assembly/out-of-line-evidence.txt`
  - Code sizes: `results/formal-20261128-203707/assembly/code-size.txt`
  - Statistical summary: `results/formal-20261128-203707/summary.txt`
  - Whole-process counters: `results/formal-20261128-203707/process/`
  - Experiment automation: `run_experiments.sh`
  - Statistical analysis: `analyze_results.py`

Performance events: `cycles:u`, `instructions:u`, `branches:u`, `branch-misses:u`.

Measurement scopes:
- Independent timing and scoped counters: `setup+kernel+cleanup`.
- Supplementary whole-process counters: complete program invocation.

Normalization denominator: n x repetitions = 1048576 x 20 = 20971520 elements per invocation.

CPU placement: logical CPU 0 (NUMA node 0).

Event running percentage: 100% reported for all scoped counter measurements.

Reproduction note: The experiment script creates a new timestamped results directory. Pass the newly generated directory to analyze_results.py when reproducing the experiments.

