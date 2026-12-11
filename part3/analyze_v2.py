import pandas as pd
import numpy as np

keys = ["type", "pattern", "n"]
summaries = []
size_summaries = []

def geomean(x):
    return np.exp(np.log(x).mean())

for arch in ["intel", "amd"]:
    df = pd.read_csv(f"results/{arch}/benchmark_v2.csv")

    table = df.pivot_table(
        index=keys,
        columns="mode",
        values="total_ns",
        aggfunc="median"
    )

    table["v2_over_v1"] = table["auto"] / table["auto_v2"]
    table["v2_over_baseline"] = table["spreadsort"] / table["auto_v2"]
    table["v1_over_baseline"] = table["spreadsort"] / table["auto"]

    table["oracle"] = table[
        ["spreadsort", "stable_sort", "heapsort"]
    ].min(axis=1)

    table["v2_oracle_gap_pct"] = 100 * (
        table["auto_v2"] / table["oracle"] - 1
    )

    v1 = df[df["mode"] == "auto"].copy()
    v2 = df[df["mode"] == "auto_v2"].copy()

    for data in [v1, v2]:
        data["overhead_ns"] = (
            data["profile_ns"] + data["selection_ns"]
        )
        data["overhead_pct"] = (
            100 * data["overhead_ns"] / data["total_ns"]
        )

    table["v1_overhead_ns"] = (
        v1.groupby(keys)["overhead_ns"].median()
    )
    table["v2_overhead_ns"] = (
        v2.groupby(keys)["overhead_ns"].median()
    )

    cv = df.groupby(keys + ["mode"])["total_ns"].agg(
        ["mean", "std"]
    )
    cv_pct = 100 * cv["std"] / cv["mean"]

    summary = {
        "architecture": arch,
        "measurements": len(df),
        "workloads": len(table),
        "bypass_rate_pct": 100 * (v2["profile_ns"] == 0).mean(),
        "v2_faster_than_v1": (table["v2_over_v1"] > 1).sum(),
        "v2_faster_than_baseline": (table["v2_over_baseline"] > 1).sum(),
        "geomean_v2_over_v1": geomean(table["v2_over_v1"]),
        "geomean_v2_over_baseline": geomean(table["v2_over_baseline"]),
        "geomean_v1_over_baseline": geomean(table["v1_over_baseline"]),
        "aggregate_v2_over_v1": table["auto"].sum() / table["auto_v2"].sum(),
        "aggregate_v2_over_baseline": table["spreadsort"].sum() / table["auto_v2"].sum(),
        "max_v2_over_v1": table["v2_over_v1"].max(),
        "median_v1_overhead_pct": v1["overhead_pct"].median(),
        "median_v2_overhead_pct": v2["overhead_pct"].median(),
        "median_cv_pct": cv_pct.median()
    }

    summaries.append(summary)

    by_size = table.groupby("n")[
        ["v2_over_v1", "v2_over_baseline", "v1_over_baseline"]
    ].agg(geomean)

    by_size["v1_overhead_pct"] = (
        v1.groupby("n")["overhead_pct"].median()
    )
    by_size["v2_overhead_pct"] = (
        v2.groupby("n")["overhead_pct"].median()
    )

    by_size["architecture"] = arch
    size_summaries.append(by_size.reset_index())

    table.to_csv(f"results/{arch}/summary_v2.csv")

    print(f"\n===== {arch.upper()} =====")
    print(pd.Series(summary).to_string())

    print("\nResults by input size:")
    print(by_size.to_string())

comparison = pd.DataFrame(summaries)
comparison.to_csv("results/comparison_v2.csv", index=False)

pd.concat(size_summaries).to_csv(
    "results/size_comparison_v2.csv", index=False
)

print("\n===== FINAL COMPARISON =====")
print(comparison.T.to_string())
print("\nSaved all V2 summaries.")
