"""Run the experiments on all datasets and write CSV, JSON and Markdown tables."""

from __future__ import annotations

import csv
import json
import statistics
import tracemalloc
from pathlib import Path
from time import perf_counter

from algorithms import ALGORITHM_NAMES, best_greedy_start, run_algorithm
from timetable_model import Instance

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "datasets"
RESULTS_DIR = ROOT / "results"

INSTANCE_NAMES = ["small", "medium", "large", "xlarge", "tight"]
DETERMINISTIC = ["Greedy-Naive", "Greedy-MCF", "Backtracking-Naive", "Backtracking-MRV-FC"]
STOCHASTIC = ["Hill-Climbing", "Simulated-Annealing"]

SEEDS = [0, 1, 2]
TIME_LIMIT = 2.0
STEPS = 20000


def run_all(results_dir=RESULTS_DIR, data_dir=DATA_DIR):
    results_dir = Path(results_dir)
    data_dir = Path(data_dir)
    results_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    instances = {}
    for name in INSTANCE_NAMES:
        inst = Instance.load(data_dir / f"{name}.json")
        instances[name] = inst.stats()
        found = best_greedy_start(inst)
        start = (found[0], found[1]) if found is not None else None
        for alg in ALGORITHM_NAMES:
            seeds = SEEDS if alg in STOCHASTIC else [0]
            for seed in seeds:
                tracemalloc.start()
                t0 = perf_counter()
                res = run_algorithm(
                    inst,
                    alg,
                    seed=seed,
                    time_limit=TIME_LIMIT,
                    steps=STEPS,
                    start=start if alg in STOCHASTIC else None,
                )
                elapsed = perf_counter() - t0
                _, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()

                row = {
                    "instance": name,
                    "algorithm": alg,
                    "seed": seed,
                    "status": res.status,
                    "feasible": int(res.feasible),
                    "cost": res.cost,
                    "time_sec": elapsed,
                    "memory_kb": peak / 1024.0,
                    "nodes": res.nodes,
                    "backtracks": res.info.get("backtracks", ""),
                    "prunes": res.info.get("prunes", ""),
                    "accepted": res.info.get("accepted", ""),
                    "start_cost": res.info.get("start_cost", ""),
                    "proven_infeasible": int(bool(res.info.get("proven_infeasible", False))),
                }
                rows.append(row)
                cost_text = f"{res.cost:.2f}" if res.cost is not None else "-"
                print(
                    f"{name:7s} {alg:22s} seed={seed} status={res.status:8s} "
                    f"cost={cost_text:>8s} time={elapsed:6.3f}s mem={peak / 1024:7.1f} KiB nodes={res.nodes}"
                )

    # save raw runs
    csv_path = results_dir / "runs.csv"
    fieldnames = list(rows[0].keys())
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "protocol": {
            "instances": INSTANCE_NAMES,
            "seeds": SEEDS,
            "time_limit_sec": TIME_LIMIT,
            "steps": STEPS,
            "stochastic": STOCHASTIC,
            "deterministic": DETERMINISTIC,
        },
        "instances": instances,
        "results": {},
    }
    for name in INSTANCE_NAMES:
        summary["results"][name] = {}
        for alg in ALGORITHM_NAMES:
            runs = [r for r in rows if r["instance"] == name and r["algorithm"] == alg]
            good = [r for r in runs if r["feasible"]]
            costs = [r["cost"] for r in good]
            times = [r["time_sec"] for r in runs]
            mems = [r["memory_kb"] for r in runs]
            statuses = sorted({r["status"] for r in runs})
            outcome = "feasible"
            if len(good) == 0:
                outcome = statuses[0]
            elif len(good) < len(runs):
                outcome = "mixed"
            entry = {
                "runs": len(runs),
                "feasible_runs": len(good),
                "outcome": outcome,
                "mean_cost": statistics.mean(costs) if costs else None,
                "std_cost": statistics.stdev(costs) if len(costs) > 1 else 0.0,
                "best_cost": min(costs) if costs else None,
                "mean_time": statistics.mean(times),
                "mean_memory_kb": statistics.mean(mems),
                "mean_nodes": statistics.mean([r["nodes"] for r in runs]),
                "max_nodes": max(r["nodes"] for r in runs),
                "mean_backtracks": statistics.mean(
                    [r["backtracks"] for r in runs if r["backtracks"] != ""]
                )
                if any(r["backtracks"] != "" for r in runs)
                else None,
                "start_cost": good[0]["start_cost"] if good else None,
            }
            summary["results"][name][alg] = entry

    with (results_dir / "summary.json").open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    write_tables(summary, results_dir / "tables.md")
    return summary


def _fmt_cost(entry):
    if entry["mean_cost"] is None:
        return "-"
    if entry["feasible_runs"] > 1:
        return f"{entry['mean_cost']:.2f} +/- {entry['std_cost']:.2f}"
    return f"{entry['mean_cost']:.2f}"


def write_tables(summary, path):
    lines = []
    lines.append("### Instances\n")
    lines.append("| Instance | Days x Periods | Slots | Rooms | Sessions | Instructors | Groups | Occupancy | Conflict edges | Max group load |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for name in INSTANCE_NAMES:
        st = summary["instances"][name]
        lines.append(
            f"| {name} | {st['days']} x {st['periods']} | {st['slots']} | {st['rooms']} | "
            f"{st['sessions']} | {st['instructors']} | {st['groups']} | {st['occupancy_pct']:.1f}% | "
            f"{st['edges']} | {st['max_group_load']}/{st['slots']} |"
        )

    lines.append("\n### Cost (mean +/- std for stochastic algorithms, single run otherwise)\n")
    lines.append("| Algorithm | " + " | ".join(INSTANCE_NAMES) + " |")
    lines.append("|---|" + "|".join(["---"] * len(INSTANCE_NAMES)) + "|")
    for alg in ALGORITHM_NAMES:
        cells = [_fmt_cost(summary["results"][name][alg]) for name in INSTANCE_NAMES]
        lines.append(f"| {alg} | " + " | ".join(cells) + " |")

    lines.append("\n### Time (mean seconds)\n")
    lines.append("| Algorithm | " + " | ".join(INSTANCE_NAMES) + " |")
    lines.append("|---|" + "|".join(["---"] * len(INSTANCE_NAMES)) + "|")
    for alg in ALGORITHM_NAMES:
        cells = [f"{summary['results'][name][alg]['mean_time']:.4f}" for name in INSTANCE_NAMES]
        lines.append(f"| {alg} | " + " | ".join(cells) + " |")

    lines.append("\n### Peak traced memory (mean KiB)\n")
    lines.append("| Algorithm | " + " | ".join(INSTANCE_NAMES) + " |")
    lines.append("|---|" + "|".join(["---"] * len(INSTANCE_NAMES)) + "|")
    for alg in ALGORITHM_NAMES:
        cells = [f"{summary['results'][name][alg]['mean_memory_kb']:.1f}" for name in INSTANCE_NAMES]
        lines.append(f"| {alg} | " + " | ".join(cells) + " |")

    lines.append("\n### Backtracking on the tight instance\n")
    lines.append("| Algorithm | Status | Mean nodes | Mean backtracks | Mean time (s) |")
    lines.append("|---|---|---|---|---|")
    for alg in ["Backtracking-Naive", "Backtracking-MRV-FC"]:
        e = summary["results"]["tight"][alg]
        lines.append(
            f"| {alg} | {e['outcome']} | {e['mean_nodes']:.0f} | {e['mean_backtracks']:.0f} | {e['mean_time']:.4f} |"
        )

    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run_all()
