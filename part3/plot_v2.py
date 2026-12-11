import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

out = Path("results/plots")
out.mkdir(parents=True, exist_ok=True)

df = pd.read_csv("results/comparison_v2.csv")
sizes = pd.read_csv("results/size_comparison_v2.csv")

x = np.arange(len(df))

# 1. V1 and V2 versus Spreadsort
plt.figure(figsize=(7, 4))
plt.bar(x - 0.18, df["geomean_v1_over_baseline"],
        0.36, label="SISS V1")
plt.bar(x + 0.18, df["geomean_v2_over_baseline"],
        0.36, label="SISS V2")
plt.axhline(1, color="black", linestyle="--")
plt.xticks(x, df["architecture"].str.upper())
plt.ylabel("Geomean speedup over Spreadsort")
plt.legend()
plt.tight_layout()
plt.savefig(out / "v2_overall_speedup.png", dpi=200)
plt.close()

# 2. V2 speedup over V1 by input size
plt.figure(figsize=(7, 4))

for arch, group in sizes.groupby("architecture"):
    group = group.sort_values("n")
    plt.plot(group["n"], group["v2_over_v1"],
             marker="o", label=arch.upper())

plt.axhline(1, color="black", linestyle="--")
plt.xscale("log", base=2)
plt.xlabel("Input size")
plt.ylabel("V2 speedup over V1")
plt.legend()
plt.grid(alpha=0.2)
plt.tight_layout()
plt.savefig(out / "v2_speedup_by_size.png", dpi=200)
plt.close()

# 3. Overhead reduction
plt.figure(figsize=(7, 4))

for arch, group in sizes.groupby("architecture"):
    group = group.sort_values("n")

    plt.plot(group["n"], group["v1_overhead_pct"],
             marker="o", linestyle="--",
             label=f"{arch.upper()} V1")

    plt.plot(group["n"], group["v2_overhead_pct"],
             marker="s",
             label=f"{arch.upper()} V2")

plt.xscale("log", base=2)
plt.xlabel("Input size")
plt.ylabel("Median overhead (%)")
plt.legend()
plt.grid(alpha=0.2)
plt.tight_layout()
plt.savefig(out / "v2_overhead_reduction.png", dpi=200)
plt.close()

print("Generated all V2 plots.")
