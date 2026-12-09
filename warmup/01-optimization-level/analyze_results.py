import csv
import re
import sys
from pathlib import Path
from statistics import mean, median, stdev, quantiles

N = 1048576
REPEATS = 20
TRIALS = 10
EXPECTED_CHECKSUM = 213908130

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results/formal-20261128-160315"

DENOMINATOR = N * REPEATS


def read_timing(path):
    """Validate checksums and extract execution times in ms."""
    text = path.read_text()

    checksums = re.findall(r"checksum=(\d+)", text)
    times = re.findall(r"\bns=(\d+)", text)

    if len(checksums) != REPEATS or len(times) != REPEATS:
        raise ValueError(f"Incomplete results: {path}")

    if any(int(c) != EXPECTED_CHECKSUM for c in checksums):
        raise ValueError(f"Incorrect checksum: {path}")

    return [int(t) / 1e6 for t in times]


def read_counters(path, expected_events):
    """Read perf counters and validate event running percentages."""
    counters = {}
    percentages = []

    with path.open() as file:
        for row in csv.reader(file, delimiter=";"):
            if len(row) < 5:
                continue

            event = row[2].strip()

            if event not in expected_events:
                continue

            try:
                value = float(row[0].strip())
                running = float(row[4].strip().rstrip("%"))
            except ValueError:
                raise ValueError(f"Invalid counter: {path}, {row}")

            if running < 99.99:
                raise ValueError(
                    f"Counter multiplexing: {path}, "
                    f"{event}, running={running}%"
                )

            counters[event] = value
            percentages.append(running)

    if set(counters) != set(expected_events):
        raise ValueError(f"Missing counters: {path}")

    return counters, percentages


def summarize(values):
    q1, _, q3 = quantiles(values, n=4, method="inclusive")

    return {
        "median": median(values),
        "mean": mean(values),
        "std": stdev(values),
        "iqr": q3 - q1,
        "min": min(values),
        "max": max(values),
    }


def analyze(variant):
    data = {
        "Time (ms)": [],
        "Cycles / element": [],
        "Instructions / element": [],
        "IPC": [],
        "Branches / element": [],
        "Branch miss rate (%)": [],
    }

    running_percentages = []

    for trial in range(1, TRIALS + 1):
        # Independent timing runs
        times = read_timing(
            RESULTS / f"{variant}-timing-{trial}.txt"
        )
        data["Time (ms)"].append(median(times))

        # Validate scoped experiment outputs
        read_timing(RESULTS / f"{variant}-cycles-{trial}.txt")
        read_timing(RESULTS / f"{variant}-branches-{trial}.txt")

        # Cycles and instructions
        counters, running = read_counters(
            RESULTS / f"{variant}-cycles-{trial}.csv",
            ["cycles:u", "instructions:u"],
        )

        running_percentages.extend(running)

        cycles = counters["cycles:u"]
        instructions = counters["instructions:u"]

        data["Cycles / element"].append(
            cycles / DENOMINATOR
        )
        data["Instructions / element"].append(
            instructions / DENOMINATOR
        )
        data["IPC"].append(instructions / cycles)

        # Branch counters
        counters, running = read_counters(
            RESULTS / f"{variant}-branches-{trial}.csv",
            ["branches:u", "branch-misses:u"],
        )

        running_percentages.extend(running)

        branches = counters["branches:u"]
        misses = counters["branch-misses:u"]

        data["Branches / element"].append(
            branches / DENOMINATOR
        )
        data["Branch miss rate (%)"].append(
            100 * misses / branches
        )

    print(f"\n{'=' * 65}")
    print(f"Configuration: {variant}")
    print(f"{'=' * 65}")
    print("Correctness: PASS (600/600 checksums)")
    print(f"Independent trials: {TRIALS}")
    print(f"Repetitions per invocation: {REPEATS}")
    print(f"Minimum event running: {min(running_percentages):.2f}%")

    print(
        f"\n{'Metric':<26}"
        f"{'Median':>12}"
        f"{'Mean':>12}"
        f"{'Std':>12}"
        f"{'IQR':>12}"
    )

    for metric, values in data.items():
        s = summarize(values)

        print(
            f"{metric:<26}"
            f"{s['median']:>12.4f}"
            f"{s['mean']:>12.4f}"
            f"{s['std']:>12.4f}"
            f"{s['iqr']:>12.4f}"
        )

    return data


def main():
    before = analyze("before")
    after = analyze("after")

    print(f"\n{'=' * 65}")
    print("Before vs. After")
    print(f"{'=' * 65}")

    for metric in before:
        b = median(before[metric])
        a = median(after[metric])

        print(
            f"{metric:<26}: "
            f"{b:.4f} -> {a:.4f} "
            f"({(a - b) / b * 100:+.2f}%)"
        )

    b_time = median(before["Time (ms)"])
    a_time = median(after["Time (ms)"])

    paired_speedups = [
        b / a
        for b, a in zip(
            before["Time (ms)"],
            after["Time (ms)"],
        )
    ]

    print(f"\nOverall speedup: {b_time / a_time:.4f}x")
    print(
        f"Median paired speedup: "
        f"{median(paired_speedups):.4f}x"
    )

    print(f"Normalization denominator: {DENOMINATOR}")
    print("Measurement scope: setup+kernel+cleanup")


if __name__ == "__main__":
    main()