import csv
import random
import struct
import subprocess
import sys
import tempfile

from pathlib import Path
from collections import Counter

arch = sys.argv[1]
mode = "auto_v2" if "--v2" in sys.argv else "auto"
assert arch in ("amd", "intel")

rng = random.Random(98765)

nearly = list(range(4096))
for _ in range(40):
    i, j = rng.sample(range(4096), 2)
    nearly[i], nearly[j] = nearly[j], nearly[i]

cases = {
    "empty": [],
    "singleton": [42],
    "sorted": list(range(4096)),
    "reverse": list(range(4096, 0, -1)),
    "nearly": nearly,
    "repeated": [rng.randrange(10) for _ in range(4096)],
    "uniform": [rng.randrange(2**32) for _ in range(4096)],
    "extreme": [0, 2**32-1, 1, 2**32-2] * 1024
}

def encode(dtype, values, case):
    if dtype == "u32":
        return [struct.pack("<I", x) for x in values]

    if dtype == "f32":
        if case == "extreme":
            values = [
                float.fromhex("0x1.fffffep127"),
                -float.fromhex("0x1.fffffep127"),
                0.0, -0.0,
                2**-149, -(2**-149)
            ] * 683
        else:
            values = [(x - 2048) / 4 for x in values]

        return [struct.pack("<f", x) for x in values]

    return [
        struct.pack(
            "<II56s", x, i,
            bytes((i+j) % 256 for j in range(56))
        )
        for i, x in enumerate(values)
    ]

def key(dtype, record):
    fmt = "<f" if dtype == "f32" else "<I"
    return struct.unpack_from(fmt, record)[0]

result_dir = Path("results") / arch
result_dir.mkdir(parents=True, exist_ok=True)

rows = []

with tempfile.TemporaryDirectory() as tmp:
    inp = Path(tmp) / "input.bin"
    out = Path(tmp) / "output.bin"

    for dtype in ["u32", "f32", "rec"]:
        width = 64 if dtype == "rec" else 4

        for case, values in cases.items():
            records = encode(dtype, values, case)
            inp.write_bytes(b"".join(records))

            for stable in [0, 1]:
                out.unlink(missing_ok=True)
                chosen = "unknown"

                try:
                    result = subprocess.run(
                        ["./siss", arch, dtype,
                         str(inp), str(out),
                         mode, str(stable)],
                        capture_output=True,
                        text=True,
                        check=True
                    )

                    fields = result.stdout.strip().split(",")
                    chosen = fields[1]

                    assert fields[-2] == "1"

                    raw = out.read_bytes()
                    assert len(raw) == len(records) * width

                    output = [
                        raw[i:i+width]
                        for i in range(0, len(raw), width)
                    ]

                    keys = [key(dtype, r) for r in output]

                    # Sortedness
                    assert keys == sorted(keys)

                    # Element and payload preservation
                    assert Counter(output) == Counter(records)

                    # Stability requirement
                    if stable:
                        assert chosen == "stable_sort"

                    if stable or chosen == "stable_sort":
                        assert output == sorted(
                            records,
                            key=lambda r: key(dtype, r)
                        )

                    status = "PASS"

                except Exception as e:
                    status = "FAIL"
                    print("Error:", repr(e))

                rows.append([
                    arch, dtype, case,
                    stable, chosen, status
                ])

                print(*rows[-1], sep=",")

path = result_dir / (
    "correctness_v2.csv" if mode == "auto_v2"
    else "correctness.csv"
)

with path.open("w") as f:
    writer = csv.writer(f)
    writer.writerow([
        "architecture", "type", "case",
        "require_stable", "chosen", "result"
    ])
    writer.writerows(rows)

passed = sum(r[-1] == "PASS" for r in rows)

print("\nTotal:", len(rows))
print("Passed:", passed)
print("Failed:", len(rows) - passed)
print("Saved:", path)

assert passed == len(rows)
