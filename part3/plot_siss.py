import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

out = Path("results/plots")
out.mkdir(parents=True, exist_ok=True)

arches = ["intel", "amd"]
colors = ["#527BA7", "#D38B45"]

comparison = pd.read_csv("results/comparison.csv")

# 1. Selection accuracy
x = np.arange(len(comparison))

plt.figure(figsize=(7, 4))
plt.bar(x - 0.18,
        comparison["baseline_accuracy_pct"],
        0.36, label="Always Spreadsort")
plt.bar(x + 0.18,
        comparison["selection_accuracy_pct"],
        0.36, label="SISS V1")
plt.xticks(x, ["Intel", "AMD"])
plt.ylabel("Selection accuracy (%)")
plt.ylim(0, 105)
plt.legend()
plt.tight_layout()
plt.savefig(out / "selection_accuracy.png", dpi=200)
plt.close()

# 2. Overall speedup
plt.figure(figsize=(7, 4))
plt.bar(x - 0.18,
        comparison["geomean_speedup"],
        0.36, label="Geometric mean")
plt.bar(x + 0.18,
        comparison["aggregate_speedup"],
        0.36, label="Aggregate")
plt.axhline(1, color="black", linestyle="--")
plt.xticks(x, ["Intel", "AMD"])
plt.ylabel("Speedup over Spreadsort")
plt.legend()
plt.tight_layout()
plt.savefig(out / "overall_speedup.png", dpi=200)
plt.close()

# 3. Profiling and selection overhead
plt.figure(figsize=(7, 4))

for arch, color in zip(arches, colors):
    df = pd.read_csv(f"results/{arch}/benchmark.csv")
    auto = df[df["mode"] == "auto"].copy()

    auto["overhead_pct"] = 100 * (
        auto["profile_ns"] + auto["selection_ns"]
    ) / auto["total_ns"]

    s = auto.groupby("n")["overhead_pct"].median()

    plt.plot(s.index, s.values,
             marker="o", label=arch.upper(),
             color=color)

plt.xscale("log", base=2)
plt.xlabel("Input size")
plt.ylabel("Median overhead (%)")
plt.legend()
plt.grid(alpha=0.2)
plt.tight_layout()
plt.savefig(out / "overhead_vs_size.png", dpi=200)
plt.close()

# 4. Speedup by workload
for arch in arches:
    df = pd.read_csv(f"results/{arch}/summary.csv")

    fig, axes = plt.subplots(
        1, 3, figsize=(15, 4), sharey=True
    )

    for ax, dtype in zip(axes, ["u32", "f32", "rec"]):
        subset = df[df["type"] == dtype]

        for pattern, group in subset.groupby("pattern"):
            group = group.sort_values("n")
            ax.plot(group["n"], group["speedup"],
                    marker="o", label=pattern)

        ax.axhline(1, color="black", linestyle="--")
        ax.set_xscale("log", base=2)
        ax.set_title(dtype)
        ax.set_xlabel("Input size")
        ax.grid(alpha=0.2)

    axes[0].set_ylabel("Speedup over Spreadsort")
    axes[-1].legend(fontsize=8)
    fig.suptitle(f"SISS V1 on {arch.upper()}")
    fig.tight_layout()
    fig.savefig(out / f"speedup_{arch}.png", dpi=200)
    plt.close(fig)

print("Generated plots:")
for p in sorted(out.glob("*.png")):
    print(p)
