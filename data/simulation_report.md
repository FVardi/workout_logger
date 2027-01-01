# Training advisor - two-month synthetic simulation report

Not real data. A closed-loop check: the simulated trainee always follows `advise()`'s top pick, three sessions/week, one heavy piece then four workout pieces (see `docs/GUIDE.md`, "Capacity arithmetic"). Regenerate with `python -m training.simulate`. See `docs/AUDIT.md` for which constants this can and can't validate.

- Dictionary version: 14
- Period: 2026-11-02 to 2026-12-30 (26 sessions)
- Total pieces logged: 130
- Distinct exercises used: 31 / 31 pattern-bearing exercises in the dictionary

## Final EWMA scores per (pattern, style) cell

score = -log(ewma / MEMORY_K). 0 = exactly on target, positive = behind (grows without bound as neglect continues; `inf` means never trained at that style at all), negative = ahead. Sorted worst (most behind) first.

| pattern | style | score |
|---|---|---:|
| squat | heavy | +0.12 |
| pull | hhr | -0.11 |
| push | heavy | -0.22 |
| pull | heavy | -0.37 |
| hinge | heavy | -0.38 |
| hinge | hhr | -0.40 |
| hinge | light | -0.44 |
| squat | hhr | -0.48 |
| squat | light | -0.52 |
| push | light | -0.54 |
| pull | light | -0.57 |
| push | hhr | -0.60 |
| carry | light | -0.67 |
| carry | hhr | -0.77 |
| flexion | light | -0.99 |
| engine | light | -1.09 |

## Longest gaps at end of simulation

No hard overdue clock exists any more - a neglected cell's score grows without bound on its own (see `docs/GUIDE.md`'s Scoring section), but nothing forces a specific cell above the others by a fixed date. This table is the sanity check for that removal: days since each admissible cell was literally last trained, as of the end of the run. Sorted worst first - if anything here looks uncomfortably large, that's the signal the clock used to suppress by construction rather than by ranking.

| pattern | style | days since last touched |
|---|---|---:|
| pull | hhr | 12 |
| squat | heavy | 12 |
| hinge | hhr | 7 |
| push | heavy | 7 |
| hinge | light | 5 |
| squat | hhr | 5 |
| carry | light | 2 |
| flexion | light | 2 |
| pull | heavy | 2 |
| push | hhr | 2 |
| squat | light | 2 |
| carry | hhr | 0 |
| engine | light | 0 |
| hinge | heavy | 0 |
| pull | light | 0 |
| push | light | 0 |

## Movement variety

Top 10 most-picked exercises:

| exercise | times picked |
|---|---:|
| Toes-to-bar | 13 |
| Suitcase carry | 10 |
| Farmer's carry | 10 |
| Air squat | 8 |
| Kettlebell swing | 7 |
| Strict pull-up | 7 |
| Push-up | 7 |
| Bent-over row | 6 |
| Kettlebell snatch | 5 |
| Deadlift | 5 |

## Weekly recommend() verdicts

| Monday | style | band | margin |
|---|---|---|---:|
| 2026-11-02 | - | no strong signal | 0.0 |
| 2026-11-09 | - | no strong signal | 0.1 |
| 2026-11-16 | - | no strong signal | 0.0 |
| 2026-11-23 | - | no strong signal | 0.1 |
| 2026-11-30 | - | no strong signal | 0.0 |
| 2026-12-07 | - | no strong signal | 0.0 |
| 2026-12-14 | - | no strong signal | 0.0 |
| 2026-12-21 | - | no strong signal | 0.0 |
| 2026-12-28 | - | no strong signal | 0.0 |

