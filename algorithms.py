"""Six simple timetabling algorithms.

Greedy:        greedy_naive (baseline), greedy_mcf (improved)
Backtracking:  backtracking_naive (baseline), backtracking_mrv (improved)
Local search:  hill_climbing (baseline), simulated_annealing (improved)
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from time import perf_counter

from timetable_model import (
    Schedule,
    count_placements,
    evaluate,
    feasible_placements,
    schedule_from_arrays,
    validate,
    validation_text,
)


@dataclass
class AlgorithmResult:
    name: str
    status: str  # feasible / failed / timeout
    feasible: bool
    cost: float | None
    breakdown: dict | None
    slot: list | None
    room: list | None
    time_sec: float
    nodes: int = 0
    info: dict = field(default_factory=dict)


def _failed(name, time_sec, status="failed", nodes=0, info=None):
    return AlgorithmResult(name, status, False, None, None, None, None, time_sec, nodes, dict(info or {}))


def _make_result(name, inst, slot, room, time_sec, status="feasible", nodes=0, info=None):
    info = dict(info or {})
    check = validate(inst, slot, room)
    if not check["feasible"]:
        info["validation"] = validation_text(check)
        return _failed(name, time_sec, "failed", nodes, info)
    bd = evaluate(inst, slot, room)
    return AlgorithmResult(name, status, True, bd["total"], bd, list(slot), list(room), time_sec, nodes, info)


# --------------------------------------------------------------------------- #
# Greedy
# --------------------------------------------------------------------------- #
def greedy_naive(inst):
    """Process sessions in input order and take the first feasible placement."""
    t0 = perf_counter()
    sched = Schedule(inst)
    for s in range(inst.n):
        placed = False
        for t, r in feasible_placements(inst, sched, s):
            sched.place(s, t, r)
            placed = True
            break
        if not placed:
            dt = perf_counter() - t0
            return _failed(
                "Greedy-Naive",
                dt,
                info={"stuck_session": s, "scheduled": sched.assigned},
            )
    dt = perf_counter() - t0
    return _make_result("Greedy-Naive", inst, sched.slot, sched.room, dt, nodes=sched.assigned)


def greedy_mcf(inst):
    """Most-constrained-first greedy with cost-aware placement choice."""
    t0 = perf_counter()
    sched = Schedule(inst)
    left = set(range(inst.n))
    nodes = 0
    while left:
        best_s = None
        best_key = None
        for s in left:
            c = count_placements(inst, sched, s)
            if c == 0:
                dt = perf_counter() - t0
                return _failed(
                    "Greedy-MCF",
                    dt,
                    nodes=nodes,
                    info={"stuck_session": s, "scheduled": sched.assigned},
                )
            key = (c, -inst.degree[s], -inst.sessions[s].enrollment, s)
            if best_key is None or key < best_key:
                best_key = key
                best_s = s

        best_place = None
        best_delta = float("inf")
        for t, r in feasible_placements(inst, sched, best_s):
            before = sched.total
            sched.place(best_s, t, r)
            delta = sched.total - before
            sched.remove(best_s)
            if delta < best_delta - 1e-12:
                best_delta = delta
                best_place = (t, r)

        sched.place(best_s, best_place[0], best_place[1])
        left.remove(best_s)
        nodes += 1

    dt = perf_counter() - t0
    return _make_result("Greedy-MCF", inst, sched.slot, sched.room, dt, nodes=nodes)


# --------------------------------------------------------------------------- #
# Backtracking
# --------------------------------------------------------------------------- #
def backtracking_naive(inst, time_limit=2.0):
    """Chronological backtracking in fixed session order."""
    name = "Backtracking-Naive"
    t0 = perf_counter()
    deadline = t0 + time_limit
    sched = Schedule(inst)
    nodes = 0
    backtracks = 0
    timeout = False

    def rec(k):
        nonlocal nodes, backtracks, timeout
        if k == inst.n:
            return True
        if perf_counter() > deadline:
            timeout = True
            return False
        nodes += 1
        for t, r in feasible_placements(inst, sched, k):
            sched.place(k, t, r)
            if rec(k + 1):
                return True
            sched.remove(k)
            backtracks += 1
            if timeout:
                return False
        return False

    solved = rec(0)
    dt = perf_counter() - t0
    info = {"backtracks": backtracks, "time_limit": time_limit, "scheduled": sched.assigned}
    if solved:
        return _make_result(name, inst, sched.slot, sched.room, dt, nodes=nodes, info=info)
    if timeout:
        return _failed(name, dt, "timeout", nodes, {**info, "timed_out": True})
    return _failed(name, dt, "failed", nodes, {**info, "proven_infeasible": True})


def backtracking_mrv(inst, time_limit=2.0):
    """Backtracking with MRV variable choice, forward checking and cost-guided values."""
    name = "Backtracking-MRV-FC"
    t0 = perf_counter()
    deadline = t0 + time_limit
    sched = Schedule(inst)
    assigned = [False] * inst.n
    nodes = 0
    backtracks = 0
    prunes = 0
    timeout = False

    def select_variable():
        best_s = -1
        best_cnt = 0
        best_key = None
        for s in range(inst.n):
            if assigned[s]:
                continue
            c = count_placements(inst, sched, s)
            if c == 0:
                return s, 0
            key = (c, -inst.degree[s], -inst.sessions[s].enrollment, s)
            if best_key is None or key < best_key:
                best_key = key
                best_s = s
                best_cnt = c
        return best_s, best_cnt

    def has_any_placement(s):
        return next(feasible_placements(inst, sched, s), None) is not None

    def rec(remaining):
        nonlocal nodes, backtracks, prunes, timeout
        if remaining == 0:
            return True
        if perf_counter() > deadline:
            timeout = True
            return False
        nodes += 1
        s, cnt = select_variable()
        if cnt == 0:
            return False

        options = list(feasible_placements(inst, sched, s))
        scored = []
        for t, r in options:
            before = sched.total
            sched.place(s, t, r)
            delta = sched.total - before
            sched.remove(s)
            scored.append((delta, t, r))
        scored.sort()

        for _, t, r in scored:
            if perf_counter() > deadline:
                timeout = True
                return False
            sched.place(s, t, r)
            assigned[s] = True
            ok = True
            for u in range(inst.n):
                if not assigned[u] and not has_any_placement(u):
                    ok = False
                    break
            if ok:
                if rec(remaining - 1):
                    return True
            else:
                prunes += 1
            assigned[s] = False
            sched.remove(s)
            backtracks += 1
            if timeout:
                return False
        return False

    solved = rec(inst.n)
    dt = perf_counter() - t0
    info = {
        "backtracks": backtracks,
        "prunes": prunes,
        "time_limit": time_limit,
        "scheduled": sched.assigned,
    }
    if solved:
        return _make_result(name, inst, sched.slot, sched.room, dt, nodes=nodes, info=info)
    if timeout:
        return _failed(name, dt, "timeout", nodes, {**info, "timed_out": True})
    return _failed(name, dt, "failed", nodes, {**info, "proven_infeasible": True})


# --------------------------------------------------------------------------- #
# Local search
# --------------------------------------------------------------------------- #
def best_greedy_start(inst):
    """Best feasible schedule from greedy_naive and greedy_mcf (used as local-search start)."""
    r1 = greedy_naive(inst)
    r2 = greedy_mcf(inst)
    options = [r for r in (r1, r2) if r.feasible]
    if not options:
        return None
    best = min(options, key=lambda r: r.cost)
    return best.slot, best.room, best.name, best.cost


def _propose_move(sched, rng, tries=25):
    """Apply a random feasible-preserving move; return (undo, delta) or None."""
    inst = sched.inst
    n = inst.n
    for _ in range(tries):
        before = sched.total
        if rng.random() < 0.5:
            # relocate one session
            s = rng.randrange(n)
            old_t, old_r = sched.slot[s], sched.room[s]
            sched.remove(s)
            options = list(feasible_placements(inst, sched, s))
            if not options:
                sched.place(s, old_t, old_r)
                continue
            t, r = rng.choice(options)
            sched.place(s, t, r)
            return ("relocate", s, old_t, old_r), sched.total - before
        else:
            # swap the placements of two sessions
            s1, s2 = rng.sample(range(n), 2)
            t1, r1 = sched.slot[s1], sched.room[s1]
            t2, r2 = sched.slot[s2], sched.room[s2]
            if t1 == t2:
                continue
            sched.remove(s1)
            sched.remove(s2)
            if sched.can_place(s1, t2, r2) and sched.can_place(s2, t1, r1):
                sched.place(s1, t2, r2)
                sched.place(s2, t1, r1)
                return ("swap", s1, t1, r1, s2, t2, r2), sched.total - before
            sched.place(s1, t1, r1)
            sched.place(s2, t2, r2)
    return None


def _undo_move(sched, move):
    if move[0] == "relocate":
        _, s, t, r = move
        sched.remove(s)
        sched.place(s, t, r)
    else:
        _, s1, t1, r1, s2, t2, r2 = move
        sched.remove(s1)
        sched.remove(s2)
        sched.place(s1, t1, r1)
        sched.place(s2, t2, r2)


def _local_start(inst, start):
    if start is None:
        found = best_greedy_start(inst)
        if found is None:
            return None
        start = (found[0], found[1])
    return schedule_from_arrays(inst, start[0], start[1])


def hill_climbing(inst, start=None, seed=0, steps=20000):
    """Accept only moves that strictly lower the cost."""
    name = "Hill-Climbing"
    t0 = perf_counter()
    sched = _local_start(inst, start)
    if sched is None:
        return _failed(name, perf_counter() - t0, info={"reason": "no feasible start"})
    rng = random.Random(seed)
    start_cost = sched.total
    best_cost = sched.total
    best_slot = sched.slot.copy()
    best_room = sched.room.copy()
    accepted = 0

    for _ in range(steps):
        result = _propose_move(sched, rng)
        if result is None:
            continue
        move, delta = result
        if delta < -1e-9:
            accepted += 1
            if sched.total < best_cost - 1e-9:
                best_cost = sched.total
                best_slot = sched.slot.copy()
                best_room = sched.room.copy()
        else:
            _undo_move(sched, move)

    dt = perf_counter() - t0
    return _make_result(
        name,
        inst,
        best_slot,
        best_room,
        dt,
        info={"seed": seed, "steps": steps, "accepted": accepted, "start_cost": start_cost},
    )


def simulated_annealing(inst, start=None, seed=0, steps=20000, t_start=1.0, t_end=0.01):
    """Accept worse moves with probability exp(-delta / T), cooling geometrically."""
    name = "Simulated-Annealing"
    t0 = perf_counter()
    sched = _local_start(inst, start)
    if sched is None:
        return _failed(name, perf_counter() - t0, info={"reason": "no feasible start"})
    rng = random.Random(seed)
    start_cost = sched.total
    best_cost = sched.total
    best_slot = sched.slot.copy()
    best_room = sched.room.copy()
    accepted = 0
    accepted_worse = 0
    alpha = (t_end / t_start) ** (1.0 / max(1, steps - 1))
    temp = t_start

    for _ in range(steps):
        result = _propose_move(sched, rng)
        if result is not None:
            move, delta = result
            if delta <= 0 or rng.random() < math.exp(-delta / temp):
                accepted += 1
                if delta > 0:
                    accepted_worse += 1
                if sched.total < best_cost - 1e-9:
                    best_cost = sched.total
                    best_slot = sched.slot.copy()
                    best_room = sched.room.copy()
            else:
                _undo_move(sched, move)
        temp *= alpha

    dt = perf_counter() - t0
    return _make_result(
        name,
        inst,
        best_slot,
        best_room,
        dt,
        info={
            "seed": seed,
            "steps": steps,
            "accepted": accepted,
            "accepted_worse": accepted_worse,
            "start_cost": start_cost,
            "t_start": t_start,
            "t_end": t_end,
        },
    )


ALGORITHM_NAMES = [
    "Greedy-Naive",
    "Greedy-MCF",
    "Backtracking-Naive",
    "Backtracking-MRV-FC",
    "Hill-Climbing",
    "Simulated-Annealing",
]


def run_algorithm(inst, name, seed=0, time_limit=2.0, steps=20000, start=None):
    if name == "Greedy-Naive":
        return greedy_naive(inst)
    if name == "Greedy-MCF":
        return greedy_mcf(inst)
    if name == "Backtracking-Naive":
        return backtracking_naive(inst, time_limit=time_limit)
    if name == "Backtracking-MRV-FC":
        return backtracking_mrv(inst, time_limit=time_limit)
    if name == "Hill-Climbing":
        return hill_climbing(inst, start=start, seed=seed, steps=steps)
    if name == "Simulated-Annealing":
        return simulated_annealing(inst, start=start, seed=seed, steps=steps)
    raise ValueError(f"unknown algorithm {name}")
