import re
import math
import statistics as st
from pathlib import Path
import pandas as pd

R = Path("results/formal-20261128-225653")

sizes = [4096, 65536, 1048576, 4194304]
variants = ["before", "after"]
repeats = 20
trials = 10

expected = dict(
    map(int, line.split())
    for line in (R / "correctness/reference.txt").read_text().splitlines()
    if line.strip()
)

events = [
    "cycles:u",
    "instructions:u",
    "cache-references:u",
    "cache-misses:u"
]

def read_timing(path, n, count):
    text = path.read_text()

    rows = re.findall(
        r"scope=(\S+) rep=(\d+) n=(\d+) ns=(\d+) checksum=(\d+)",
        text
    )

    assert len(rows) == count, path

    assert sorted(int(row[1]) for row in rows) == list(range(count))

    times = []

    for scope, rep, size, ns, checksum in rows:
        assert scope == "setup+kernel+cleanup", path
        assert int(size) == n, path
        assert int(checksum) == expected[n], path
        times.append(int(ns))

    return times

def read_counters(path):
    counts = {}
    running = {}

    for line in path.read_text().splitlines():
        if line.startswith("#"):
            continue

        fields = line.split(";")

        if len(fields) < 5:
            continue

        event = fields[2].strip()

        if event not in events:
            continue

        assert event not in counts, path

        counts[event] = float(fields[0])
        running[event] = float(fields[4])

    return counts, running

rows = []

for n in sizes:
    for variant in variants:

        read_timing(
            R / f"correctness/{variant}-{n}.txt",
            n, 5
        )

        for trial in range(1, trials + 1):

            prefix = R / f"n-{n}/{variant}-{trial}"

            times = read_timing(
                Path(f"{prefix}-timing.txt"),
                n, repeats
            )

            counts = {}
            running = {}

            for group in ["cycles", "cache"]:
                c, r = read_counters(
                    Path(f"{prefix}-{group}.csv")
                )

                counts.update(c)
                running.update(r)

                read_timing(
                    Path(f"{prefix}-{group}.txt"),
                    n, repeats
                )

            assert set(counts) == set(events)
            assert all(p > 0 for p in running.values())

            denom = n * repeats

            rows.append({
                "n": n,
                "variant": variant,
                "trial": trial,
                "median_ms": st.median(times) / 1e6,
                "mean_ms": st.mean(times) / 1e6,
                "cycles_per_key": counts["cycles:u"] / denom,
                "instructions_per_key": counts["instructions:u"] / denom,
                "ipc": counts["instructions:u"] / counts["cycles:u"],
                "cache_misses_per_key": counts["cache-misses:u"] / denom,
                "cache_miss_pct": 100 * counts["cache-misses:u"] / counts["cache-references:u"],
                **{
                    f"running_{e}": running[e]
                    for e in events
                }
            })

df = pd.DataFrame(rows)
assert len(df) == 80

df.to_csv(R / "trial_summary.csv", index=False)

grouped = df.groupby(["n", "variant"])

summary = grouped[[
    "median_ms",
    "mean_ms",
    "cycles_per_key",
    "instructions_per_key",
    "ipc",
    "cache_misses_per_key",
    "cache_miss_pct"
]].median()

summary["q1_ms"] = grouped["median_ms"].quantile(0.25)
summary["q3_ms"] = grouped["median_ms"].quantile(0.75)

summary["iqr_ms"] = (
    summary["q3_ms"] - summary["q1_ms"]
)

running_cols = [f"running_{e}" for e in events]

summary["min_running_pct"] = (
    grouped[running_cols].min().min(axis=1)
)

summary.to_csv(R / "summary.csv")

print("===== MEASUREMENT SUMMARY =====")
print(summary.round(6).to_string())

print("\n===== COUNTER RUNNING PERCENTAGES =====")
print(df[running_cols].agg(["min", "max"]).to_string())

print("\n===== PAIRED COMPARISON =====")

pairs = df.pivot(
    index=["n", "trial"],
    columns="variant",
    values="median_ms"
)

comparisons = []

for n in sizes:
    p = pairs.loc[n]
    ratios = p["before"] / p["after"]

    wins = int((p["after"] < p["before"]).sum())
    losses = int((p["after"] > p["before"]).sum())

    m = wins + losses

    pvalue = min(
        1.0,
        2 * sum(
            math.comb(m, i)
            for i in range(min(wins, losses) + 1)
        ) / 2**m
    )

    comparisons.append({
        "n": n,
        "speedup_ratio_of_medians":
            p["before"].median() / p["after"].median(),
        "median_paired_speedup": ratios.median(),
        "min_paired_speedup": ratios.min(),
        "max_paired_speedup": ratios.max(),
        "after_faster_trials": wins,
        "sign_test_p": pvalue
    })

comparison = pd.DataFrame(comparisons)

comparison.to_csv(R / "comparison.csv", index=False)

print(comparison.round(6).to_string(index=False))

print("\nCorrectness checks: PASS")
print("Total trial configurations:", len(df))
print("Saved trial_summary.csv, summary.csv, comparison.csv")
