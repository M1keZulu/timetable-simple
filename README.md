# Simple University Timetable Project

A small Python implementation of the course project *Intelligent University Timetable and
Resource Optimization* (Advanced Analysis of Algorithms, Fall 2026).

The project keeps the code and report short and easy to follow. It compares six
algorithms from three families:

| Family | Baseline | Improved |
|---|---|---|
| Greedy construction | Greedy-Naive | Greedy-MCF (most-constrained-first + cost-aware placement) |
| Backtracking search | Backtracking-Naive | Backtracking-MRV-FC (MRV + forward checking + cost-guided value order) |
| Local search | Hill-Climbing | Simulated-Annealing |

## Files

```
timetable-simple/
  timetable_model.py   data model, objective, validator, incremental Schedule, generator
  algorithms.py        the six algorithms
  experiments.py       experiment runner (writes results/runs.csv, summary.json, tables.md)
  plots.py             draws the five figures
  main.py              command line program
  tests.py             11 unit tests
  datasets/            generated instances (small, medium, large, xlarge, tight, infeasible)
  results/             experiment output and figures
  docs/report.md       project report
  docs/report.pdf      same report as PDF
  docs/presentation.md short presentation outline
  docs/presentation.pptx  11-slide PowerPoint presentation
  docs/build_report.py optional script to rebuild report.pdf
  docs/build_presentation.py optional script to rebuild presentation.pptx
```

## How to run

```bash
cd timetable-simple
python3 main.py test            # unit tests
python3 main.py generate        # rebuild datasets/*.json
python3 main.py experiments     # run all experiments (about 25 seconds)
python3 main.py plots           # rebuild the figures
python3 main.py demo --instance tight
python3 main.py infeasible
```

Only the standard library is needed for the algorithms and tests. `matplotlib` is needed
for the plots (`pip install -r requirements.txt`).

## Quick results

* Greedy-MCF lowers the objective cost by 57-83% compared with Greedy-Naive on the four
  main instances.
* On the tight 164-session instance Greedy-Naive gets stuck, Backtracking-Naive times
  out after 71,738 nodes, and Backtracking-MRV-FC finds a feasible timetable with 164
  nodes.
* Simulated Annealing improves the best greedy schedule by 1.8-6.8% on average and beats
  Hill-Climbing on every instance.
* All returned schedules pass the independent constraint validator.

See `docs/report.md` for the full write-up, tables and figures.
