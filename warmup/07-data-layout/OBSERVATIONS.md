# Warmup 7: Record and key layout

## Setup and prediction (complete before running)
- Names: Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: Intel Xeon Silver 4114 (Skylake-SP), Ubuntu 24.04, Linux kernel 6.8.0-149-generic, GCC 13.3.0. Both versions use identical compiler flags: `-O3 -std=c++20 -Wall -Wextra -g -pthread`.
- Input size, distribution, seed, run order, and relevant placement: Test four input sizes: 4096, 65536, 1048576, and 4194304 elements. Both versions generate identical pseudorandom uint32_t keys using the supplied random number generator, with the seed reset to 314159 before each repetition. Use five repetitions for correctness checking and 20 repetitions per measurement invocation, with 10 independent paired trials per input size. Alternate the before/after execution order and pin both versions to logical CPU 0 (NUMA node 0).
- Intended difference between the two versions: The baseline stores each 4-byte key in a 128-byte record containing a 124-byte payload, while the alternative stores keys in a contiguous uint32_t array. Both versions generate identical keys and compute the same sum. The alternative reduces the data footprint by a factor of 32.
- Predicted result and architectural reason: I expect the compact key representation to improve spatial locality, cache-line utilization, and memory-access efficiency. Its smaller working set may also allow more data to remain in faster cache levels. Contiguous keys may expose additional SIMD vectorization opportunities. I expect the relative performance benefit to depend on input size and cache capacity, although allocation, initialization, and cleanup are included in the measured region and may contribute substantially to the observed differences.


## Correctness and experimental scope
- What result should agree? How did you check it beyond a checksum where needed?
- Which setup, allocation, preparation, and cleanup work is included?
- Which variables did you hold constant?
- Capability checks and any unsupported features:

## Observations
| Configuration | Input | Repetitions | Median / units | Variation / definition | Correctness | Evidence file |
|---|---|---|---|---|---|---|
| Before | | | | | | |
| After | | | | | | |

## Evidence and interpretation
- Assembly changes or equivalence (identify the relevant loop/function):
- Relevant counter, allocation, page-backing, or topology evidence:
- Explanation connecting the evidence to the result:
- Alternative explanations or confounding factors:
- A condition under which the outcome could reverse, and how you would test it:
- Relevance to your sorting implementation or selector:

## Reproduction
- Exact build and run commands:
- Paths to raw results, assembly excerpts, and any modifications:

Perform the experiment on a CloudLab node with the required facilities.
Record the exact perf event names, measured region, normalization denominator,
and event running percentages with your observations.
