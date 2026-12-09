from statistics import mean, median, stdev
from math import sqrt, comb
from analyze_results import read_timing, RESULTS, TRIALS

before = []
after = []

for trial in range(1, TRIALS + 1):
    before.append(median(read_timing(
        RESULTS / f"before-timing-{trial}.txt"
    )))

    after.append(median(read_timing(
        RESULTS / f"after-timing-{trial}.txt"
    )))

# Positive difference means -O3 is faster.
diffs = [b - a for b, a in zip(before, after)]

n = len(diffs)
avg = mean(diffs)
sd = stdev(diffs)
se = sd / sqrt(n)

# Approximate 95% paired t confidence interval,
# with 9 degrees of freedom (10 paired trials).
critical = 2.262157

lower = avg - critical * se
upper = avg + critical * se

# Exact two-sided sign test (excluding ties).
wins = sum(d > 0 for d in diffs)
losses = sum(d < 0 for d in diffs)
m = wins + losses

p = min(1.0, 2 * sum(
    comb(m, k) for k in range(min(wins, losses) + 1)
) / 2**m) if m else 1.0

print("Paired timing differences (ms):")

for i, d in enumerate(diffs, 1):
    print(f"Trial {i:2}: {d:.6f}")

print(f"\nFaster trials: {wins}/{n}")
print(f"Mean time saved: {avg:.6f} ms")
print(f"SD of differences: {sd:.6f} ms")
print(f"95% confidence interval: [{lower:.6f}, {upper:.6f}] ms")
print(f"Sign test p-value: {p:.6f}")

if p < 0.05:
    print("Statistically significant at alpha=0.05.")
else:
    print("Not statistically significant at alpha=0.05.")
