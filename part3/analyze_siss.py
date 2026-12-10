import pandas as pd
import numpy as np

keys = ["type", "pattern", "n"]
algos = ["spreadsort", "stable_sort", "heapsort"]
summaries = []

for arch in ["intel", "amd"]:
    df = pd.read_csv(f"results/{arch}/benchmark.csv")

    table = df.pivot_table(
        index=keys,
        columns="mode",
        values="total_ns",
        aggfunc="median"
    )

    auto = df[df["mode"] == "auto"].copy()

    table["chosen"] = auto.groupby(keys)["chosen"].first()
    table["oracle_algo"] = table[algos].idxmin(axis=1)
    table["oracle_ns"] = table[algos].min(axis=1)

    table["correct_selection"] = (
        table["chosen"] == table["oracle_algo"]
    )

    table["speedup"] = (
        table["spreadsort"] / table["auto"]
    )

    table["oracle_gap_pct"] = 100 * (
        table["auto"] / table["oracle_ns"] - 1
    )

    auto["overhead_pct"] = 100 * (
        auto["profile_ns"] + auto["selection_ns"]
    ) / auto["total_ns"]

    table["overhead_pct"] = (
        auto.groupby(keys)["overhead_pct"].median()
    )

    cv = df.groupby(keys + ["mode"])["total_ns"].agg(
        ["mean", "std"]
    )

    cv_pct = 100 * cv["std"] / cv["mean"]

    summary = {
        "architecture": arch,
        "workloads": len(table),
        "selection_accuracy_pct":
            100 * table["correct_selection"].mean(),
        "baseline_accuracy_pct":
            100 * (table["oracle_algo"] == "spreadsort").mean(),
        "faster_workloads":
            (table["speedup"] > 1).sum(),
        "geomean_speedup":
            np.exp(np.log(table["speedup"]).mean()),
        "aggregate_speedup":
            table["spreadsort"].sum() / table["auto"].sum(),
        "max_speedup": table["speedup"].max(),
        "min_speedup": table["speedup"].min(),
        "median_oracle_gap_pct":
            table["oracle_gap_pct"].median(),
        "median_cv_pct": cv_pct.median()
    }

    summaries.append(summary)

    table.to_csv(f"results/{arch}/summary.csv")

    print(f"\n===== {arch.upper()} =====")
    print(pd.Series(summary).to_string())

    print("\nOverhead by input size (%):")
    print(auto.groupby("n")["overhead_pct"].median())

    print("\nTop 5 improvements:")
    print(table.nlargest(5, "speedup")[
        ["chosen", "oracle_algo", "speedup"]
    ])

    print("\nTop 5 regressions:")
    print(table.nsmallest(5, "speedup")[
        ["chosen", "oracle_algo", "speedup"]
    ])

comparison = pd.DataFrame(summaries)
comparison.to_csv("results/comparison.csv", index=False)

print("\n===== CROSS-ARCHITECTURE COMPARISON =====")
print(comparison.T.to_string())
print("\nSaved all summary CSV files.")
