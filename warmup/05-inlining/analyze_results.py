import csv
import re
import sys
from pathlib import Path
from statistics import mean, median, stdev, quantiles
from math import sqrt, comb, isfinite

N = 1048576
REPEATS = 20
TRIALS = 10
DENOMINATOR = N * REPEATS

RESULTS = Path(sys.argv[1])
EXPECTED = 9685146607212714244

running_percentages = []


def read_timing(path, repetitions=REPEATS):
    text = path.read_text()

    checksums = re.findall(r"checksum=(\d+)", text)
    times = re.findall(r"\bns=(\d+)", text)

    if len(checksums) != repetitions or len(times) != repetitions:
        raise ValueError(f"Incomplete results: {path}")

    if any(int(c) != EXPECTED for c in checksums):
        raise ValueError(f"Incorrect checksum: {path}")

    return [int(t) / 1e6 for t in times]


def read_counters(path, events):
    counters = {}

    with path.open() as file:
        for row in csv.reader(file, delimiter=";"):
            if len(row) < 5:
                continue

            event = row[2].strip()

            if event not in events:
                continue

            value = float(row[0].strip())
            running = float(row[4].strip().rstrip("%"))

            if not isfinite(value) or value < 0:
                raise ValueError(f"Invalid counter: {path}")

            if not 99.99 <= running <= 100:
                raise ValueError(
                    f"Invalid event running: {path}, "
                    f"{event}, {running}%"
                )

            if event in counters:
                raise ValueError(f"Duplicate event: {path}")

            counters[event] = value
            running_percentages.append(running)

    if set(counters) != set(events):
        raise ValueError(f"Missing counters: {path}")

    return counters


def summarize(values):
    q1, _, q3 = quantiles(
        values, n=4, method="inclusive"
    )

    return median(values), mean(values), stdev(values), q3 - q1


def analyze_variant(variant):
    data = {
        "Time (ms)": [],
        "Cycles / iteration": [],
        "Instructions / iteration": [],
        "IPC": [],
        "Branches / iteration": [],
        "Branch misses / iteration": [],
        "Branch miss rate (%)": [],
    }

    for trial in range(1, TRIALS + 1):
        prefix = RESULTS / "paired" / f"{variant}-{trial}"

        times = read_timing(
            Path(f"{prefix}-timing.txt")
        )

        data["Time (ms)"].append(median(times))

        for kind in ["cycles", "branches"]:
            read_timing(Path(f"{prefix}-{kind}.txt"))

        counters = read_counters(
            Path(f"{prefix}-cycles.csv"),
            ["cycles:u", "instructions:u"],
        )

        cycles = counters["cycles:u"]
        instructions = counters["instructions:u"]

        data["Cycles / iteration"].append(
            cycles / DENOMINATOR
        )
        data["Instructions / iteration"].append(
            instructions / DENOMINATOR
        )
        data["IPC"].append(instructions / cycles)

        counters = read_counters(
            Path(f"{prefix}-branches.csv"),
            ["branches:u", "branch-misses:u"],
        )

        branches = counters["branches:u"]
        misses = counters["branch-misses:u"]

        data["Branches / iteration"].append(
            branches / DENOMINATOR
        )
        data["Branch misses / iteration"].append(
            misses / DENOMINATOR
        )
        data["Branch miss rate (%)"].append(
            100 * misses / branches
        )

    print(f"\nConfiguration: {variant}")
    print(
        f"{'Metric':<30}{'Median':>12}{'Mean':>12}"
        f"{'SD':>12}{'IQR':>12}"
    )

    for metric, values in data.items():
        m, avg, sd, iqr = summarize(values)

        print(
            f"{metric:<30}{m:>12.6f}{avg:>12.6f}"
            f"{sd:>12.6f}{iqr:>12.6f}"
        )

    print(f"Correctness: PASS ({TRIALS * REPEATS * 3} checksums)")

    return data


def compare(before, after):
    print("\nPerformance changes:")

    for metric in before:
        b = median(before[metric])
        a = median(after[metric])

        change = (
            f"{100 * (a - b) / b:+.2f}%"
            if b else "N/A"
        )

        print(f"{metric:<30}: {b:.6f} -> {a:.6f} ({change})")

    b = before["Time (ms)"]
    a = after["Time (ms)"]

    diffs = [x - y for x, y in zip(b, a)]
    speedups = [x / y for x, y in zip(b, a)]

    avg = mean(diffs)
    margin = 2.262157 * stdev(diffs) / sqrt(len(diffs))

    wins = sum(d > 0 for d in diffs)
    losses = sum(d < 0 for d in diffs)
    m = wins + losses

    p = min(1.0, 2 * sum(
        comb(m, k)
        for k in range(min(wins, losses) + 1)
    ) / 2**m) if m else 1.0

    print("\nPaired statistical analysis:")
    print(f"Overall speedup: {median(b) / median(a):.6f}x")
    print(f"Median paired speedup: {median(speedups):.6f}x")
    print(f"After faster: {wins}/{len(diffs)}")
    print(f"After slower: {losses}/{len(diffs)}")
    print(f"Mean time saved: {avg:.6f} ms")
    print(f"95% CI: [{avg-margin:.6f}, {avg+margin:.6f}] ms")
    print(f"Sign test p-value: {p:.6f}")
    print(f"Significant at alpha=0.05: {p < 0.05}")

    print("\nAbsolute counter reductions:")

    for metric in [
        "Instructions / iteration",
        "Branches / iteration",
        "Cycles / iteration",
    ]:
        reduction = median(before[metric]) - median(after[metric])
        print(f"{metric:<30}: {reduction:.6f}")


def analyze_process():
    print("\n" + "=" * 70)
    print("SUPPLEMENTARY WHOLE-PROCESS COUNTERS")
    print("=" * 70)

    events = {
        "cycles:u",
        "instructions:u",
        "branches:u",
        "branch-misses:u",
    }

    for variant in ["before", "after"]:
        counters = {}

        for kind in ["cycles", "branches"]:
            path = RESULTS / "process" / f"{variant}-{kind}.txt"

            read_timing(path, repetitions=5 * REPEATS)

            for line in path.read_text().splitlines():
                match = re.match(
                    r"^\s*([\d,]+)\s+([\w:-]+)",
                    line,
                )

                if match and match.group(2) in events:
                    counters[match.group(2)] = int(
                        match.group(1).replace(",", "")
                    )

        if set(counters) != events:
            raise ValueError(f"Missing process counters: {variant}")

        print(f"\n{variant}")

        for event in sorted(events):
            print(f"  {event:<20}: {counters[event]:,}")

        ipc = counters["instructions:u"] / counters["cycles:u"]
        rate = 100 * counters["branch-misses:u"] / counters["branches:u"]

        print(f"  IPC: {ipc:.6f}")
        print(f"  Branch miss rate: {rate:.6f}%")


def main():
    print("=" * 70)
    print("WARMUP 5: INLINING")
    print("=" * 70)

    for variant in ["before", "after"]:
        read_timing(
            RESULTS / "correctness" / f"{variant}.txt",
            repetitions=5,
        )

    before = analyze_variant("before")
    after = analyze_variant("after")

    compare(before, after)
    analyze_process()

    print("\n" + "=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)
    print(f"Expected checksum: {EXPECTED}")
    print("All checksum validations passed.")
    print("Initial correctness checks: 10")
    print("Formal paired experiments: 1200 checksum checks")
    print("Supplementary process experiments: 400 checksum checks")
    print(f"Minimum scoped event running: {min(running_percentages):.2f}%")
    print(f"Maximum scoped event running: {max(running_percentages):.2f}%")
    print(f"Normalization denominator: {DENOMINATOR}")
    print("Declared measurement scope: setup+kernel+cleanup")


if __name__ == "__main__":
    main()
