### Instances

| Instance | Days x Periods | Slots | Rooms | Sessions | Instructors | Groups | Occupancy | Conflict edges | Max group load |
|---|---|---|---|---|---|---|---|---|---|
| small | 5 x 4 | 20 | 4 | 20 | 5 | 3 | 25.0% | 125 | 11/20 |
| medium | 5 x 5 | 25 | 8 | 50 | 9 | 5 | 25.0% | 427 | 14/25 |
| large | 5 x 6 | 30 | 10 | 85 | 14 | 7 | 28.3% | 793 | 18/30 |
| xlarge | 5 x 7 | 35 | 12 | 130 | 20 | 9 | 31.0% | 1543 | 22/35 |
| tight | 5 x 5 | 25 | 8 | 164 | 16 | 10 | 82.0% | 2404 | 25/25 |

### Cost (mean +/- std for stochastic algorithms, single run otherwise)

| Algorithm | small | medium | large | xlarge | tight |
|---|---|---|---|---|---|
| Greedy-Naive | 323.90 | 922.68 | 2189.77 | 3596.29 | - |
| Greedy-MCF | 138.96 | 256.37 | 390.17 | 614.85 | 1424.01 |
| Backtracking-Naive | 323.90 | 922.68 | 2189.77 | 3596.29 | - |
| Backtracking-MRV-FC | 138.96 | 256.37 | 387.13 | 614.85 | 1424.01 |
| Hill-Climbing | 138.96 +/- 0.00 | 256.37 +/- 0.00 | 373.01 +/- 1.44 | 589.13 +/- 10.06 | 1351.91 +/- 6.29 |
| Simulated-Annealing | 136.40 +/- 0.10 | 246.26 +/- 2.75 | 370.39 +/- 3.08 | 574.31 +/- 12.14 | 1327.52 +/- 24.99 |

### Time (mean seconds)

| Algorithm | small | medium | large | xlarge | tight |
|---|---|---|---|---|---|
| Greedy-Naive | 0.0002 | 0.0004 | 0.0008 | 0.0012 | 0.0011 |
| Greedy-MCF | 0.0044 | 0.0292 | 0.0916 | 0.2338 | 0.1955 |
| Backtracking-Naive | 0.0002 | 0.0005 | 0.0010 | 0.0018 | 2.0008 |
| Backtracking-MRV-FC | 0.0079 | 0.0453 | 0.1467 | 0.4064 | 0.3347 |
| Hill-Climbing | 0.6399 | 0.7633 | 0.8337 | 0.9134 | 0.6896 |
| Simulated-Annealing | 0.6376 | 0.7581 | 0.8367 | 0.9032 | 0.6762 |

### Peak traced memory (mean KiB)

| Algorithm | small | medium | large | xlarge | tight |
|---|---|---|---|---|---|
| Greedy-Naive | 9.5 | 25.0 | 43.0 | 70.1 | 44.0 |
| Greedy-MCF | 11.8 | 27.2 | 51.2 | 78.3 | 79.5 |
| Backtracking-Naive | 13.2 | 32.8 | 59.6 | 95.5 | 99.2 |
| Backtracking-MRV-FC | 64.1 | 276.6 | 564.6 | 1341.8 | 255.5 |
| Hill-Climbing | 15.4 | 33.1 | 51.6 | 79.4 | 81.1 |
| Simulated-Annealing | 15.5 | 33.2 | 51.7 | 79.5 | 81.2 |

### Backtracking on the tight instance

| Algorithm | Status | Mean nodes | Mean backtracks | Mean time (s) |
|---|---|---|---|---|
| Backtracking-Naive | timeout | 66586 | 66586 | 2.0008 |
| Backtracking-MRV-FC | feasible | 164 | 0 | 0.3347 |
