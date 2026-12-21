"""Data model, objective function, validator, incremental schedule and generator.

Simple flat implementation used by the algorithms in ``algorithms.py``.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass
from pathlib import Path

ROOM_TYPES = ("lecture", "lab", "seminar")

DEFAULT_WEIGHTS = {
    "slot": 10.0,
    "gap_student": 10.0,
    "gap_instructor": 4.0,
    "utilization": 20.0,
    "day_balance": 12.0,
}

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@dataclass
class Room:
    id: int
    name: str
    room_type: str
    capacity: int

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "room_type": self.room_type,
            "capacity": self.capacity,
        }


@dataclass
class Session:
    id: int
    name: str
    course: str
    instructor: int
    groups: tuple[int, ...]
    enrollment: int
    room_type: str

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "course": self.course,
            "instructor": self.instructor,
            "groups": list(self.groups),
            "enrollment": self.enrollment,
            "room_type": self.room_type,
        }


class Instance:
    def __init__(
        self,
        name,
        days,
        periods,
        rooms,
        sessions,
        instructors,
        groups,
        slot_penalty,
        weights=None,
        meta=None,
    ):
        self.name = name
        self.days = int(days)
        self.periods = int(periods)
        self.D = self.days
        self.P = self.periods
        self.T = self.days * self.periods
        self.rooms = sorted(rooms, key=lambda r: r.id)
        self.sessions = sorted(sessions, key=lambda s: s.id)
        self.instructors = list(instructors)
        self.groups = list(groups)
        self.R = len(self.rooms)
        self.n = len(self.sessions)
        self.G = len(self.groups)
        self.I = len(self.instructors)
        self.w = dict(DEFAULT_WEIGHTS)
        if weights:
            self.w.update(weights)
        self.slot_penalty = [[float(x) for x in row] for row in slot_penalty]
        self.flat_pen = [
            self.slot_penalty[d][p] for d in range(self.days) for p in range(self.periods)
        ]
        self.meta = dict(meta or {})

        # courses
        self.course_names = sorted({s.course for s in self.sessions})
        course_id = {c: i for i, c in enumerate(self.course_names)}
        self.session_course = [course_id[s.course] for s in self.sessions]
        self.C = len(self.course_names)

        # rooms each session may use (capacity and type)
        self.compat = []
        for s in self.sessions:
            ok = [
                r.id
                for r in self.rooms
                if r.capacity >= s.enrollment
                and (s.room_type == "any" or r.room_type == s.room_type)
            ]
            if not ok:
                raise ValueError(f"session {s.id} has no compatible room")
            self.compat.append(ok)

        # group totals and balanced daily target
        self.group_total = [0] * self.G
        for s in self.sessions:
            for g in s.groups:
                self.group_total[g] += 1
        self.day_target = [
            (self.group_total[g] + self.days - 1) // self.days for g in range(self.G)
        ]

        # conflict degree of each session (used as a tie-breaker)
        self.degree = [0] * self.n
        for i in range(self.n):
            si = self.sessions[i]
            for j in range(i + 1, self.n):
                sj = self.sessions[j]
                if (
                    si.instructor == sj.instructor
                    or si.course == sj.course
                    or any(g in si.groups for g in sj.groups)
                ):
                    self.degree[i] += 1
                    self.degree[j] += 1

    # ------------------------------------------------------------------ naming
    def slot_label(self, t):
        d, p = divmod(t, self.periods)
        day = DAY_NAMES[d] if d < len(DAY_NAMES) else f"D{d + 1}"
        return f"{day}-P{p + 1}"

    def stats(self):
        type_count = {rt: 0 for rt in ROOM_TYPES}
        room_count = {rt: 0 for rt in ROOM_TYPES}
        for s in self.sessions:
            type_count[s.room_type] = type_count.get(s.room_type, 0) + 1
        for r in self.rooms:
            room_count[r.room_type] = room_count.get(r.room_type, 0) + 1
        return {
            "name": self.name,
            "days": self.days,
            "periods": self.periods,
            "slots": self.T,
            "rooms": self.R,
            "sessions": self.n,
            "courses": self.C,
            "instructors": self.I,
            "groups": self.G,
            "capacity": self.T * self.R,
            "occupancy_pct": 100.0 * self.n / (self.T * self.R) if self.T * self.R else 0.0,
            "room_types": room_count,
            "session_types": type_count,
            "max_group_load": max(self.group_total) if self.group_total else 0,
            "edges": sum(self.degree) // 2,
            "seed": self.meta.get("seed"),
            "description": self.meta.get("description", ""),
        }

    # ------------------------------------------------------------ serialisation
    def to_dict(self):
        return {
            "name": self.name,
            "days": self.days,
            "periods": self.periods,
            "rooms": [r.to_dict() for r in self.rooms],
            "sessions": [s.to_dict() for s in self.sessions],
            "instructors": self.instructors,
            "groups": self.groups,
            "slot_penalty": self.slot_penalty,
            "weights": self.w,
            "meta": self.meta,
        }

    @classmethod
    def from_dict(cls, data):
        rooms = [Room(**r) for r in data["rooms"]]
        sessions = [
            Session(
                id=int(s["id"]),
                name=s["name"],
                course=s["course"],
                instructor=int(s["instructor"]),
                groups=tuple(int(g) for g in s["groups"]),
                enrollment=int(s["enrollment"]),
                room_type=s["room_type"],
            )
            for s in data["sessions"]
        ]
        return cls(
            name=data["name"],
            days=data["days"],
            periods=data["periods"],
            rooms=rooms,
            sessions=sessions,
            instructors=data["instructors"],
            groups=data["groups"],
            slot_penalty=data["slot_penalty"],
            weights=data.get("weights"),
            meta=data.get("meta", {}),
        )

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=1)
        return path

    @classmethod
    def load(cls, path):
        with Path(path).open("r", encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))


# --------------------------------------------------------------------------- #
# Objective components
# --------------------------------------------------------------------------- #
def gaps(mask):
    """Number of empty periods between the first and last set period bit."""
    if mask == 0:
        return 0
    low = (mask & -mask).bit_length() - 1
    high = mask.bit_length() - 1
    return (high - low + 1) - mask.bit_count()


def overload(count, target):
    extra = count - target
    return float(extra * extra) if extra > 0 else 0.0


def waste(inst, s, r):
    cap = inst.rooms[r].capacity
    enrol = inst.sessions[s].enrollment
    return max(0.0, (cap - enrol) / cap)


def make_slot_penalty(days, periods):
    """Simple fixed penalty matrix: early morning, late afternoon and Friday late."""
    matrix = []
    for d in range(days):
        row = []
        for p in range(periods):
            value = 0.0
            if p == 0:
                value += 0.5
            if p == periods - 1:
                value += 0.8
            elif p == periods - 2:
                value += 0.25
            if d == days - 1:
                value += 0.3
                if p >= periods - 2:
                    value += 1.0
            row.append(round(value, 3))
        matrix.append(row)
    return matrix


def evaluate(inst, slot, room):
    """Evaluate the weighted objective from scratch for a complete assignment."""
    c_slot = 0.0
    c_util = 0.0
    group_masks = [[0] * inst.days for _ in range(inst.G)]
    group_counts = [[0] * inst.days for _ in range(inst.G)]
    instr_masks = [[0] * inst.days for _ in range(inst.I)]

    for s in range(inst.n):
        t = slot[s]
        r = room[s]
        if t is None or t < 0 or r is None or r < 0:
            raise ValueError(f"session {s} is not assigned")
        sess = inst.sessions[s]
        d, p = divmod(t, inst.periods)
        bit = 1 << p
        c_slot += inst.w["slot"] * inst.flat_pen[t]
        c_util += inst.w["utilization"] * waste(inst, s, r)
        for g in sess.groups:
            group_masks[g][d] |= bit
            group_counts[g][d] += 1
        instr_masks[sess.instructor][d] |= bit

    c_gap_s = 0.0
    c_day = 0.0
    for g in range(inst.G):
        target = inst.day_target[g]
        for d in range(inst.days):
            c_gap_s += inst.w["gap_student"] * gaps(group_masks[g][d])
            c_day += inst.w["day_balance"] * overload(group_counts[g][d], target)
    c_gap_i = 0.0
    for i in range(inst.I):
        for d in range(inst.days):
            c_gap_i += inst.w["gap_instructor"] * gaps(instr_masks[i][d])

    total = c_slot + c_util + c_gap_s + c_gap_i + c_day
    return {
        "slot": c_slot,
        "gap_student": c_gap_s,
        "gap_instructor": c_gap_i,
        "gap": c_gap_s + c_gap_i,
        "utilization": c_util,
        "day_balance": c_day,
        "total": total,
    }


def validate(inst, slot, room):
    """Check all hard constraints from scratch (independent of Schedule)."""
    counts = {
        "unscheduled": 0,
        "out_of_range": 0,
        "instructor_conflicts": 0,
        "room_conflicts": 0,
        "group_conflicts": 0,
        "course_conflicts": 0,
        "capacity_violations": 0,
        "type_violations": 0,
    }
    details = []
    seen_instr = {}
    seen_room = {}
    seen_group = {}
    seen_course = {}

    def add(kind, text):
        counts[kind] += 1
        if len(details) < 10:
            details.append(text)

    scheduled = 0
    for s in range(inst.n):
        t = slot[s]
        r = room[s]
        if t is None or t < 0 or r is None or r < 0:
            counts["unscheduled"] += 1
            continue
        if t >= inst.T or r >= inst.R:
            counts["out_of_range"] += 1
            continue
        scheduled += 1
        sess = inst.sessions[s]
        rm = inst.rooms[r]

        key = (t, sess.instructor)
        if key in seen_instr:
            add("instructor_conflicts", f"instructor {sess.instructor} busy at slot {t} for sessions {seen_instr[key]},{s}")
        seen_instr[key] = s

        key = (t, r)
        if key in seen_room:
            add("room_conflicts", f"room {rm.name} used twice at slot {t} by sessions {seen_room[key]},{s}")
        seen_room[key] = s

        for g in sess.groups:
            key = (t, g)
            if key in seen_group:
                add("group_conflicts", f"group {g} busy at slot {t} for sessions {seen_group[key]},{s}")
            seen_group[key] = s

        key = (t, inst.session_course[s])
        if key in seen_course:
            add("course_conflicts", f"course {sess.course} overlaps at slot {t}")
        seen_course[key] = s

        if rm.capacity < sess.enrollment:
            add("capacity_violations", f"session {s} enrol {sess.enrollment} > room {rm.name} cap {rm.capacity}")
        if sess.room_type != "any" and rm.room_type != sess.room_type:
            add("type_violations", f"session {s} needs {sess.room_type} but room {rm.name} is {rm.room_type}")

    feasible = scheduled == inst.n and all(v == 0 for v in counts.values())
    return {"feasible": feasible, "scheduled": scheduled, "counts": counts, "details": details}


def validation_text(result):
    if result["feasible"]:
        return f"feasible ({result['scheduled']} sessions, no violations)"
    bad = ", ".join(f"{k}={v}" for k, v in result["counts"].items() if v)
    return f"infeasible ({bad})"


# --------------------------------------------------------------------------- #
# Incremental schedule used by all algorithms
# --------------------------------------------------------------------------- #
class Schedule:
    """Mutable assignment with simple conflict tables and incremental cost."""

    def __init__(self, inst):
        self.inst = inst
        T = inst.T
        self.slot = [-1] * inst.n
        self.room = [-1] * inst.n
        self.assigned = 0
        self.instr_busy = [[False] * T for _ in range(inst.I)]
        self.group_busy = [[False] * T for _ in range(inst.G)]
        self.course_busy = [[False] * T for _ in range(inst.C)]
        self.room_busy = [[False] * T for _ in range(inst.R)]
        self.group_mask = [[0] * inst.days for _ in range(inst.G)]
        self.group_count = [[0] * inst.days for _ in range(inst.G)]
        self.instr_mask = [[0] * inst.days for _ in range(inst.I)]
        self.c_slot = 0.0
        self.c_util = 0.0
        self.c_gap_s = 0.0
        self.c_gap_i = 0.0
        self.c_day = 0.0

    @property
    def total(self):
        return self.c_slot + self.c_util + self.c_gap_s + self.c_gap_i + self.c_day

    def breakdown(self):
        return {
            "slot": self.c_slot,
            "gap_student": self.c_gap_s,
            "gap_instructor": self.c_gap_i,
            "gap": self.c_gap_s + self.c_gap_i,
            "utilization": self.c_util,
            "day_balance": self.c_day,
            "total": self.total,
        }

    def can_place(self, s, t, r):
        inst = self.inst
        sess = inst.sessions[s]
        if r not in inst.compat[s]:
            return False
        if self.room_busy[r][t] or self.instr_busy[sess.instructor][t]:
            return False
        if self.course_busy[inst.session_course[s]][t]:
            return False
        for g in sess.groups:
            if self.group_busy[g][t]:
                return False
        return True

    def place(self, s, t, r):
        inst = self.inst
        if self.slot[s] != -1:
            raise ValueError(f"session {s} already placed")
        if not self.can_place(s, t, r):
            raise ValueError(f"cannot place session {s} at slot {t}, room {r}")
        sess = inst.sessions[s]
        d, p = divmod(t, inst.periods)
        bit = 1 << p

        delta_gap_s = 0
        delta_day = 0.0
        for g in sess.groups:
            m = self.group_mask[g][d]
            cnt = self.group_count[g][d]
            old_gap = gaps(m)
            old_ov = overload(cnt, inst.day_target[g])
            new_mask = m | bit
            self.group_mask[g][d] = new_mask
            self.group_count[g][d] = cnt + 1
            delta_gap_s += gaps(new_mask) - old_gap
            delta_day += overload(cnt + 1, inst.day_target[g]) - old_ov

        i = sess.instructor
        m = self.instr_mask[i][d]
        new_mask = m | bit
        self.instr_mask[i][d] = new_mask
        delta_gap_i = gaps(new_mask) - gaps(m)

        self.c_gap_s += inst.w["gap_student"] * delta_gap_s
        self.c_gap_i += inst.w["gap_instructor"] * delta_gap_i
        self.c_day += inst.w["day_balance"] * delta_day
        self.c_slot += inst.w["slot"] * inst.flat_pen[t]
        self.c_util += inst.w["utilization"] * waste(inst, s, r)

        self.instr_busy[i][t] = True
        self.course_busy[inst.session_course[s]][t] = True
        for g in sess.groups:
            self.group_busy[g][t] = True
        self.room_busy[r][t] = True
        self.slot[s] = t
        self.room[s] = r
        self.assigned += 1

    def remove(self, s):
        inst = self.inst
        t = self.slot[s]
        r = self.room[s]
        if t == -1:
            raise ValueError(f"session {s} is not placed")
        sess = inst.sessions[s]
        d, p = divmod(t, inst.periods)
        bit = 1 << p

        delta_gap_s = 0
        delta_day = 0.0
        for g in sess.groups:
            m = self.group_mask[g][d]
            cnt = self.group_count[g][d]
            old_gap = gaps(m)
            old_ov = overload(cnt, inst.day_target[g])
            new_mask = m & ~bit
            self.group_mask[g][d] = new_mask
            self.group_count[g][d] = cnt - 1
            delta_gap_s += gaps(new_mask) - old_gap
            delta_day += overload(cnt - 1, inst.day_target[g]) - old_ov

        i = sess.instructor
        m = self.instr_mask[i][d]
        new_mask = m & ~bit
        self.instr_mask[i][d] = new_mask
        delta_gap_i = gaps(new_mask) - gaps(m)

        self.c_gap_s += inst.w["gap_student"] * delta_gap_s
        self.c_gap_i += inst.w["gap_instructor"] * delta_gap_i
        self.c_day += inst.w["day_balance"] * delta_day
        self.c_slot -= inst.w["slot"] * inst.flat_pen[t]
        self.c_util -= inst.w["utilization"] * waste(inst, s, r)

        self.instr_busy[i][t] = False
        self.course_busy[inst.session_course[s]][t] = False
        for g in sess.groups:
            self.group_busy[g][t] = False
        self.room_busy[r][t] = False
        self.slot[s] = -1
        self.room[s] = -1
        self.assigned -= 1


def schedule_from_arrays(inst, slot, room):
    sched = Schedule(inst)
    for s in range(inst.n):
        if slot[s] != -1:
            sched.place(s, slot[s], room[s])
    return sched


def feasible_placements(inst, sched, s):
    """Yield (slot, room) pairs where session s can currently be placed."""
    sess = inst.sessions[s]
    comp = inst.compat[s]
    course = inst.session_course[s]
    for t in range(inst.T):
        if sched.instr_busy[sess.instructor][t] or sched.course_busy[course][t]:
            continue
        group_blocked = False
        for g in sess.groups:
            if sched.group_busy[g][t]:
                group_blocked = True
                break
        if group_blocked:
            continue
        for r in comp:
            if not sched.room_busy[r][t]:
                yield t, r


def count_placements(inst, sched, s):
    sess = inst.sessions[s]
    comp = inst.compat[s]
    course = inst.session_course[s]
    count = 0
    for t in range(inst.T):
        if sched.instr_busy[sess.instructor][t] or sched.course_busy[course][t]:
            continue
        group_blocked = False
        for g in sess.groups:
            if sched.group_busy[g][t]:
                group_blocked = True
                break
        if group_blocked:
            continue
        for r in comp:
            if not sched.room_busy[r][t]:
                count += 1
    return count


def schedule_text(inst, slot, room):
    """Plain text timetable: one block per day, rows = rooms, columns = periods."""
    lines = []
    for d in range(inst.days):
        lines.append(f"Day {d + 1} ({DAY_NAMES[d] if d < len(DAY_NAMES) else d})")
        header = "Room".ljust(12)
        for p in range(inst.periods):
            header += f"P{p + 1:<11}"
        lines.append(header)
        for rm in inst.rooms:
            row = rm.name.ljust(12)
            for p in range(inst.periods):
                t = d * inst.periods + p
                text = "-"
                for s in range(inst.n):
                    if slot[s] == t and room[s] == rm.id:
                        text = inst.sessions[s].name
                        break
                row += f"{text[:11]:<12}"
            lines.append(row)
        lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Deterministic synthetic instance generator (planted feasible)
# --------------------------------------------------------------------------- #
def _build_candidate(name, days, periods, room_caps, n_sessions, n_instructors, n_groups, seed, pair_prob, elective_prob):
    rng = random.Random(seed)
    rooms = []
    prefix = {"lecture": "LH", "lab": "LAB", "seminar": "SEM"}
    rid = 0
    for rt in ROOM_TYPES:
        for k, cap in enumerate(room_caps.get(rt, []), start=1):
            rooms.append(Room(rid, f"{prefix[rt]}-{k}", rt, int(cap)))
            rid += 1

    total_rooms = len(rooms)
    n_lec = int(round(n_sessions * len(room_caps.get("lecture", [])) / total_rooms))
    n_lab = int(round(n_sessions * len(room_caps.get("lab", [])) / total_rooms))
    n_sem = n_sessions - n_lec - n_lab
    pool = ["lecture"] * n_lec + ["lab"] * n_lab + ["seminar"] * n_sem
    rng.shuffle(pool)

    raw = []
    i = 0
    cno = 0
    tag = {"lecture": "L", "lab": "LAB", "seminar": "S"}
    while i < n_sessions:
        size = 2 if (i + 1 < n_sessions and rng.random() < pair_prob) else 1
        instr = rng.randrange(n_instructors)
        primary = rng.randrange(n_groups)
        groups = [primary]
        if n_groups > 1 and rng.random() < elective_prob:
            other = rng.randrange(n_groups - 1)
            if other >= primary:
                other += 1
            groups.append(other)
        groups = tuple(sorted(groups))
        course = f"C{cno + 1:03d}"
        cno += 1
        for k in range(size):
            rt = pool[i + k]
            cap = rng.choice(room_caps[rt])
            lo = max(1, int(math.ceil(0.45 * cap)))
            enrol = rng.randint(lo, cap)
            raw.append(
                {
                    "course": course,
                    "name": f"{course}-{tag[rt]}{k + 1}",
                    "instructor": instr,
                    "groups": groups,
                    "room_type": rt,
                    "enrollment": enrol,
                }
            )
        i += size

    rng.shuffle(raw)
    sessions = [
        Session(
            id=idx,
            name=x["name"],
            course=x["course"],
            instructor=x["instructor"],
            groups=x["groups"],
            enrollment=x["enrollment"],
            room_type=x["room_type"],
        )
        for idx, x in enumerate(raw)
    ]
    inst = Instance(
        name=name,
        days=days,
        periods=periods,
        rooms=rooms,
        sessions=sessions,
        instructors=[f"I{k + 1:02d}" for k in range(n_instructors)],
        groups=[f"G{k + 1:02d}" for k in range(n_groups)],
        slot_penalty=make_slot_penalty(days, periods),
        meta={"seed": seed},
    )
    return inst


def _plant(inst, rng):
    sched = Schedule(inst)
    left = set(range(inst.n))
    while left:
        best_s = None
        best_key = None
        for s in left:
            c = count_placements(inst, sched, s)
            if c == 0:
                return None
            key = (c, rng.random())
            if best_key is None or key < best_key:
                best_key = key
                best_s = s
        options = list(feasible_placements(inst, sched, best_s))
        t, r = rng.choice(options)
        sched.place(best_s, t, r)
        left.remove(best_s)
    return sched


def generate_instance(name, days, periods, room_caps, n_sessions, n_instructors, n_groups, seed, description="", attempts=60):
    """Generate an instance for which the planted construction finds a feasible schedule."""
    for attempt in range(1, attempts + 1):
        inst = _build_candidate(name, days, periods, room_caps, n_sessions, n_instructors, n_groups, seed, 0.35, 0.10)
        prng = random.Random(seed * 1009 + attempt * 9176)
        sched = _plant(inst, prng)
        if sched is not None:
            vr = validate(inst, sched.slot, sched.room)
            if vr["feasible"]:
                inst.meta["description"] = description
                inst.meta["planted_attempts"] = attempt
                return inst
    raise RuntimeError(f"could not generate a feasible instance for {name}")


INSTANCE_CONFIGS = [
    dict(
        name="small",
        days=5,
        periods=4,
        room_caps={"lecture": [60, 45], "lab": [24], "seminar": [25]},
        n_sessions=20,
        n_instructors=5,
        n_groups=3,
        seed=11,
        description="20 sessions, 5x4 slots, 4 rooms",
    ),
    dict(
        name="medium",
        days=5,
        periods=5,
        room_caps={"lecture": [100, 80, 60, 45], "lab": [30, 22], "seminar": [32, 24]},
        n_sessions=50,
        n_instructors=9,
        n_groups=5,
        seed=22,
        description="50 sessions, 5x5 slots, 8 rooms",
    ),
    dict(
        name="large",
        days=5,
        periods=6,
        room_caps={"lecture": [110, 90, 75, 60, 45], "lab": [32, 25, 18], "seminar": [35, 27]},
        n_sessions=85,
        n_instructors=14,
        n_groups=7,
        seed=33,
        description="85 sessions, 5x6 slots, 10 rooms",
    ),
    dict(
        name="xlarge",
        days=5,
        periods=7,
        room_caps={"lecture": [120, 100, 85, 70, 55, 42], "lab": [34, 27, 21], "seminar": [36, 29, 22]},
        n_sessions=130,
        n_instructors=20,
        n_groups=9,
        seed=44,
        description="130 sessions, 5x7 slots, 12 rooms",
    ),
    dict(
        name="tight",
        days=5,
        periods=5,
        room_caps={"lecture": [100, 80, 60, 45], "lab": [30, 22], "seminar": [32, 24]},
        n_sessions=164,
        n_instructors=16,
        n_groups=10,
        seed=2,
        description="164 sessions, 5x5 slots, 8 rooms (82% room-slot occupancy)",
    ),
]

DATASET_DIR = Path(__file__).resolve().parent / "datasets"


def make_infeasible_instance():
    """5 lab sessions of one group, one lab room, only 4 slots: no solution exists."""
    rooms = [Room(0, "LAB-1", "lab", 24), Room(1, "LH-1", "lecture", 30)]
    sessions = [
        Session(
            id=i,
            name=f"C{i + 1:03d}-LAB1",
            course=f"C{i + 1:03d}",
            instructor=i % 2,
            groups=(0,),
            enrollment=18 + i,
            room_type="lab",
        )
        for i in range(5)
    ]
    return Instance(
        name="infeasible",
        days=2,
        periods=2,
        rooms=rooms,
        sessions=sessions,
        instructors=["I01", "I02"],
        groups=["G01"],
        slot_penalty=make_slot_penalty(2, 2),
        meta={"description": "5 lab sessions of one group in 4 slots with only one lab room"},
    )


def generate_all(out_dir=DATASET_DIR):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for cfg in INSTANCE_CONFIGS:
        cfg = dict(cfg)
        name = cfg.pop("name")
        inst = generate_instance(name=name, **cfg)
        path = inst.save(out_dir / f"{name}.json")
        paths.append(path)
        st = inst.stats()
        print(
            f"{name:7s} sessions={st['sessions']:3d} slots={st['slots']:2d} rooms={st['rooms']:2d} "
            f"occupancy={st['occupancy_pct']:5.1f}% edges={st['edges']}"
        )
    inf = make_infeasible_instance()
    paths.append(inf.save(out_dir / "infeasible.json"))
    print("infeasible instance saved")
    return paths


if __name__ == "__main__":
    generate_all()
