"""Unit tests for the simplified timetable project (run: python3 tests.py)."""

from __future__ import annotations

import copy
import unittest
from pathlib import Path

from algorithms import (
    backtracking_mrv,
    backtracking_naive,
    best_greedy_start,
    greedy_mcf,
    greedy_naive,
    hill_climbing,
    simulated_annealing,
)
from timetable_model import (
    Instance,
    Schedule,
    evaluate,
    gaps,
    make_infeasible_instance,
    make_slot_penalty,
    overload,
    schedule_from_arrays,
    validate,
)

DATA = Path(__file__).resolve().parent / "datasets"


def load(name):
    return Instance.load(DATA / f"{name}.json")


class TestObjectiveAndValidator(unittest.TestCase):
    def test_gaps_and_overload(self):
        self.assertEqual(gaps(0), 0)
        self.assertEqual(gaps(0b111), 0)
        self.assertEqual(gaps(0b101), 1)
        self.assertEqual(gaps(0b1001), 2)
        self.assertEqual(overload(3, 3), 0.0)
        self.assertEqual(overload(5, 3), 4.0)

    def test_schedule_cost_matches_evaluate(self):
        inst = load("medium")
        res = greedy_mcf(inst)
        self.assertTrue(res.feasible)
        sched = schedule_from_arrays(inst, res.slot, res.room)
        ev = evaluate(inst, res.slot, res.room)
        for key in ("slot", "gap_student", "gap_instructor", "utilization", "day_balance", "total"):
            self.assertAlmostEqual(sched.breakdown()[key], ev[key], places=6)

    def test_assign_and_remove_restore_zero_cost(self):
        inst = load("small")
        sched = Schedule(inst)
        placed = []
        for s in range(inst.n):
            t, r = next(iter(_all_placements(inst, sched, s)))
            sched.place(s, t, r)
            placed.append(s)
        for s in reversed(placed):
            sched.remove(s)
        self.assertEqual(sched.assigned, 0)
        self.assertAlmostEqual(sched.total, 0.0, places=7)

    def test_validator_detects_violations(self):
        inst = load("small")
        res = greedy_mcf(inst)
        self.assertTrue(validate(inst, res.slot, res.room)["feasible"])

        # unscheduled session
        slot = list(res.slot)
        room = list(res.room)
        slot[0] = -1
        vr = validate(inst, slot, room)
        self.assertFalse(vr["feasible"])
        self.assertEqual(vr["counts"]["unscheduled"], 1)

        # same slot and room for two sessions
        slot = list(res.slot)
        room = list(res.room)
        slot[1] = slot[0]
        room[1] = room[0]
        vr = validate(inst, slot, room)
        self.assertFalse(vr["feasible"])
        self.assertGreater(vr["counts"]["room_conflicts"], 0)

        # wrong room type or too small room
        slot = list(res.slot)
        room = list(res.room)
        bad_room = None
        sess = inst.sessions[0]
        for r in inst.rooms:
            if r.room_type != sess.room_type or r.capacity < sess.enrollment:
                bad_room = r.id
                break
        if bad_room is not None:
            # choose a slot where no other room conflict matters
            occupied = {(slot[s], room[s]) for s in range(1, inst.n)}
            free_slot = next(t for t in range(inst.T) if (t, bad_room) not in occupied)
            slot[0] = free_slot
            room[0] = bad_room
            vr = validate(inst, slot, room)
            self.assertFalse(vr["feasible"])
            self.assertGreater(
                vr["counts"]["capacity_violations"] + vr["counts"]["type_violations"], 0
            )


def _all_placements(inst, sched, s):
    from timetable_model import feasible_placements

    return feasible_placements(inst, sched, s)


class TestAlgorithms(unittest.TestCase):
    def test_greedy_improvement(self):
        inst = load("medium")
        r1 = greedy_naive(inst)
        r2 = greedy_mcf(inst)
        self.assertTrue(r1.feasible and r2.feasible)
        self.assertTrue(validate(inst, r2.slot, r2.room)["feasible"])
        self.assertLess(r2.cost, r1.cost)

    def test_backtracking_variants_find_feasible(self):
        inst = load("small")
        r1 = backtracking_naive(inst, time_limit=2.0)
        r2 = backtracking_mrv(inst, time_limit=2.0)
        self.assertTrue(r1.feasible and r2.feasible)
        self.assertTrue(validate(inst, r1.slot, r1.room)["feasible"])
        self.assertTrue(validate(inst, r2.slot, r2.room)["feasible"])
        self.assertLessEqual(r2.cost, r1.cost)

    def test_tight_instance_phase_change(self):
        inst = load("tight")
        r_naive = greedy_naive(inst)
        r_mcf = greedy_mcf(inst)
        self.assertFalse(r_naive.feasible)  # naive greedy gets stuck
        self.assertTrue(r_mcf.feasible)
        r_bt = backtracking_naive(inst, time_limit=0.25)
        self.assertEqual(r_bt.status, "timeout")
        self.assertGreater(r_bt.nodes, inst.n)
        r_mrv = backtracking_mrv(inst, time_limit=2.0)
        self.assertTrue(r_mrv.feasible)
        self.assertEqual(r_mrv.nodes, inst.n)
        self.assertTrue(validate(inst, r_mrv.slot, r_mrv.room)["feasible"])

    def test_infeasible_instance_is_proven(self):
        inst = make_infeasible_instance()
        gn = greedy_naive(inst)
        self.assertFalse(gn.feasible)
        r1 = backtracking_naive(inst, time_limit=2.0)
        r2 = backtracking_mrv(inst, time_limit=2.0)
        self.assertEqual(r1.status, "failed")
        self.assertEqual(r2.status, "failed")
        self.assertTrue(r1.info.get("proven_infeasible"))
        self.assertTrue(r2.info.get("proven_infeasible"))
        self.assertLess(r2.nodes, r1.nodes)

    def test_local_search_feasible_and_not_worse(self):
        inst = load("medium")
        start = best_greedy_start(inst)
        start_pair = (start[0], start[1])
        start_cost = start[3]
        hc = hill_climbing(inst, start=start_pair, seed=0, steps=3000)
        sa = simulated_annealing(inst, start=start_pair, seed=0, steps=3000)
        for res in (hc, sa):
            self.assertTrue(res.feasible)
            self.assertTrue(validate(inst, res.slot, res.room)["feasible"])
            self.assertLessEqual(res.cost, start_cost + 1e-6)
        self.assertLess(sa.cost, start_cost)

    def test_sa_reproducible_with_seed(self):
        inst = load("small")
        a = simulated_annealing(inst, seed=7, steps=1000)
        b = simulated_annealing(inst, seed=7, steps=1000)
        self.assertAlmostEqual(a.cost, b.cost, places=9)

    def test_slot_penalty_shape(self):
        mat = make_slot_penalty(5, 4)
        self.assertEqual(len(mat), 5)
        self.assertTrue(all(len(row) == 4 for row in mat))


if __name__ == "__main__":
    unittest.main(verbosity=2)
