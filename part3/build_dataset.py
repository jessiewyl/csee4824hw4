import pandas as pd
import subprocess
from pathlib import Path

machines = {
    "c220g5": "intel",
    "c6525-25g": "amd"
}

keys = ["type", "dist", "n"]
datasets = []

# Load Part 2 benchmark results
for machine, arch in machines.items():
    path = Path("../part2/results") / machine / "summary.csv"
    df = pd.read_csv(path)

    # Runtime of each algorithm for each workload
    table = df.pivot(
        index=keys,
        columns="algo",
        values="ns"
    ).reset_index()

    algos = ["stable_sort", "heapsort", "spreadsort"]

    table["winner"] = table[algos].idxmin(axis=1)
    table["architecture"] = arch

    datasets.append(table)

data = pd.concat(datasets, ignore_index=True)

# Extract features using the same Part 2 inputs
features = []

for row in data[keys].drop_duplicates().itertuples(index=False):
    output = subprocess.check_output(
        ["./profiler", row.type, row.dist, str(row.n)],
        text=True
    ).strip()

    n, width, asc, desc, dup = output.split(",")

    features.append({
        "type": row.type,
        "dist": row.dist,
        "n": int(n),
        "record_width": int(width),
        "ascending": float(asc),
        "descending": float(desc),
        "duplicate_rate": float(dup)
    })

features = pd.DataFrame(features)

data = data.merge(features, on=keys, validate="many_to_one")

data.to_csv("training_data.csv", index=False)

print("Dataset shape:", data.shape)
print("\nWinner distribution:")
print(data.groupby(["architecture", "winner"]).size())
print("\nSample rows:")
print(data.head().to_string(index=False))
print("\nSaved training_data.csv")
