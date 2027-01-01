# Training advisor - two-month synthetic simulation report

Not real data. A closed-loop check: the simulated trainee always follows `advise()`'s top pick, three sessions/week, one heavy piece then four workout pieces (see `docs/GUIDE.md`, "Capacity arithmetic"). Regenerate with `python -m training.simulate`. See `docs/AUDIT.md` for which constants this can and can't validate.

- Dictionary version: 15
- Period: 2026-11-02 to 2026-12-30 (26 sessions)
- Total pieces logged: 130
- Distinct exercises used: 33 / 33 pattern-bearing exercises in the dictionary

## Final EWMA scores per (pattern, style) cell

score = -log(ewma / MEMORY_K). 0 = exactly on target, positive = behind (grows without bound as neglect continues; `inf` means never trained at that style at all), negative = ahead. Sorted worst (most behind) first.

| pattern | style | score |
|---|---|---:|
| push | hhr | -0.03 |
| push | light | -0.26 |
| squat | heavy | -0.26 |
| pull | heavy | -0.28 |
| hinge | heavy | -0.28 |
| push | heavy | -0.39 |
| squat | light | -0.39 |
| hinge | hhr | -0.42 |
| pull | hhr | -0.48 |
| squat | hhr | -0.58 |
| hinge | light | -0.62 |
| pull | light | -0.63 |
| carry | light | -0.71 |
| carry | hhr | -0.81 |
| flexion | light | -1.00 |
| engine | light | -1.11 |

## Longest gaps at end of simulation

No hard overdue clock exists any more - a neglected cell's score grows without bound on its own (see `docs/GUIDE.md`'s Scoring section), but nothing forces a specific cell above the others by a fixed date. This table is the sanity check for that removal: days since each admissible cell was literally last trained, as of the end of the run. Sorted worst first - if anything here looks uncomfortably large, that's the signal the clock used to suppress by construction rather than by ranking.

| pattern | style | days since last touched |
|---|---|---:|
| push | hhr | 12 |
| push | light | 9 |
| pull | heavy | 7 |
| squat | light | 7 |
| hinge | hhr | 5 |
| squat | hhr | 5 |
| carry | light | 2 |
| flexion | light | 2 |
| hinge | heavy | 2 |
| pull | light | 2 |
| carry | hhr | 0 |
| engine | light | 0 |
| hinge | light | 0 |
| pull | hhr | 0 |
| push | heavy | 0 |
| squat | heavy | 0 |

## Movement variety

Top 10 most-picked exercises:

| exercise | times picked |
|---|---:|
| Toes-to-bar | 13 |
| Suitcase carry | 10 |
| Farmer's carry | 10 |
| Air squat | 8 |
| Strict pull-up | 7 |
| Bent-over row | 7 |
| Push-up | 6 |
| Ring row | 4 |
| Kettlebell swing | 4 |
| Power clean | 4 |

## Weekly recommend() verdicts

| Monday | style | band | margin |
|---|---|---|---:|
| 2026-11-02 | - | no strong signal | 0.0 |
| 2026-11-09 | hhr | leaning | 0.3 |
| 2026-11-16 | - | no strong signal | 0.1 |
| 2026-11-23 | - | no strong signal | 0.0 |
| 2026-11-30 | - | no strong signal | 0.0 |
| 2026-12-07 | - | no strong signal | 0.0 |
| 2026-12-14 | - | no strong signal | 0.0 |
| 2026-12-21 | - | no strong signal | 0.0 |
| 2026-12-28 | - | no strong signal | 0.0 |

