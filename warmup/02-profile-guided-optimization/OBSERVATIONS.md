# Warmup 2: Profile-guided optimization

## Setup and prediction (complete before running)
- Names: Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: Intel Xeon Silver 4114 (Skylake-SP), Ubuntu 24.04, Linux kernel 6.8.0-149-generic, GCC 13.3.0. Common flags: `-O3 -std=c++20 -Wall -Wextra -g`. PGO training uses `-fprofile-generate=profiles`, and the final optimized build uses `-Werror=missing-profile -fprofile-use=profiles`.
- Input size, distribution, seed, run order, and relevant placement: PGO training uses 1,000,000 elements and 3 repetitions, separately for random and regular distributions. Evaluation uses 1,048,576 elements, with 5 repetitions for correctness checking and 20 repetitions per measurement invocation. Random inputs use the fixed seed 314159, reset before each repetition. Regular inputs use `i % 100`. Conduct 10 paired trials per training/evaluation comparison, alternate execution order, and pin all evaluation runs to logical CPU 0.
- Intended difference between the two versions: Both versions use identical source code and the same baseline optimization flags. The optimized version additionally uses runtime profile information to guide compiler optimization. Two PGO builds are trained separately on random and regular inputs.
- Predicted result and architectural reason: I expect PGO to potentially reduce execution time and instruction count through improved code layout and profile-guided compiler transformations. However, the improvement may be small because both distributions have approximately the same branch outcome frequencies and the baseline already uses -O3. Differences in input ordering may affect hardware branch prediction, while the compiler may also eliminate conditional branches through branchless transformations.

## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
  The baseline and both PGO-optimized binaries should produce identical results for the same input distribution. All 30 evaluation repetitions passed checksum verification. The expected checksums were 112729629 for random inputs and 112926300 for regular inputs. The original source files were verified to be identical using cmp. Individual output elements were not compared directly.
- Which setup, allocation, preparation, and cleanup work is included?
  The measured scope is `setup+kernel+cleanup`, including vector allocation, input generation, conditional summation, and vector deallocation. PGO training, executable startup, and result printing are excluded from the declared region.
- Which variables did you hold constant?
  The CPU, compiler, baseline optimization flags, source code, evaluation input size, random seed, repetition count, and evaluation CPU placement were held constant within each comparison. All evaluation runs were pinned to logical CPU 0. The experimental variables were PGO training distribution and evaluation distribution.
- Capability checks and any unsupported features:
  Both profile-use builds completed successfully with `-Werror=missing-profile`, with no missing-profile errors. The supplied CloudLab smoke test previously passed. Hardware performance counters and scoped measurements are supported through sudo perf. No unsupported events have been identified in the selected event sets.


## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | Random (random-trained comparison) | 10 x 20 | 4.7813 ms | Mean=4.7805; SD=0.0225; IQR=0.0060 ms | PASS (600/600) | summary.txt |
| After (random-trained) | Random | 10 x 20 | 4.5638 ms | Mean=4.5608; SD=0.0142; IQR=0.0026 ms | PASS (600/600) | summary.txt |
| Before | Regular (random-trained comparison) | 10 x 20 | 2.8134 ms | Mean=2.8146; SD=0.0043; IQR=0.0019 ms | PASS (600/600) | summary.txt |
| After (random-trained) | Regular | 10 x 20 | 11.5262 ms | Mean=11.5272; SD=0.0223; IQR=0.0342 ms | PASS (600/600) | summary.txt |
| Before | Random (regular-trained comparison) | 10 x 20 | 4.7797 ms | Mean=4.7808; SD=0.0035; IQR=0.0044 ms | PASS (600/600) | summary.txt |
| After (regular-trained) | Random | 10 x 20 | 12.9257 ms | Mean=12.9286; SD=0.0093; IQR=0.0109 ms | PASS (600/600) | summary.txt |
| Before | Regular (regular-trained comparison) | 10 x 20 | 2.8159 ms | Mean=2.8167; SD=0.0055; IQR=0.0052 ms | PASS (600/600) | summary.txt |
| After (regular-trained) | Regular | 10 x 20 | 2.5847 ms | Mean=2.5845; SD=0.0027; IQR=0.0024 ms | PASS (600/600) | summary.txt |

All evaluation runs use n=1048576. Timing statistics are calculated across 10 independent trial medians, each obtained from 20 repetitions without the perf helper. All timing statistics are expressed in milliseconds. SD denotes sample standard deviation, and IQR denotes the interquartile range.

Each configuration passed 600 checksum checks across three measurement passes: independent timing, scoped cycles/instructions, and scoped branch counters. All 4,800 formal and 1,200 supplementary whole-process checksum checks passed.

Evidence directory: `results/formal-20261128-185003/`.

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
  The baseline binary contains no detected div or idiv instructions. Both PGO binaries contain cold code paths with 64-bit unsigned division instructions for input generation. In after_random, the regular input generation loop is placed in main.cold (0x24e7–0x24fb), where div rsi at 0x24ec computes i % 100. In after_regular, the random input generation loop is placed in main.cold (0x251a–0x2553), where div rdi at 0x2545 computes the random value modulo 100. The executable text size decreases from 13,853 bytes to 13,368 bytes and 13,294 bytes for the random-trained and regular-trained binaries, respectively.
- Relevant counter, allocation, page-backing, or topology evidence:
  With matching training and evaluation distributions, instruction counts remain nearly unchanged, while cycles per element decrease by 4.17% and 8.01%. IPC increases by 4.35% and 8.71%, respectively.
  With random training and regular evaluation, instructions per element decrease from 23.1011 to 14.1013, but cycles per element increase from 6.8227 to 27.5077, reducing IPC from 3.3859 to 0.5126.
  With regular training and random evaluation, instructions per element decrease from 34.1009 to 25.1010, but cycles per element increase from 11.4561 to 30.8341, reducing IPC from 2.9767 to 0.8141.
  Branches per element remain nearly unchanged at 3.0004, and branch miss rates decrease slightly in all four comparisons. Supplementary whole-process measurements reproduce the same overall counter trends.
- Explanation connecting the evidence to the result:
  PGO improves performance when the training distribution matches the evaluation distribution, achieving speedups of 1.0477x for random inputs and 1.0895x for regular inputs. The nearly unchanged instruction counts suggest that these improvements arise from execution efficiency rather than substantial elimination of instructions.
  Under distribution mismatch, however, speedups fall to 0.2441x and 0.3698x. The disassembly reveals that PGO places previously unexecuted input generation paths in main.cold and uses hardware division to compute modulo operations. Although this produces compact instruction sequences, integer division can have substantially higher latency and lower throughput than strength-reduced arithmetic sequences.
  The combination of fewer instructions, substantially more cycles, and lower IPC strongly supports expensive cold-path execution as a major explanation for the regressions. The nearly unchanged branch counts and slightly lower branch miss rates do not support branch misprediction as the primary cause.
  All four comparisons were statistically significant. Each matched-distribution configuration was faster in all 10 paired trials, while each mismatched configuration was slower in all 10 trials. The two-sided exact sign test yielded p = 0.001953 for every comparison, remaining significant after Bonferroni correction.
- Alternative explanations or confounding factors:
  The measured region includes vector allocation, input generation, conditional summation, and cleanup. Consequently, the observed performance differences cannot be attributed exclusively to the summation kernel. Code layout, instruction scheduling, cache behavior, and processor frequency may also contribute. Although the disassembly strongly implicates hardware division in the cold paths, its isolated contribution was not directly measured.
- A condition under which the outcome could reverse, and how you would test it:
  The experiments demonstrate that changing the evaluation distribution can reverse the benefit of PGO. A more representative training profile containing both random and regular inputs may reduce this regression. I would train an additional PGO binary using a mixed workload before profile-use compilation, then evaluate both distributions using the same paired measurement procedure. I would also inspect whether hardware division remains in either input generation path.
- Relevance to your sorting implementation or selector:
  Sorting performance depends on input characteristics, and PGO trained on a narrow workload may optimize common paths at the expense of less frequently observed paths. Representative training workloads should include different input sizes, distributions, duplicate rates, and existing ordering. Both in-distribution and out-of-distribution workloads should be evaluated before adopting a profile-guided sorting implementation. This experiment also demonstrates why a sorting selector should consider workload characteristics rather than assume that a single optimized implementation performs best across all inputs.


## Reproduction
- Exact build and run commands:
  - `bash build_and_validate.sh`
  - `bash run_experiments.sh`
  - `python3 analyze_results.py results/formal-20261128-185003 | tee results/formal-20261128-185003/summary.txt`
  - `grep -n -B 15 -A 15 -E '\b(div|idiv)\b' results/assembly/before.txt results/assembly/after_random.txt results/assembly/after_regular.txt`
- Build and training procedure:
  - Baseline: `make CXX=g++`
  - Random-trained PGO: `make pgo CXX=g++ TRAIN_DISTRIBUTION=random`
  - Preserve the final profile-use binary as `after_random`.
  - Regular-trained PGO: `make pgo CXX=g++ TRAIN_DISTRIBUTION=regular`
  - Preserve the final profile-use binary as `after_regular`.
  - Each training run uses n=1000000 and 3 repetitions.
  - Only the baseline and final profile-use binaries are evaluated.
- Paths to raw results, assembly excerpts, and any modifications:
  - Build and PGO diagnostics: `results/build/`
  - Initial correctness logs: `results/correctness/`
  - Disassembly and code sizes: `results/assembly/`
  - Raw formal measurements: `results/formal-20261128-185003/`
  - Statistical summary: `results/formal-20261128-185003/summary.txt`
  - Supplementary whole-process counters: `results/formal-20261128-185003/process/`
  - Environment validation: `../results/intel/cloudlab-check.txt`
  - Automation scripts: `build_and_validate.sh`, `run_experiments.sh`, and `analyze_results.py`
  - No modifications were made to the original C++ source files or Makefile.
Performance events: `cycles:u`, `instructions:u`, `branches:u`, `branch-misses:u`.
Measurement scopes:
- Independent timing and scoped counters: `setup+kernel+cleanup`.
- Supplementary whole-process counters: complete executable invocation.

Normalization denominator: n x repetitions = 1048576 x 20 = 20971520 elements per invocation.

CPU placement: logical CPU 0 (NUMA node 0).

Reproduction note: The measurement script creates a new timestamped results directory. Pass that directory to analyze_results.py when reproducing the experiment.

Event running percentage: 100% for all scoped counter measurements.

Division instruction evidence: `results/assembly/division-evidence.txt`.
