#!/usr/bin/env python3
"""Small command line program for the simplified timetabling project.

Commands:
    python3 main.py generate
    python3 main.py test
    python3 main.py experiments
    python3 main.py plots
    python3 main.py demo --instance medium
    python3 main.py infeasible
    python3 main.py all
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plots
from algorithms import ALGORITHM_NAMES, best_greedy_start, run_algorithm
from experiments import RESULTS_DIR, STEPS, TIME_LIMIT, run_all
from timetable_model import (
    DATASET_DIR,
    Instance,
    evaluate,
    generate_all,
    schedule_text,
    validate,
    validation_text,
)


def find_instance(arg):
    path = Path(arg)
    if not path.exists():
        if (DATASET_DIR / arg).exists():
            path = DATASET_DIR / arg
        elif (DATASET_DIR / f"{arg}.json").exists():
            path = DATASET_DIR / f"{arg}.json"
    if not path.exists():
        raise SystemExit(f"instance not found: {arg}")
    return Instance.load(path)


def format_result_line(res):
    cost = f"{res.cost:.2f}" if res.cost is not None else "-"
    extra = ""
    if res.info.get("backtracks") is not None:
        extra += f" backtracks={res.info['backtracks']}"
    if res.info.get("prunes") is not None:
        extra += f" prunes={res.info['prunes']}"
    if res.info.get("accepted") is not None:
        extra += f" accepted={res.info['accepted']}"
    if res.info.get("proven_infeasible"):
        extra += " proven_infeasible"
    return (
        f"{res.name:22s} {res.status:8s} cost={cost:>9s} "
        f"time={res.time_sec:7.4f}s nodes={res.nodes}{extra}"
    )


def cmd_generate(args):
    generate_all(DATASET_DIR)


def cmd_test(args):
    return subprocess.run([sys.executable, str(ROOT / "tests.py")]).returncode


def cmd_experiments(args):
    run_all()


def cmd_plots(args):
    plots.make_all()


def cmd_demo(args):
    inst = find_instance(args.instance)
    st = inst.stats()
    print(
        f"Instance {inst.name}: {st['sessions']} sessions, {st['slots']} slots, "
        f"{st['rooms']} rooms, {st['instructors']} instructors, {st['groups']} groups, "
        f"occupancy {st['occupancy_pct']:.1f}%"
    )
    found = best_greedy_start(inst)
    start = (found[0], found[1]) if found is not None else None
    results = []
    for alg in ALGORITHM_NAMES:
        res = run_algorithm(
            inst,
            alg,
            seed=args.seed,
            time_limit=args.time_limit,
            steps=args.steps,
            start=start if alg in ("Hill-Climbing", "Simulated-Annealing") else None,
        )
        results.append(res)
        print(" ", format_result_line(res))

    feasible = [r for r in results if r.feasible]
    if not feasible:
        print("No feasible timetable was found.")
        return
    best = min(feasible, key=lambda r: r.cost)
    print(f"\nBest timetable: {best.name}, cost = {best.cost:.2f}")
    check = validate(inst, best.slot, best.room)
    print("Hard constraints:", validation_text(check))
    bd = evaluate(inst, best.slot, best.room)
    print(
        "Cost breakdown: total={total:.2f} slot={slot:.2f} gaps={gap:.2f} "
        "utilization={utilization:.2f} day_balance={day_balance:.2f}".format(**bd)
    )
    if args.show_timetable:
        print()
        print(schedule_text(inst, best.slot, best.room))


def cmd_infeasible(args):
    inst = find_instance("infeasible")
    print("Infeasible instance: 5 lab sessions, 1 lab room, 4 slots, one group")
    for alg in ["Greedy-Naive", "Greedy-MCF", "Backtracking-Naive", "Backtracking-MRV-FC"]:
        res = run_algorithm(inst, alg, time_limit=2.0)
        note = ""
        if res.info.get("proven_infeasible"):
            note = " (search exhausted: no feasible timetable exists)"
        elif res.info.get("stuck_session") is not None:
            note = f" (stuck after scheduling {res.info.get('scheduled', 0)} sessions)"
        print(f"  {res.name:22s} status={res.status:8s} nodes={res.nodes}{note}")


def cmd_all(args):
    generate_all(DATASET_DIR)
    run_all()
    plots.make_all()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Simplified university timetabling project")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("generate")
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser("test")
    p.set_defaults(func=cmd_test)

    p = sub.add_parser("experiments")
    p.set_defaults(func=cmd_experiments)

    p = sub.add_parser("plots")
    p.set_defaults(func=cmd_plots)

    p = sub.add_parser("demo")
    p.add_argument("--instance", default="medium")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--time-limit", type=float, default=TIME_LIMIT)
    p.add_argument("--steps", type=int, default=STEPS)
    p.add_argument("--no-timetable", action="store_true")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("infeasible")
    p.set_defaults(func=cmd_infeasible)

    p = sub.add_parser("all")
    p.set_defaults(func=cmd_all)

    args = parser.parse_args(argv)
    if getattr(args, "no_timetable", False):
        args.show_timetable = False
    elif args.command == "demo":
        args.show_timetable = True
    result = args.func(args)
    return result if isinstance(result, int) else 0


if __name__ == "__main__":
    raise SystemExit(main())
