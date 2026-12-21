"""Draw the simple figures used in the report from results/summary.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"

ALGOS = [
    "Greedy-Naive",
    "Greedy-MCF",
    "Backtracking-Naive",
    "Backtracking-MRV-FC",
    "Hill-Climbing",
    "Simulated-Annealing",
]
LABEL = {
    "Greedy-Naive": "Greedy naive",
    "Greedy-MCF": "Greedy MCF",
    "Backtracking-Naive": "Backtracking naive",
    "Backtracking-MRV-FC": "Backtracking MRV+FC",
    "Hill-Climbing": "Hill climbing",
    "Simulated-Annealing": "Simulated annealing",
}
STYLE = {
    "Greedy-Naive": ("#d62728", "o", "--"),
    "Greedy-MCF": ("#ff7f0e", "s", "-"),
    "Backtracking-Naive": ("#9467bd", "^", "--"),
    "Backtracking-MRV-FC": ("#17becf", "P", "-"),
    "Hill-Climbing": ("#1f77b4", "*", "-"),
    "Simulated-Annealing": ("#111111", "h", "-"),
}


def load():
    with (RESULTS / "summary.json").open("r", encoding="utf-8") as fh:
        return json.load(fh)


def plot_cost(summary, instances):
    fig, ax = plt.subplots(figsize=(7.2, 4.2), constrained_layout=True)
    x = np.arange(len(instances))
    for alg in ALGOS:
        y = []
        for name in instances:
            c = summary["results"][name][alg]["mean_cost"]
            y.append(c if c is not None else np.nan)
        color, marker, ls = STYLE[alg]
        ax.plot(x, y, color=color, marker=marker, linestyle=ls, label=LABEL[alg], linewidth=1.6)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(instances)
    ax.set_xlabel("Instance")
    ax.set_ylabel("Objective cost (log scale)")
    ax.set_title("Objective cost on each instance")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    fig.savefig(FIGURES / "fig1_cost.png", dpi=160)
    plt.close(fig)


def plot_time(summary, instances):
    fig, ax = plt.subplots(figsize=(7.2, 4.2), constrained_layout=True)
    x = np.arange(len(instances))
    for alg in ALGOS:
        y = [max(1e-5, summary["results"][name][alg]["mean_time"]) for name in instances]
        color, marker, ls = STYLE[alg]
        ax.plot(x, y, color=color, marker=marker, linestyle=ls, label=LABEL[alg], linewidth=1.6)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(instances)
    ax.set_xlabel("Instance")
    ax.set_ylabel("Mean run time (s, log scale)")
    ax.set_title("Run time on each instance")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    fig.savefig(FIGURES / "fig2_time.png", dpi=160)
    plt.close(fig)


def plot_tight_backtracking(summary):
    names = ["Backtracking-Naive", "Backtracking-MRV-FC"]
    labels = ["Backtracking naive", "Backtracking MRV+FC"]
    nodes = [max(1, summary["results"]["tight"][a]["mean_nodes"]) for a in names]
    times = [summary["results"]["tight"][a]["mean_time"] for a in names]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.0, 4.0), constrained_layout=True)
    bars = ax1.bar(labels, nodes, color=["#9467bd", "#17becf"], width=0.55)
    ax1.set_yscale("log")
    ax1.set_ylim(10, max(nodes) * 4.0)
    ax1.set_ylabel("Nodes explored (log scale)")
    ax1.set_title("Search nodes on tight instance")
    for b, a, n in zip(bars, names, nodes):
        status = summary["results"]["tight"][a]["outcome"]
        ax1.text(b.get_x() + b.get_width() / 2, n * 1.25, f"{n:.0f}\n({status})", ha="center", va="bottom", fontsize=8)
    bars2 = ax2.bar(labels, times, color=["#9467bd", "#17becf"], width=0.55)
    ax2.set_ylim(0, max(times) * 1.22)
    ax2.set_ylabel("Mean run time (s)")
    ax2.set_title("Run time on tight instance (limit 2 s)")
    for b, t in zip(bars2, times):
        ax2.text(b.get_x() + b.get_width() / 2, t + 0.03, f"{t:.3f}", ha="center", va="bottom", fontsize=8)
    fig.savefig(FIGURES / "fig3_tight_backtracking.png", dpi=160)
    plt.close(fig)


def plot_improvements(summary, instances):
    x = np.arange(len(instances))
    width = 0.25
    greedy_gain, hc_gain, sa_gain = [], [], []
    for name in instances:
        res = summary["results"][name]
        gn = res["Greedy-Naive"]["best_cost"]
        gm = res["Greedy-MCF"]["best_cost"]
        greedy_gain.append(100.0 * (gn - gm) / gn if gn and gm is not None else 0.0)
        start = res["Simulated-Annealing"]["start_cost"]
        hc = res["Hill-Climbing"]["mean_cost"]
        sa = res["Simulated-Annealing"]["mean_cost"]
        hc_gain.append(100.0 * (start - hc) / start if start and hc is not None else 0.0)
        sa_gain.append(100.0 * (start - sa) / start if start and sa is not None else 0.0)
    fig, ax = plt.subplots(figsize=(7.4, 4.0), constrained_layout=True)
    ax.bar(x - width, greedy_gain, width, label="Greedy MCF vs naive", color="#ff7f0e")
    ax.bar(x, hc_gain, width, label="Hill climbing vs start", color="#1f77b4")
    ax.bar(x + width, sa_gain, width, label="Simulated annealing vs start", color="#444444")
    ax.set_xticks(x)
    ax.set_xticklabels(instances)
    ax.set_ylabel("Cost reduction (%)")
    ax.set_title("Cost reduction of improved methods")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8)
    fig.savefig(FIGURES / "fig4_improvement.png", dpi=160)
    plt.close(fig)


def plot_memory(summary, instances):
    fig, ax = plt.subplots(figsize=(7.2, 4.0), constrained_layout=True)
    x = np.arange(len(instances))
    for alg in ALGOS:
        y = [summary["results"][name][alg]["mean_memory_kb"] for name in instances]
        color, marker, ls = STYLE[alg]
        ax.plot(x, y, color=color, marker=marker, linestyle=ls, label=LABEL[alg], linewidth=1.4)
    ax.set_xticks(x)
    ax.set_xticklabels(instances)
    ax.set_xlabel("Instance")
    ax.set_ylabel("Mean peak traced memory (KiB)")
    ax.set_title("Peak memory of each algorithm")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    fig.savefig(FIGURES / "fig5_memory.png", dpi=160)
    plt.close(fig)


def make_all(results_dir=RESULTS):
    global RESULTS, FIGURES
    RESULTS = Path(results_dir)
    FIGURES = RESULTS / "figures"
    FIGURES.mkdir(parents=True, exist_ok=True)
    summary = load()
    instances = summary["protocol"]["instances"]
    plot_cost(summary, instances)
    plot_time(summary, instances)
    plot_tight_backtracking(summary)
    plot_improvements(summary, instances)
    plot_memory(summary, instances)
    print("Figures written to", FIGURES)


if __name__ == "__main__":
    make_all()
