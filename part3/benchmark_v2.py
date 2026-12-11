import csv
import itertools
import random
import subprocess
import sys
import tempfile
import time

from pathlib import Path

import numpy as np

arch = sys.argv[1]
assert arch in ("amd", "intel")

pilot = "--pilot" in sys.argv

types = ["u32", "f32", "rec"]

sizes = (
    [1024, 4096] if pilot else
    [1024, 4096, 262144, 4194304]
)

patterns = (
    ["uniform", "reverse"] if pilot else
    ["uniform", "nearly", "reverse",
     "dups", "longtail", "block_sorted"]
)

modes = [
    "auto",
    "auto_v2",
    "spreadsort",
    "stable_sort",
    "heapsort"
]

trials = 3 if pilot else 5

order_rng = random.Random(98765)


def generate(dtype, pattern, n, seed):
    rng = np.random.default_rng(seed)

    if pattern == "dups":
        keys = rng.integers(
            0, 100, n, dtype=np.uint32
        )

    elif pattern == "longtail":
        keys = np.minimum(
            rng.pareto(1.1, n) * 16,
            2**32 - 1
        ).astype("<u4")

    else:
        keys = rng.integers(
            0, 2**32, n, dtype=np.uint32
        )

    if dtype == "f32":
        if pattern in ("dups", "longtail"):
            keys = keys.astype("<f4") - 50
        else:
            keys = (
                keys.astype(np.float64) / 2**31 - 1
            ).astype("<f4")

    if pattern == "reverse":
        keys = np.sort(keys)[::-1].copy()

    elif pattern == "nearly":
        keys.sort()

        k = max(1, n // 100)
        indices = rng.choice(
            n, size=2*k, replace=False
        )

        a, b = indices[:k], indices[k:]
        keys[a], keys[b] = keys[b].copy(), keys[a].copy()

    elif pattern == "block_sorted":
        for start in range(0, n, 256):
            keys[start:start+256].sort()

    if dtype != "rec":
        return keys

    records = np.empty(n, dtype=[
        ("key", "<u4"),
        ("pos", "<u4"),
        ("payload", "<u4", (14,))
    ])

    positions = np.arange(n, dtype=np.uint32)

    records["key"] = keys
    records["pos"] = positions

    for j in range(14):
        records["payload"][:, j] = positions ^ j

    assert records.dtype.itemsize == 64

    return records


result_dir = Path("results") / arch
result_dir.mkdir(parents=True, exist_ok=True)

result_path = result_dir / (
    "pilot_v2.csv" if pilot else "benchmark_v2.csv"
)

fields = [
    "architecture", "type", "pattern",
    "seed", "trial", "execution_order",
    "mode", "chosen", "n",
    "profile_ns", "selection_ns",
    "sorting_ns", "total_ns",
    "valid", "stable_ok", "process_ns"
]

cases = list(itertools.product(
    types, patterns, sizes
))

completed = 0

with result_path.open("x", newline="") as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(fields)

    with tempfile.TemporaryDirectory() as tmp:
        inp = Path(tmp) / "input.bin"
        out = Path(tmp) / "output.bin"

        for case_id, (dtype, pattern, n) in enumerate(cases):

            seed = (
                2026000 if pilot else 2027000
            ) + case_id

            data = generate(
                dtype, pattern, n, seed
            )

            data.tofile(inp)
            del data

            for trial in range(trials):
                order = modes.copy()
                order_rng.shuffle(order)

                for rank, mode in enumerate(order):
                    out.unlink(missing_ok=True)

                    start = time.perf_counter_ns()

                    result = subprocess.run(
                        ["./siss", arch, dtype,
                         str(inp), str(out),
                         mode, "0"],
                        capture_output=True,
                        text=True,
                        check=True
                    )

                    process_ns = (
                        time.perf_counter_ns() - start
                    )

                    values = result.stdout.strip().split(",")

                    assert len(values) == 9
                    assert values[0] == mode
                    assert int(values[2]) == n
                    assert values[-2] == "1"

                    if values[1] == "stable_sort":
                        assert values[-1] == "1"

                    writer.writerow([
                        arch, dtype, pattern,
                        seed, trial, rank,
                        *values, process_ns
                    ])

                    csvfile.flush()
                    completed += 1

            print(
                f"Completed: {dtype} {pattern} n={n}",
                flush=True
            )

print("Total measurements:", completed)
print("Saved:", result_path)
