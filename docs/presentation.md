# Presentation Outline

**Project:** Intelligent University Timetable and Resource Optimization  
**Course:** Advanced Analysis of Algorithms, Fall 2026  
**Group:** Muhammad Zain Ul Abiddin (26K-7809), Arhum Hashmi (26K-7804)  
**Deck:** `docs/presentation.pptx` (11 slides, built by `docs/build_presentation.py`)

---

## Slide 1: Title

- Intelligent University Timetable and Resource Optimization
- Course, group members and date

## Slide 2: Problem, model and objective

- Assign every session to one time slot and one room.
- Hard constraints: instructor conflict, room conflict, student-group conflict, room
  capacity, room type, completeness. An independent `validate()` function checks all of
  them and reports violation counts.
- Objective: weighted sum of slot penalties, student gaps, instructor gaps, wasted seat
  fraction and squared day overload. Lower cost is better; infeasible schedules are
  rejected.

## Slide 3: Test instances

- The generator creates instances together with a hidden feasible schedule and keeps
  only instances where the construction succeeds, so every dataset is feasible.
- Four instances of increasing size: small (20 sessions), medium (50), large (85),
  xlarge (130).
- `tight`: same layout as medium but 164 sessions at 82% room-slot occupancy.
- Infeasible example: 5 lab sessions, one lab room, 4 slots.

## Slide 4: Greedy algorithms

- **Greedy-Naive:** input order, first feasible placement. `O(n T R h)` time.
- **Greedy-MCF:** pick the session with fewest feasible placements; place it at the
  cheapest feasible placement. `O(n^2 T + n T R h)` time.
- Both are feasible only if they finish; neither guarantees optimality.
- Result: Greedy-MCF cuts cost by 57-83% compared with Greedy-Naive on small-xlarge. On
  `tight`, Greedy-Naive gets stuck at 156/164 sessions while Greedy-MCF succeeds.

## Slide 5: Backtracking

- **Backtracking-Naive:** fixed order, undo on failure. Complete: if the search finishes
  without a solution, the instance is infeasible. Worst case `O((T R)^n)`.
- **Backtracking-MRV-FC:** branch on the session with fewest feasible placements, check
  all other sessions after each placement (forward checking), try cheaper placements
  first. Still complete, still exponential worst case, no optimality guarantee.
- On `tight`: naive times out after 71,738 nodes (2 s); MRV-FC takes 164 nodes, 0
  backtracks and 0.315 s.

## Slide 6: Local search

- Start from the better greedy schedule; relocate one session or swap two sessions; all
  moves preserve feasibility.
- **Hill-Climbing:** accept only moves with negative cost change. 0 accepted moves on
  small and medium (greedy start is a local optimum).
- **Simulated-Annealing:** accept worse moves with probability `exp(-delta / T)`;
  temperature falls from 1.0 to 0.01 over 20,000 moves. Beats hill climbing on mean cost
  for every instance; mean reduction vs start is 1.8-6.8%.

## Slide 7: Experiment setup

- Python 3.13, Apple M5, 16 GB RAM.
- 5 instances x 6 algorithms = 50 runs; deterministic methods once, local search with
  seeds 0, 1, 2 and 20,000 moves; backtracking time limit 2 s.
- Time and peak `tracemalloc` memory are measured in the same run.

## Slide 8: Results: cost, time and memory

- Cost table: Greedy-MCF and MRV-FC far below their baselines; local search improves the
  greedy start; `tight` has missing entries for Greedy-Naive and Backtracking-Naive.
- Time table: greedy and loose backtracking in milliseconds; local search 0.6-0.9 s;
  naive backtracking hits the 2 s limit on `tight`.
- Memory table: all methods below 1.5 MiB traced; MRV-FC highest (1.3 MiB on `xlarge`).

## Slide 9: Results in graphs

- Cost graph and run-time graph on the five instances (log scale).
- Observations: two naive methods stay at the top of the cost graph; local-search time is
  nearly flat because the move budget is fixed.

## Slide 10: Near the feasibility limit

- Tight instance details and figure of nodes/time for the two backtracking variants.
- Local search from Greedy-MCF: HC mean 1351.91, SA mean 1327.52, start 1424.01.
- Infeasible example: greedy stops after 4 sessions; naive backtracking proves
  infeasibility in 65 nodes, MRV-FC in 41 nodes.

## Slide 11: Discussion, conclusion and demo

- Loose instances: speed is similar, quality differs; tight instances: pruning and
  ordering make the difference.
- Backtracking proves infeasibility if it finishes; none of the six methods proves
  optimality. Local search guarantees feasibility via feasible start and feasible moves.
- Recommendation: Greedy-MCF for a quick feasible schedule, Backtracking-MRV-FC when
  feasibility is uncertain or a proof is needed, Simulated-Annealing to improve quality.
- Demo commands: `python3 main.py demo --instance tight`, `python3 main.py infeasible`,
  `python3 main.py test`.
