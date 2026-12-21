# University Timetable Scheduling: Course Project Report

**Course:** Advanced Analysis of Algorithms, Fall 2026  
**Project:** Intelligent University Timetable and Resource Optimization  
**Group members:** Muhammad Zain Ul Abiddin / 26K-7809, Arhum Hashmi / 26K-7804  
**Language:** Python 3.13

## 1. Introduction

This project looks at the problem of building a weekly university timetable. Each course
session has to be assigned a time slot and a classroom while several hard rules are
respected and a set of soft preferences is satisfied as well as possible. The problem is
a standard constraint optimization problem and is NP-hard in general, since even the
conflict-free assignment of sessions to a limited number of slots contains graph
colouring as a special case.

The aim of the project was not only to produce a working scheduler but to compare
different algorithmic ideas on instances of increasing size. We implemented six
algorithms from three families: greedy construction, backtracking search and local
search. Each family has a simple baseline and an improved version, so the effect of
each improvement can be measured separately.

The rest of the report is organized as follows. Section 2 gives the problem
formulation and the objective function. Section 3 describes the test instances.
Section 4 explains the algorithms with pseudocode, correctness arguments and complexity
analysis. Section 5 presents the experiments and graphs, and Section 6 discusses the
results and gives the conclusion.

## 2. Problem Formulation

### 2.1 Input data

We have a set of days and periods per day. A time slot is a pair `(day, period)` and is
numbered as `t = day * periods + period`. There are `T = days * periods` slots in total.
A room has a name, a type (`lecture`, `lab` or `seminar`) and a capacity. A session is
one schedulable meeting of a course. It has a course id, one instructor, one or more
student groups, an expected enrolment and a required room type. A course can have more
than one session, for example a lecture and a lab.

A solution assigns every session `s` exactly one slot `slot[s]` and one room `room[s]`.

### 2.2 Hard constraints

A timetable is feasible only if all of the following hold.

1. An instructor cannot teach two sessions in the same slot.
2. A room cannot contain two sessions in the same slot.
3. Two sessions that share a student group cannot be in the same slot.
4. The room capacity must be at least the session enrolment.
5. The room type must match the required room type of the session (lecture, lab or
   seminar).
6. Every session must be scheduled.
7. Two sessions of the same course may not overlap. In our generated data these sessions
   already share groups and instructors, but the check is included explicitly.

The function `validate()` in `timetable_model.py` checks these constraints from scratch
by scanning the final assignment. It returns a dictionary with counts for every kind of
violation, so a schedule that breaks any hard constraint is directly reported as
infeasible.

### 2.3 Soft constraints and objective function

The quality of a feasible timetable is measured with a weighted sum of four penalties.
All terms are non-negative, so a smaller value means a better timetable.

1. **Undesirable slots.** A fixed penalty table `pen[d][p]` is used. The first period of
   a day has penalty 0.5, the last period 0.8 and the second last period 0.25. Friday
   has an extra 0.3, and the last two periods of Friday get another 1.0. The total slot
   penalty is `w_slot * sum(pen[slot[s]])` with `w_slot = 10`.

2. **Gaps.** For a group `g` on day `d`, let `P(g,d)` be the set of periods in which the
   group has a session. The number of idle periods between the first and last session is

   `gaps(g,d) = max(P(g,d)) - min(P(g,d)) + 1 - |P(g,d)|`

   and it is zero if the group has zero or one session that day. The same formula is
   used for every instructor. The weights are `w_gapS = 10` for student groups and
   `w_gapI = 4` for instructors.

3. **Room utilization.** Placing a session in a room that is much larger than needed
   wastes seats. The penalty for a session is
   `(capacity(room) - enrolment) / capacity(room)`, multiplied by `w_util = 20`.

4. **Distribution over days.** Let `L(g,d)` be the number of sessions of group `g` on day
   `d` and let `target(g) = ceil(n_g / days)`, where `n_g` is the total number of sessions
   of the group. The overload penalty is `max(0, L(g,d) - target(g))^2`, weighted by
   `w_day = 12`. The square was chosen because it is convex and its marginal increase
   never decreases when a day becomes fuller.

The complete objective function is

```
cost = w_slot  * sum over sessions of pen[slot]
     + w_gapS  * sum over group/day pairs of gaps
     + w_gapI  * sum over instructor/day pairs of gaps
     + w_util  * sum over sessions of wasted seat fraction
     + w_day   * sum over group/day pairs of overload squared
```

For the experiments the weights are fixed to `(10, 10, 4, 20, 12)`. They are stored in
each instance file so they can be changed without editing the code.

### 2.4 Assumptions

Every session lasts one period. Rooms are always available and a room is suitable only
if its type matches the required type; a course session has one instructor and one or
more groups. Enrolments are known in advance and the problem is deterministic. Hard
constraints are never relaxed. The goal is to find a feasible schedule and then reduce
its cost as much as possible.

### 2.5 Implementation of the objective

The objective can be evaluated from scratch for a full assignment (`evaluate()`), or
incrementally while sessions are placed and removed (`Schedule.place()` and
`Schedule.remove()`). The incremental version keeps bit masks of the occupied periods
for every group/day and instructor/day, so only the affected day and group costs are
updated. A unit test checks that the incremental total equals the from-scratch
evaluation on the same timetable.

## 3. Test Instances

We generated five synthetic instances with a small generator in `timetable_model.py`.
Rooms are created with fixed capacities for each type. Sessions are sampled from a
mixed pool of lecture, lab and seminar sessions, with about one third of the courses
having two sessions that share an instructor and groups. About ten percent of the
sessions are electives attended by two groups. Enrolments are chosen between 45% and
100% of a room capacity so that at least one suitable room exists.

Random instances are not automatically feasible. To avoid testing algorithms on
instances that have no solution, the generator first tries to build a feasible schedule
with a randomized most-constrained-first construction. If it succeeds, the instance is
kept and the constructed schedule is thrown away. All algorithms then start from the
empty timetable and never see that schedule.

The first four instances increase in size. The fifth instance, `tight`, has the same
size as `medium` but is filled to 82% of the room-slot capacity and is intended to test
behaviour close to the feasibility limit. Table 1 lists the properties of the
instances. We also use a small intentionally infeasible instance (five lab sessions for
one group, one lab room and only four slots) in the tests and in the demo program.

### Table 1. Instances

| Instance | Days x Periods | Slots | Rooms | Sessions | Instructors | Groups | Occupancy | Conflict edges | Max group load |
|---|---|---|---|---|---|---|---|---|---|
| small | 5 x 4 | 20 | 4 | 20 | 5 | 3 | 25.0% | 125 | 11/20 |
| medium | 5 x 5 | 25 | 8 | 50 | 9 | 5 | 25.0% | 427 | 14/25 |
| large | 5 x 6 | 30 | 10 | 85 | 14 | 7 | 28.3% | 793 | 18/30 |
| xlarge | 5 x 7 | 35 | 12 | 130 | 20 | 9 | 31.0% | 1543 | 22/35 |
| tight | 5 x 5 | 25 | 8 | 164 | 16 | 10 | 82.0% | 2404 | 25/25 |

## 4. Algorithms

All algorithms use the same `Schedule` object and the same feasibility rules, so their
outputs can be compared directly. The conflict-free property is checked in
`Schedule.can_place()`, and after every algorithm the result is checked again by the
independent validator.

### 4.1 Greedy scheduling

#### Baseline: Greedy-Naive

The baseline takes the sessions in their input order. For each session it scans slots
in increasing order and tries the compatible rooms in room order. The first feasible
pair is chosen. If no pair exists the algorithm stops and reports failure.

```
for s = 0 to n-1:
    for t = 0 to T-1:
        for r in compatible_rooms(s):
            if placing s at (t, r) is feasible:
                place s; break all loops
    if s could not be placed: return FAILED
return schedule
```

**Correctness.** Every placement uses `can_place()`, which checks all hard constraints
for that session. By induction over the number of placed sessions, a returned timetable
is always feasible. If the algorithm gets stuck, this does not prove that the instance
is infeasible; an earlier greedy choice may simply have used up a needed room or slot.

**Complexity.** For each of the `n` sessions there are at most `T * R` placements to
check, and one check takes time proportional to the number of groups `h` of the session.
Worst-case time is `O(n * T * R * h)`. The auxiliary space is `O(n + T + R + (G + I) * D)`
for the schedule, conflict tables and day masks. **Strengths and limitations.** The baseline is very fast and needs
almost no extra memory beyond the schedule, but it ignores the objective completely
and can get stuck on tight instances. It also gives no feasibility or optimality
guarantee.

#### Improved: Greedy-MCF

The improved greedy uses the same construction idea but changes two decisions.

1. **Which session next.** It counts the currently feasible placements of every
   unplaced session and picks the one with the smallest count (most-constrained-first,
   also called minimum remaining values). Ties are broken by higher conflict degree and
   larger enrolment.
2. **Which placement.** Among the feasible placements of the chosen session it computes
   the exact change in the objective (slot penalty, gaps, day overload and seat waste)
   and picks the smallest one.

```
unplaced = all sessions
while unplaced is not empty:
    for each s in unplaced: cnt[s] = number of feasible placements
    if some cnt[s] == 0: return FAILED
    s* = unplaced session with minimum (cnt[s], -degree[s], -enrolment[s], s)
    (t*, r*) = feasible placement of s* with minimum incremental cost
    place s* at (t*, r*); remove s* from unplaced
return schedule
```

**Correctness.** The same soundness argument as for the baseline applies: the algorithm
only uses feasible placements, so any complete schedule it returns satisfies all hard
constraints. It does not backtrack, so it still gives no guarantee of finding a
schedule when one exists, and it has no optimality guarantee. In practice it is much
more robust than the baseline because it deals with the most constrained sessions first.

**Complexity.** Counting placements for all remaining sessions takes `O(T)` each, and
there are `n` rounds, so counting costs `O(n^2 * T)`. Choosing the best placement for a
session checks at most `T * R` placements, each costing `O(h)` for the incremental cost.
The total worst-case time is `O(n^2 * T + n * T * R * h)`. The auxiliary space is the
same as for the baseline, `O(n + T + R + (G + I) * D)`.

**Strengths and limitations.** The method is still short and fast, produces much better
costs than the naive greedy, and did not fail on any instance in our tests. Its main
limitation is the lack of backtracking: a bad early placement can still cause a dead end
on a very tight instance.

### 4.2 Backtracking search

#### Baseline: Backtracking-Naive

Backtracking searches systematically instead of committing to the first choice. It
processes sessions in fixed order. At depth `k` it tries each feasible placement of
session `k`, recurses to session `k+1`, and undoes the placement if the recursive call
fails.

```
rec(k):
    if k == n: return true
    if time limit exceeded: stop with timeout
    for each feasible placement (t, r) of session k in slot/room order:
        place k at (t, r)
        if rec(k+1): return true
        remove k
    return false
```

**Correctness.** The recursion tree has one level per session. Every node represents a
partial assignment that satisfies the hard constraints, and every feasible timetable
corresponds to exactly one complete path through the tree. Therefore, if the search
finishes and returns a schedule, it is feasible. If the search finishes without a
solution, no feasible timetable exists, so infeasibility is proven. If the time limit
stops the search, nothing is proven. The method does not optimise the objective: the
first schedule it finds is returned, which in the baseline is essentially the same poor
schedule as Greedy-Naive.

**Complexity.** Each level has at most `T * R` branches, so the worst-case number of
nodes is `O((T * R)^n)` and the worst-case time is `O((T * R)^n * (T + R + h))` including
placement checks. The recursion depth is `n`, and the state uses
`O(n + T + R + (G + I) * D)` auxiliary space.

**Strengths and limitations.** The method is simple, needs no extra data structures,
and is complete, so it can prove infeasibility on small instances. Its main weakness
is efficiency: it ignores which sessions are most constrained and can spend most of its
time on branches that fail late (as seen on the tight instance). It also does not
optimise the objective.

The exponential bound is a real limitation:
on larger or tighter instances chronological backtracking can explore a huge number of
nodes.

#### Improved: Backtracking-MRV-FC

The improved backtracking keeps the same complete search tree but changes the order of
exploration and adds pruning.

1. **MRV variable choice.** At each node it branches on the unassigned session with the
   fewest feasible placements. If any session has zero placements, the branch is closed
   immediately.
2. **Forward checking.** After tentatively placing a session, it checks that every other
   unassigned session still has at least one feasible placement. If some session has an
   empty domain, the placement is undone at once and the branch is not explored.
3. **Cost-guided value order.** Feasible placements of the chosen session are sorted by
   their incremental objective cost, so the first complete schedule found is already
   good. This does not affect completeness.

```
rec(remaining):
    if remaining == 0: return true
    if time limit exceeded: stop with timeout
    s = unassigned session with smallest (number of feasible placements, ...)
    if s has zero placements: return false
    options = feasible placements of s sorted by incremental cost
    for (t, r) in options:
        place s at (t, r)
        if every unassigned session still has a feasible placement:
            if rec(remaining - 1): return true
        remove s
    return false
```

**Correctness.** MRV and the value ordering only change the order in which branches are
visited, so they do not remove any solution from the tree. Forward checking removes a
branch only when some unassigned session has no feasible placement under the current
partial assignment. No completion of that partial assignment can exist, so this pruning
is safe. Therefore the improved search is still complete: if it finishes without a
solution, the instance is infeasible; if it returns a schedule, the schedule is feasible.
Like the naive version it guarantees feasibility (when the search finishes) but does
not guarantee optimality. Finding a provably optimal timetable would require exploring
the whole tree or adding branch-and-bound, which is much more expensive.

**Complexity.** The worst-case number of nodes is still `O((T * R)^n)`, and the per-node
work is higher because domains of all unassigned sessions are checked with forward
checking (`O(n * T * R)` in the worst case). The worst-case time is therefore
`O((T * R)^n * (n * T * R))` and the auxiliary space remains
`O(n + T + R + (G + I) * D)`. In practice the pruning is very effective: on the tight
instance the naive version timed out after more than seventy thousand nodes, while the
improved version found a solution in 164 nodes, one per session.

**Strengths and limitations.** MRV and forward checking reduce the search tree a lot on
tight instances and still allow an infeasibility proof when the tree is exhausted;
the cost-guided ordering also gives a good first schedule. The drawbacks are a higher
cost per node, the same exponential worst case, and no optimality guarantee. On loose
instances the extra domain checks make it much slower than the naive version
(0.38 s versus 0.002 s on xlarge) with no feasibility benefit.

### 4.3 Local search

Both local-search methods start from a feasible timetable, namely the better of the two
greedy results, and only apply moves that keep the timetable feasible. They are
therefore guaranteed to return a feasible schedule whenever a feasible start schedule
exists. Neither method guarantees an optimal schedule.

The neighbourhood has two move types, chosen with equal probability:

* **Relocate.** Pick a random session, remove it, collect all its currently feasible
  placements and put it into a uniformly random one of them.
* **Swap.** Pick two different sessions and swap their slots and rooms if each session
  can use the other's room and no conflict is created. Otherwise the attempt is undone.

Every move is evaluated with the incremental cost of `Schedule`, so the change in cost
is known without recomputing the objective.

#### Baseline: Hill-Climbing

Hill climbing accepts a move only when its cost change is negative. Otherwise the move
is reverted. The best timetable seen during the run is kept.

```
start from best greedy schedule
for step = 1 to 20000:
    propose a random feasible move with cost change delta
    if delta < 0: accept the move and keep it if it is the best so far
    else: undo the move
return best schedule
```

**Correctness.** Feasibility is preserved because a move is only kept when it passes the
feasibility checks (or when it is a relocation to a feasible placement), and rejected
moves are undone. The cost never increases on accepted moves, so the final best cost is
at most the start cost. The method gives no optimality guarantee and stops at a local
optimum with respect to the two move types. In our experiments it accepted no moves at
all on the small and medium instances, because the greedy start was already a local
optimum for single relocate and swap moves.

**Complexity.** Each step proposes a move and checks it; a relocate collects the feasible
placements of one session, which takes `O(T * R * h)` in the worst case, and a swap costs
`O(h)`. For `I` steps the time is `O(I * (T * R * h))` in the worst case. The auxiliary
space is `O(n + T + R + (G + I) * D)` plus `O(n)` for keeping the best schedule.

**Strengths and limitations.** Hill climbing is simple, fast per move and always
produces a feasible timetable, and it improves the greedy start on the larger
instances. Its weakness is that it only accepts strictly improving moves, so it stops
at the first local optimum. On small and medium it did not accept a single move, and
even on the larger instances it only made a handful of improving steps.

#### Improved: Simulated-Annealing

Simulated annealing is the same search with a different acceptance rule. A move that
does not improve the cost can still be accepted with probability `exp(-delta / T)`,
where `delta` is the cost increase and `T` is the current temperature. This allows the
search to leave local optima early in the run. The temperature starts at 1.0 and decreases
geometrically to 0.01 over the 20,000 steps.

```
start from best greedy schedule; T = 1.0
alpha = (0.01 / 1.0)^(1 / (steps - 1))
for step = 1 to 20000:
    propose a random feasible move with cost change delta
    if delta <= 0 or random() < exp(-delta / T): accept it
    else: undo it
    update best schedule if the accepted schedule is better
    T = T * alpha
return best schedule
```

**Correctness.** Feasibility is guaranteed by the same invariant as for hill climbing:
moves are checked for feasibility before being applied and rejected moves are undone.
The returned schedule is the best feasible schedule visited. Simulated annealing is a
heuristic; it does not guarantee optimality. Its result depends on the random seed and
the temperature schedule.

**Complexity.** The cost per proposed move is the same as for hill climbing, so total
time is `O(I * (T * R * h))` and space is `O(n + T + R + (G + I) * D)` plus `O(n)` for the
best schedule. In practice each of our runs performs 20,000 steps, which takes about
0.6 to 0.9 seconds in Python in our measurement setup.

**Strengths and limitations.** The main strength is that it can leave local optima and
it produced the lowest mean cost of the six methods on every instance while keeping
the timetable feasible. The weaknesses are its dependence on the random seed and the
temperature settings (standard deviations up to about 25 cost units on `tight`), and
the fact that it still gives no optimality guarantee.

### 4.4 Summary of complexity and guarantees

| Algorithm | Worst-case time | Auxiliary space | Feasible? | Optimal? |
|---|---|---|---|---|
| Greedy-Naive | `O(n T R h)` | `O(n + T + R + (G + I) D)` | only if it finishes | no |
| Greedy-MCF | `O(n^2 T + n T R h)` | same | only if it finishes | no |
| Backtracking-Naive | `O((TR)^n (T + R + h))` | same | yes if no timeout; proves infeasibility if exhausted | no |
| Backtracking-MRV-FC | `O((TR)^n n T R)` | same | yes if no timeout; proves infeasibility if exhausted | no |
| Hill-Climbing | `O(I T R h)` | same + `O(n)` | yes, if start is feasible | no |
| Simulated-Annealing | `O(I T R h)` | same + `O(n)` | yes, if start is feasible | no |

The objective evaluation takes `O(n + (G + I) D)` time from scratch, and the validator
takes expected `O(n h)` time with hash tables. The conflict degree preprocessing takes
`O(n^2)` once per instance.

## 5. Experiments

### 5.1 Setup

All experiments were run on an Apple M5 machine with 16 GB of memory, using Python
3.13.13 and standard library modules; Matplotlib was used only for the plots.

The deterministic algorithms (greedy and backtracking variants) were run once per
instance. The two local-search methods were run with three random seeds (0, 1 and 2)
and 20,000 proposed moves each, starting from the better of the two greedy schedules.
Backtracking algorithms had a time limit of 2 seconds per run. The local-search start
schedule was computed before the timer started, so the reported times measure the
local search itself.

Both the run time and the memory were measured in the same run. Memory is the peak
Python allocation reported by `tracemalloc`. Since `tracemalloc` adds some overhead, the
absolute times are slightly higher than they would be without profiling (for example the
backtracking tables are slower per node); the comparison between algorithms is still
valid because every algorithm was measured in the same way. Each reported stochastic
result is the mean and standard deviation of the three seeds; the cost is the objective
value after the final check with `validate()`.

### 5.2 Results

### Table 2. Objective cost (mean +/- std over 3 seeds for local search, single run otherwise)

| Algorithm | small | medium | large | xlarge | tight |
|---|---|---|---|---|---|
| Greedy-Naive | 323.90 | 922.68 | 2189.77 | 3596.29 | - |
| Greedy-MCF | 138.96 | 256.37 | 390.17 | 614.85 | 1424.01 |
| Backtracking-Naive | 323.90 | 922.68 | 2189.77 | 3596.29 | - |
| Backtracking-MRV-FC | 138.96 | 256.37 | 387.13 | 614.85 | 1424.01 |
| Hill-Climbing | 138.96 +/- 0.00 | 256.37 +/- 0.00 | 373.01 +/- 1.44 | 589.13 +/- 10.06 | 1351.91 +/- 6.29 |
| Simulated-Annealing | 136.40 +/- 0.10 | 246.26 +/- 2.75 | 370.39 +/- 3.08 | 574.31 +/- 12.14 | 1327.52 +/- 24.99 |

A dash means the algorithm did not return a complete feasible timetable. Greedy-Naive
failed on `tight` and Backtracking-Naive timed out on `tight`.

### Table 3. Mean run time in seconds

| Algorithm | small | medium | large | xlarge | tight |
|---|---|---|---|---|---|
| Greedy-Naive | 0.0002 | 0.0004 | 0.0007 | 0.0011 | 0.0010 |
| Greedy-MCF | 0.0049 | 0.0273 | 0.0861 | 0.2219 | 0.1896 |
| Backtracking-Naive | 0.0002 | 0.0005 | 0.0009 | 0.0016 | 2.0007 |
| Backtracking-MRV-FC | 0.0068 | 0.0431 | 0.1381 | 0.3832 | 0.3154 |
| Hill-Climbing | 0.6106 | 0.7198 | 0.7871 | 0.8635 | 0.6620 |
| Simulated-Annealing | 0.6045 | 0.7211 | 0.7934 | 0.8731 | 0.6386 |

### Table 4. Mean peak traced memory in KiB

| Algorithm | small | medium | large | xlarge | tight |
|---|---|---|---|---|---|
| Greedy-Naive | 9.5 | 25.0 | 43.0 | 70.1 | 44.0 |
| Greedy-MCF | 11.8 | 27.2 | 51.2 | 78.3 | 79.5 |
| Backtracking-Naive | 13.2 | 32.8 | 59.6 | 95.5 | 99.2 |
| Backtracking-MRV-FC | 65.2 | 275.0 | 564.4 | 1345.0 | 252.1 |
| Hill-Climbing | 16.1 | 33.1 | 51.6 | 79.4 | 81.1 |
| Simulated-Annealing | 15.5 | 33.2 | 51.7 | 79.5 | 81.2 |

### Table 5. Backtracking on the tight instance

| Algorithm | Status | Mean nodes | Mean backtracks | Mean time (s) |
|---|---|---|---|---|
| Backtracking-Naive | timeout | 71738 | 71738 | 2.0007 |
| Backtracking-MRV-FC | feasible | 164 | 0 | 0.3154 |

### Infeasible example

On the small deliberately infeasible instance (`infeasible.json`) both greedy methods
stop after scheduling four sessions and report failure. Backtracking-Naive explores 65
nodes and Backtracking-MRV-FC explores 41 nodes, and both finish the search and mark
the instance as proven infeasible. This is seen in the `python3 main.py infeasible`
output and is covered by the tests.

![Cost on each instance](../results/figures/fig1_cost.png)

*Figure 1. Objective cost of each algorithm on the five instances (log scale).*

![Run time on each instance](../results/figures/fig2_time.png)

*Figure 2. Mean run time of each algorithm on the five instances (log scale).*

![Backtracking on the tight instance](../results/figures/fig3_tight_backtracking.png)

*Figure 3. Backtracking search on the tight instance: nodes explored and run time.*

![Cost reduction of improved methods](../results/figures/fig4_improvement.png)

*Figure 4. Cost reduction of the improved methods compared with their baselines.*

![Peak memory](../results/figures/fig5_memory.png)

*Figure 5. Mean peak traced memory for each algorithm.*

### 5.3 Observations

**Greedy algorithms.** Greedy-MCF reduces the cost by 57% on `small`, 72% on `medium`,
82% on `large` and 83% on `xlarge` compared with Greedy-Naive. The reason is mostly the
slot penalty and room waste: the naive greedy fills the earliest slots and rooms without
looking at cost, while MCF chooses sessions with few options first and then picks the
placement with the smallest cost increase. On the tight instance Greedy-Naive gets stuck
after placing 156 of 164 sessions, while Greedy-MCF still finds a complete schedule.
The run time of Greedy-MCF grows from about 0.005 s to 0.22 s when the number of sessions
grows from 20 to 130, which is in line with the quadratic term `n^2 * T` in its
complexity.

**Backtracking.** On the four main instances both backtracking variants find a schedule
with exactly one node per session, so no backtracking is needed when the instance is
loose. Their cost differs a lot because the improved version orders values by cost:
Backtracking-Naive returns the same poor cost as Greedy-Naive, while
Backtracking-MRV-FC matches Greedy-MCF and is slightly better on `large` (387.13 versus
390.17). The advantage of MRV and forward checking appears on the tight instance:
chronological backtracking hits the 2 second limit after 71,738 nodes without a
solution, while MRV + forward checking places all 164 sessions with 164 nodes and no
backtracking. This confirms the theoretical difference between a blind chronological
search and one that detects dead ends early. The worst-case complexity is still
exponential, and neither version optimises the cost or guarantees that the first
schedule found is optimal.

**Local search.** Both local-search methods are feasible at every iteration because
moves are checked before they are kept. Hill climbing improves the start cost on `large`,
`xlarge` and `tight`, but on `small` and `medium` it accepts zero moves out of 20,000
proposals: the best greedy schedule is already a local optimum for single relocate and
swap moves. Simulated annealing accepts about 500 to 5,600 moves depending on the
instance and gets better mean cost than hill climbing on every instance. The reduction
relative to the greedy start is 1.8% on `small`, 3.9% on `medium`, 5.1% on `large`, 6.6%
on `xlarge` and 6.8% on `tight`. On the other hand, the standard deviation over the three
seeds grows with instance size (up to about 25 cost units on `tight`), which is expected
for a randomized method.

**Time and memory.** The local-search methods take about 0.6 to 0.9 seconds for 20,000
proposals on all instances, since the number of steps is fixed and only the move cost
depends on the instance size. Backtracking-MRV-FC uses more memory than the other
algorithms (up to about 1.3 MiB on `xlarge`) because it creates lists of placements and
temporarily places and removes sessions to sort options by cost. All other methods use
well under 100 KiB in our traced measurement. All of these values are far below the
memory of the Python interpreter itself.

### 5.4 Theory compared with measurements

The measured greedy times follow the expected polynomial growth: going from 20 to 130
sessions multiplies the run time of Greedy-MCF by about 45, close to the `n^2` factor of
42 (the number of slots also grows from 20 to 35, so the theoretical factor is somewhat
larger). Backtracking-MRV-FC grows by a similar factor on the loose instances because
forward checking scans all unassigned sessions at each node. The exponential behaviour
of backtracking shows up clearly on `tight`: the naive version runs out of time, while
MRV + forward checking is fast because it never backtracks on that instance. For local
search the measured times are almost independent of the number of sessions because the
iteration budget is fixed; the small increase comes from larger candidate lists and
longer timetables. The memory numbers also match the linear auxiliary-space bounds:
the incremental schedule and conflict tables scale with the number of sessions, slots
and rooms, and no method stores exponential data.

## 6. Discussion and Conclusion

The experiments show that the choice of algorithm matters most when the instance is
tight. On the loose instances even the simple greedy method finds a feasible timetable
in under a millisecond, and the main difference between the methods is the quality of
the result. The cost-aware greedy and MRV versions produce much better schedules
(roughly 57-83% lower cost than their baselines), and simulated annealing improves the
greedy start further at the price of about half a second of computation.

When the instance is close to full capacity the picture changes. Greedy-Naive fails and
chronological backtracking times out after exploring 71,738 nodes, while MRV with
forward checking finds a feasible schedule in 164 nodes. This is the main algorithmic
result of the project: simple feasibility-preserving ideas such as MRV, forward checking
and cost-aware value ordering make a large difference on hard instances, even though
their worst-case complexity is unchanged.

For a practical scheduler, a reasonable choice is to run Greedy-MCF first to get a
feasible schedule quickly, use Backtracking-MRV-FC when feasibility is uncertain or when
the problem is tight (and to prove infeasibility when it occurs), and then apply
Simulated-Annealing if there is time to improve the objective. Greedy-Naive and
Backtracking-Naive are useful mainly as baselines.

The project has several limitations. The test data is synthetic and the instances are
smaller than real university timetables. Only one set of objective weights was tested,
and all times were measured with the memory profiler enabled. Backtracking does not
optimise the objective and has an exponential worst case. The local search only uses
two simple move types and a fixed cooling schedule. Possible extensions are larger and
more realistic data, additional moves (for example changing only the room of a session),
a better simulated-annealing schedule, and a branch-and-bound variant for small
instances to obtain provably optimal schedules.

## 7. References

1. T. H. Cormen, C. E. Leiserson, R. L. Rivest and C. Stein, *Introduction to
   Algorithms*, 4th edition, MIT Press, 2022.
2. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th edition,
   Pearson, 2021. (Constraint satisfaction and local search.)
3. D. Brélaz, "New methods to color the vertices of a graph", *Communications of the
   ACM*, 22(4), 1979, pp. 251-256.
4. S. Kirkpatrick, C. D. Gelatt and M. P. Vecchi, "Optimization by simulated annealing",
   *Science*, 220(4598), 1983, pp. 671-680.
5. E. K. Burke and S. Petrovic, "Recent research directions in automated timetabling",
   *European Journal of Operational Research*, 140(2), 2002, pp. 266-280.
6. M. R. Garey and D. S. Johnson, *Computers and Intractability: A Guide to the Theory
   of NP-Completeness*, W. H. Freeman, 1979.
7. Python Software Foundation, *The Python Standard Library* (Python 3.13), 2026.

## Appendix: Files and How to Run

All source code is in the project folder `timetable-simple`:

- `timetable_model.py` - data model, objective, validator, generator, incremental schedule
- `algorithms.py` - greedy, backtracking and local-search algorithms
- `experiments.py` - runs experiments and writes `results/runs.csv`, `results/summary.json`, `results/tables.md`
- `plots.py` - creates the five figures in `results/figures/`
- `main.py` - command line program (`generate`, `test`, `experiments`, `plots`, `demo`, `infeasible`, `all`)
- `tests.py` - 11 unit tests
- `datasets/` - generated instance files
- `results/` - experiment outputs and figures

Commands:

```bash
python3 main.py generate       # regenerate the datasets
python3 main.py test           # run the unit tests
python3 main.py experiments    # run all 50 experiment runs
python3 main.py plots          # draw the figures
python3 main.py demo --instance tight
python3 main.py infeasible
```

Group contributions: Muhammad Zain Ul Abiddin worked on the model, greedy methods, generator and
experiments; Arhum Hashmi worked on backtracking, local search, tests and report.
