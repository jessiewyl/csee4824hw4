# Warmup 7: Record and key layout

## Setup and prediction (complete before running)
- Names: Rebecca Yao
- CPU model / microarchitecture, operating system, compiler and exact flags: Intel Xeon Silver 4114 (Skylake-SP), Ubuntu 24.04, Linux kernel 6.8.0-149-generic, GCC 13.3.0. Both versions use identical compiler flags: `-O3 -std=c++20 -Wall -Wextra -g -pthread`.
- Input size, distribution, seed, run order, and relevant placement: Test four input sizes: 4096, 65536, 1048576, and 4194304 elements. Both versions generate identical pseudorandom uint32_t keys using the supplied random number generator, with the seed reset to 314159 before each repetition. Use five repetitions for correctness checking and 20 repetitions per measurement invocation, with 10 independent paired trials per input size. Alternate the before/after execution order and pin both versions to logical CPU 0 (NUMA node 0).
- Intended difference between the two versions: The baseline stores each 4-byte key in a 128-byte record containing a 124-byte payload, while the alternative stores keys in a contiguous uint32_t array. Both versions generate identical keys and compute the same sum. The alternative reduces the data footprint by a factor of 32.
- Predicted result and architectural reason: I expect the compact key representation to improve spatial locality, cache-line utilization, and memory-access efficiency. Its smaller working set may also allow more data to remain in faster cache levels. Contiguous keys may expose additional SIMD vectorization opportunities. I expect the relative performance benefit to depend on input size and cache capacity, although allocation, initialization, and cleanup are included in the measured region and may contribute substantially to the observed differences.


## Correctness and experimental scope

- Both versions compute the same uint64_t sum over an identical sequence of pseudorandom uint32_t keys. An independent Python implementation of the supplied random number generator was used to calculate reference sums for all four input sizes. Both versions matched these references in all five dedicated correctness repetitions and throughout the formal measurements. Since the intended output is a scalar sum rather than a sorted sequence, this directly checks the required result.
- The measured region is `setup+kernel+cleanup`. It includes vector allocation, initialization, random key generation, summation, and vector destruction/deallocation. Argument parsing, resetting the random seed, and printing the result are outside the wall-clock measured region.
- Input size, key sequence, random seed, compiler, compiler flags, repetition count, CPU affinity, and measurement procedure were held constant. Execution order was alternated across paired trials.
- All four requested performance counter events were supported. The preliminary cache-event capability probe succeeded. Every event in the formal scoped measurements reported a 100% running percentage.

## Observations

Runtime is reported as the median of ten per-trial medians, with each trial containing 20 repetitions. Variation is the interquartile range (IQR) across the ten per-trial medians. All runtime values are in milliseconds per repetition.

| Configuration | Input | Repetitions | Median (ms) | IQR (ms) | Correctness | Evidence file |
|---|---:|---|---:|---:|---|---|
| Before | 4096 | 10 x 20 | 0.029084 | 0.000929 | PASS | n-4096/before-*-timing.txt |
| After | 4096 | 10 x 20 | 0.007424 | 0.000001 | PASS | n-4096/after-*-timing.txt |
| Before | 65536 | 10 x 20 | 1.100507 | 0.004753 | PASS | n-65536/before-*-timing.txt |
| After | 65536 | 10 x 20 | 0.118701 | 0.000011 | PASS | n-65536/after-*-timing.txt |
| Before | 1048576 | 10 x 20 | 134.398482 | 0.152025 | PASS | n-1048576/before-*-timing.txt |
| After | 1048576 | 10 x 20 | 2.015466 | 0.001214 | PASS | n-1048576/after-*-timing.txt |
| Before | 4194304 | 10 x 20 | 545.754294 | 0.535767 | PASS | n-4194304/before-*-timing.txt |
| After | 4194304 | 10 x 20 | 9.153755 | 0.031192 | PASS | n-4194304/after-*-timing.txt |

All evidence paths in the tables are relative to
`results/formal-20261128-225653/`.

### Paired performance comparison

| Input size | Speedup (ratio of medians) | Median paired speedup | Paired speedup range | After faster | Sign-test p-value |
|---:|---:|---:|---|---|---:|
| 4096 | 3.917 | 3.916 | 3.872-7.421 | 10/10 | 0.001953 |
| 65536 | 9.271 | 9.271 | 7.393-9.325 | 10/10 | 0.001953 |
| 1048576 | 66.684 | 66.690 | 66.308-66.797 | 10/10 | 0.001953 |
| 4194304 | 59.621 | 59.660 | 59.480-59.860 | 10/10 | 0.001953 |

A two-sided exact paired sign test was applied separately at each input size. The ten paired trials, rather than the individual repetitions within each invocation, were treated as the statistical observations. Under the sign-test independence assumption, the improvement is statistically significant at every tested size (p < 0.05).

### Scoped hardware counters

The exact events were collected in two separate passes:

- `{cycles:u,instructions:u}`
- `cache-references:u,cache-misses:u`

Each counter pass covers 20 repetitions of the `setup+kernel+cleanup` region. The normalization denominator is `n * 20`. IPC is instructions divided by cycles. Cache miss rate is cache misses divided by cache references. Reported values are medians of the ten trial-level measurements. All events reported 100% running time.

| Input | Version | Cycles/key | Instructions/key | IPC | Cache misses/key | Cache miss rate (%) |
|---:|---|---:|---:|---:|---:|---:|
| 4096 | Before | 21.205658 | 42.267395 | 1.993253 | 0.000537 | 0.296607 |
| 4096 | After | 5.380957 | 18.518939 | 3.441784 | 0.000092 | 2.396648 |
| 65536 | Before | 44.422301 | 42.019661 | 0.945916 | 0.126854 | 2.974337 |
| 65536 | After | 4.705708 | 18.267424 | 3.881972 | 0.000018 | 0.486452 |
| 1048576 | Before | 87.430836 | 42.032342 | 0.480750 | 2.735213 | 91.030394 |
| 1048576 | After | 4.912373 | 18.251182 | 3.715350 | 0.000431 | 0.343899 |
| 4194304 | Before | 89.553713 | 42.031559 | 0.469345 | 2.953439 | 97.676321 |
| 4194304 | After | 5.539768 | 18.250371 | 3.294429 | 0.031703 | 25.255117 |

## Evidence and interpretation

### Assembly changes or equivalence

The relevant summation loops are at line 9 of before.cpp and after.cpp.

In `assembly/before-main.txt`, the scalar summation loop at addresses 0x28f8-0x2907 loads one 32-bit key, adds it to a 64-bit accumulator, and advances the pointer by 128 bytes:

    mov edx, DWORD PTR [rcx]
    add rbx, rdx
    mov rdx, rcx
    sub rcx, 0xffffffffffffff80
    cmp rax, rdx
    jne 28f8

The compiler diagnostics confirm that the baseline summation loop was not vectorized.

In `assembly/after-main.txt`, the summation loop at addresses 0x28e0-0x2900 uses 128-bit SIMD instructions:

    movdqu xmm0, XMMWORD PTR [r8]
    add r8, 0x10
    movdqa xmm3, xmm0
    punpckldq xmm0, xmm2
    punpckhdq xmm3, xmm2
    paddq xmm0, xmm3
    paddq xmm1, xmm0

Four contiguous 32-bit keys are loaded per iteration, widened to 64-bit values, and accumulated using packed integer additions. GCC reports that the loop at after.cpp:9:25 was vectorized using 16-byte vectors.

The baseline also contains SIMD loads and stores during record initialization, but these instructions do not represent vectorization of its summation loop.

### Relevant counter, allocation, and topology evidence

The Intel Xeon Silver 4114 has 32 KiB of L1 data cache and 1 MiB of L2 cache per core, 13.75 MiB of shared L3 cache per socket, and 64-byte cache lines.

| Input size | Before footprint | After footprint |
|---:|---:|---:|
| 4096 | 512 KiB | 16 KiB |
| 65536 | 8 MiB | 256 KiB |
| 1048576 | 128 MiB | 4 MiB |
| 4194304 | 512 MiB | 16 MiB |

The compact representation reduces the array footprint by 32x. During a key-only traversal, the baseline obtains four useful key bytes from each cache line containing a key, whereas a contiguous key array can supply sixteen keys per 64-byte cache line.

These are theoretical layout properties rather than direct measurements of memory traffic.

At n = 1048576, the baseline experiences 2.735213 cache misses per key across the measured region, compared with 0.000431 for the compact representation. Its IPC is also much lower (0.481 versus 3.715).

The profiling results provide additional evidence that initialization contributes to the performance difference. The baseline profile attributes approximately 34.46% of sampled cycles to the record vector construction and initialization call chain. The corresponding share is approximately 6.36% in the compact version, where random key generation accounts for approximately 58.44%.

### Explanation connecting the evidence to the result

The results support the original prediction. The compact layout improves spatial locality and reduces the amount of memory that must be allocated, initialized, and accessed. It also enables SIMD vectorization of the summation loop.

The speedup increases from 3.92x at n = 4096 to 66.68x at n = 1048576. At the latter size, the 128 MiB baseline footprint substantially exceeds the socket's L3 capacity, whereas the compact 4 MiB array can fit within L3. This is consistent with the sharp increase in baseline cache misses and cycles per key.

At n = 4194304, the compact array itself exceeds the L3 capacity. Its cache miss rate increases from 0.34% to 25.26%, and the speedup declines to 59.62x. This behavior is consistent with increasing memory-system pressure as the working set grows.

### Alternative explanations or confounding factors

The experiment does not isolate traversal cost. The baseline initializes and releases a much larger allocation, including payload storage that is not used by the summation. Page faults, allocator behavior, page reuse, hardware prefetching, and memory bandwidth may also contribute to the observed differences.

The scoped counters count user-mode events, whereas wall-clock runtime includes time spent waiting for operating-system services. Generic cache events also do not identify every individual cache level or directly measure DRAM traffic.

The sampling profiles have unequal sample counts (approximately 5000 for Before and 109 for After), so their percentages are indicative rather than precise estimates of the contribution of each operation.

Consequently, the measured speedups cannot be attributed exclusively to improved cache locality or SIMD vectorization.

### A condition under which the outcome could reverse

The advantage could decrease or reverse if the workload requires frequent access to each key's associated payload. Separating keys from records may then require additional indirection, payload accesses, or a final gather operation.

I would compare full-record processing against compact key/index processing while varying payload width and the fraction of operations that access the payload. I would include the cost of reconstructing the full records. A separate experiment with preallocated, initialized arrays and a scan-only measured region would also help distinguish traversal benefits from allocation and initialization costs.

### Relevance to our sorting implementation or selector

This experiment shows that sorting performance depends on data representation and working-set size, not just algorithmic complexity or element count.

Moving full records can increase cache pressure and memory traffic compared with processing compact keys or indices. This motivates including data type, record width, and input size in the SISS feature representation.

However, Warmup 7 performs a key summation rather than a complete sort. It therefore does not establish that indirect sorting is faster when full payload preservation, stability, and output reconstruction are required. These costs must be considered in a separate sorting experiment.

## Reproduction

Run from `warmup/07-data-layout/` on the CloudLab Intel node.

The complete formal experiment is reproduced by:

    bash run_experiments.sh

The script builds both variants using:

    make -B CXX=g++

The recorded compiler commands are:

    g++ -O3 -std=c++20 -Wall -Wextra -g -pthread before.cpp -o before
    g++ -O3 -std=c++20 -Wall -Wextra -g -pthread after.cpp -o after

Representative timing and scoped counter commands for one configuration are:

    taskset -c 0 ./before --n 1048576 --repeats 20

    PERF_EVENTS='{cycles:u,instructions:u}' PERF_OUTPUT=before-cycles.csv taskset -c 0 ../perf-region.sh ./before --n 1048576 --repeats 20

    PERF_EVENTS='cache-references:u,cache-misses:u' PERF_OUTPUT=before-cache.csv taskset -c 0 ../perf-region.sh ./before --n 1048576 --repeats 20

The experiment script repeats these measurements for both variants, all four sizes, and ten paired trials, alternating execution order. It also runs independent correctness checks, supplementary whole-process counters, assembly inspection, compiler vectorization diagnostics, and sampling-based profiling.

Analyze the saved formal results using:

    python3 analyze_results.py

### Evidence paths

All original measurement evidence is stored in
`results/formal-20261128-225653/`.

- `n-*/`: raw timing output, scoped counter CSVs, and logs.
- `correctness/`: dedicated correctness runs and independent reference sums.
- `assembly/`: disassembly, main-function excerpts, and code-size comparison.
- `diagnostics/`: cache topology, footprint calculations, capability checks, and vectorization diagnostics.
- `build/`: recorded compiler commands and source differences.
- `process/`: supplementary whole-process counter measurements.
- `profiling/`: sampling reports and annotated assembly.
- `trial_summary.csv`: normalized statistics for all 80 trial configurations.
- `summary.csv`: median runtime, IQR, and counter summaries.
- `comparison.csv`: paired speedups and statistical tests.

No additional changes to the two sorting-layout demonstration programs were required for this analysis.
