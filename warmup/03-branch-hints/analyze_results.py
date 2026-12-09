import csv
import re
import sys
from pathlib import Path
from statistics import mean, median, stdev, quantiles
from math import sqrt, comb

N = 1048576
REPEATS = 20
TRIALS = 10
DENOMINATOR = N * REPEATS

RESULTS = Path(sys.argv[1])

EXPECTED = {
    ("accurate", "random"): 112729629,
    ("accurate", "regular"): 112926300,
    ("inaccurate", "random"): 1843340241,
    ("inaccurate", "regular"): 1843698000,
}

running_percentages = []


def read_timing(path, expected, repetitions=REPEATS):
    text = path.read_text()

    checksums = re.findall(r"checksum=(\d+)", text)
    times = re.findall(r"\bns=(\d+)", text)

    if len(checksums) != repetitions or len(times) != repetitions:
        raise ValueError(f"Incomplete results: {path}")

    if any(int(c) != expected for c in checksums):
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

            if running < 99.99:
                raise ValueError(
                    f"Multiplexing: {path}, {event}, {running}%"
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

    return (
        median(values),
        mean(values),
        stdev(values),
        q3 - q1,
    )


def analyze_variant(folder, variant, expected):
    data = {
        "Time (ms)": [],
        "Cycles / element": [],
        "Instructions / element": [],
        "IPC": [],
        "Branches / element": [],
        "Branch misses / element": [],
        "Branch miss rate (%)": [],
    }

    for trial in range(1, TRIALS + 1):
        prefix = folder / f"{variant}-{trial}"

        times = read_timing(
            Path(f"{prefix}-timing.txt"), expected
        )

        data["Time (ms)"].append(median(times))

        for kind in ["cycles", "branches"]:
            read_timing(
                Path(f"{prefix}-{kind}.txt"), expected
            )

        counters = read_counters(
            Path(f"{prefix}-cycles.csv"),
            ["cycles:u", "instructions:u"],
        )

        cycles = counters["cycles:u"]
        instructions = counters["instructions:u"]

        data["Cycles / element"].append(
            cycles / DENOMINATOR
        )
        data["Instructions / element"].append(
            instructions / DENOMINATOR
        )
        data["IPC"].append(instructions / cycles)

        counters = read_counters(
            Path(f"{prefix}-branches.csv"),
            ["branches:u", "branch-misses:u"],
        )

        branches = counters["branches:u"]
        misses = counters["branch-misses:u"]

        data["Branches / element"].append(
            branches / DENOMINATOR
        )
        data["Branch misses / element"].append(
            misses / DENOMINATOR
        )
        data["Branch miss rate (%)"].append(
            100 * misses / branches
        )

    print(f"\nConfiguration: {variant}")
    print(
        f"{'Metric':<28}{'Median':>12}{'Mean':>12}"
        f"{'SD':>12}{'IQR':>12}"
    )

    for metric, values in data.items():
        m, avg, sd, iqr = summarize(values)

        print(
            f"{metric:<28}{m:>12.6f}{avg:>12.6f}"
            f"{sd:>12.6f}{iqr:>12.6f}"
        )

    print("Correctness: PASS (600 checksums)")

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

        print(f"{metric:<28}: {b:.6f} -> {a:.6f} ({change})")

    b = before["Time (ms)"]
    a = after["Time (ms)"]

    diffs = [x - y for x, y in zip(b, a)]
    speedups = [x / y for x, y in zip(b, a)]

    avg = mean(diffs)
    sd = stdev(diffs)

    # Paired t confidence interval, df=9
    margin = 2.262157 * sd / sqrt(len(diffs))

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
    print(f"Significant after Bonferroni: {p < 0.05 / 4}")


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

    for hint in ["accurate", "inaccurate"]:
        variants = (
            ["before", "after"]
            if hint == "accurate"
            else ["before_wrong", "after_wrong"]
        )

        for distribution in ["random", "regular"]:
            expected = EXPECTED[(hint, distribution)]

            for variant in variants:
                counters = {}

                for kind in ["cycles", "branches"]:
                    path = (
                        RESULTS / "process"
                        / f"{variant}-{distribution}-{kind}.txt"
                    )

                    read_timing(
                        path, expected,
                        repetitions=5 * REPEATS
                    )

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
                    raise ValueError(
                        f"Missing process counters: "
                        f"{variant}, {distribution}"
                    )

                print(f"\n{variant} | {distribution}")

                for event in sorted(events):
                    print(f"  {event:<20}: {counters[event]:,}")

                ipc = (
                    counters["instructions:u"]
                    / counters["cycles:u"]
                )

                rate = (
                    100 * counters["branch-misses:u"]
                    / counters["branches:u"]
                )

                print(f"  IPC: {ipc:.6f}")
                print(f"  Branch miss rate: {rate:.6f}%")


def main():
    for hint in ["accurate", "inaccurate"]:
        for distribution in ["random", "regular"]:

            folder = RESULTS / f"{hint}-{distribution}"
            expected = EXPECTED[(hint, distribution)]

            base, opt = (
                ("before", "after")
                if hint == "accurate"
                else ("before_wrong", "after_wrong")
            )

            print("\n" + "=" * 70)
            print(f"Hint: {hint} | Distribution: {distribution}")
            print("=" * 70)

            before = analyze_variant(folder, base, expected)
            after = analyze_variant(folder, opt, expected)

            compare(before, after)

    analyze_process()

    print("\n" + "=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)
    print("All checksum validations passed.")
    print("Formal paired experiments: 4800 checksum checks")
    print("Supplementary process experiments: 1600 checksum checks")
    print(f"Minimum scoped event running: {min(running_percentages):.2f}%")
    print(f"Maximum scoped event running: {max(running_percentages):.2f}%")
    print(f"Normalization denominator: {DENOMINATOR}")
    print("Scoped measurement: setup+kernel+cleanup")


if __name__ == "__main__":
    main()
