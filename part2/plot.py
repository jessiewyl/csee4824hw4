#!/usr/bin/env python3
"""Summarize and plot sortbench results.

Usage (from the sorting/ folder):
    python3 scripts/plot.py results/c220g5 results/d7525
With no arguments, every folder under results/ that has a results.csv is used.

For each machine folder this writes:
    summary.csv           median per (type, dist, algo, n), per element, plus CV of time
    ns.png, cycles.png, instructions.png, branch_misses.png, cache_misses.png,
    dtlb_load_misses.png  one grid per metric: rows = key type, columns = distribution
and results/winners.csv: the fastest algorithm for every workload on every machine.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

METRICS = {
    "ns": "ns per element",
    "cycles": "cycles per element",
    "instructions": "instructions per element",
    "branch_misses": "branch misses per element",
    "cache_misses": "LLC misses per element",
    "dtlb_load_misses": "dTLB load misses per element",
}
DIST_ORDER = ["uniform", "nearly", "dups", "longtail", "reverse", "allequal"]


def load(folder):
    df = pd.read_csv(os.path.join(folder, "results.csv"), na_values=["NA"])
    bad = df[df.valid != 1]
    if len(bad):
        print(f"WARNING {folder}: dropping {len(bad)} rows that failed validation")
    df = df[df.valid == 1].copy()
    df["elems"] = df.n * df.batch
    for m in METRICS:
        df[m] = df[m] / df.elems
    return df


def summarize(df):
    g = df.groupby(["type", "dist", "algo", "n"])
    med = g[list(METRICS)].median()
    med["cv_ns_pct"] = g["ns"].std() / g["ns"].mean() * 100
    med["ns_min"] = g["ns"].min()
    med["ns_max"] = g["ns"].max()
    med["trials"] = g["ns"].count()
    med["maxrss_kb"] = g["maxrss_kb"].max()
    med["stable_ok"] = g["stable_ok"].min()
    return med.reset_index()


def plot_metric(med, metric, out_png, title):
    types = sorted(med.type.unique())
    dists = [d for d in DIST_ORDER if d in set(med.dist)]
    fig, axes = plt.subplots(len(types), len(dists), squeeze=False, sharex=True,
                             figsize=(3.6 * len(dists), 3.0 * len(types)))
    for i, t in enumerate(types):
        for j, d in enumerate(dists):
            ax = axes[i][j]
            sub = med[(med.type == t) & (med.dist == d)]
            for algo, s in sub.groupby("algo"):
                s = s.sort_values("n")
                ax.plot(s.n, s[metric], marker="o", ms=3, label=algo)
            ax.set_xscale("log", base=2)
            ax.set_title(f"{t} / {d}", fontsize=9)
            ax.grid(alpha=0.3)
            if j == 0:
                ax.set_ylabel(METRICS[metric], fontsize=8)
            if i == len(types) - 1:
                ax.set_xlabel("n (elements)", fontsize=8)
    axes[0][0].legend(fontsize=7)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(out_png, dpi=130)
    plt.close(fig)


def main(folders):
    winners = []
    for f in folders:
        name = os.path.basename(os.path.normpath(f))
        med = summarize(load(f))
        med.to_csv(os.path.join(f, "summary.csv"), index=False)
        for m in METRICS:
            if med[m].notna().any():
                plot_metric(med, m, os.path.join(f, f"{m}.png"), f"{name}: {METRICS[m]}")
        idx = med.groupby(["type", "dist", "n"])["ns"].idxmin()
        w = med.loc[idx, ["type", "dist", "n", "algo"]].copy()
        w["machine"] = name
        winners.append(w)
        print(f"{name}: wrote summary.csv and plots")
    table = pd.concat(winners).pivot_table(index=["type", "dist", "n"], columns="machine",
                                           values="algo", aggfunc="first")
    print("\nFastest algorithm per workload:")
    print(table.to_string())
    out = os.path.join(os.path.dirname(os.path.normpath(folders[0])), "winners.csv")
    table.to_csv(out)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        args = [os.path.join("results", d) for d in sorted(os.listdir("results"))
                if os.path.isfile(os.path.join("results", d, "results.csv"))]
    if not args:
        sys.exit("no results/<machine>/results.csv found")
    main(args)
