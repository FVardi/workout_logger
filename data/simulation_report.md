# Training advisor - two-month synthetic simulation report

Not real data. A closed-loop check: the simulated trainee always follows `advise()`'s top pick, three sessions/week, one heavy piece then four workout pieces (see `docs/GUIDE.md`, "Capacity arithmetic"). Regenerate with `python -m training.simulate`. See `docs/AUDIT.md` for which constants this can and can't validate.

- Dictionary version: 16
- Period: 2026-11-02 to 2026-12-30 (26 sessions)
- Total pieces logged: 130
- Distinct exercises used: 33 / 33 pattern-bearing exercises in the dictionary

## Final EWMA scores per (pattern, style) cell

score = -log(ewma / MEMORY_K). 0 = exactly on target, positive = behind (grows without bound as neglect continues; `inf` means never trained at that style at all), negative = ahead. Sorted worst (most behind) first.

| pattern | style | score |
|---|---|---:|
| push | heavy | -0.22 |
| squat | light | -0.23 |
| hinge | heavy | -0.34 |
| push | light | -0.37 |
| pull | heavy | -0.38 |
| pull | light | -0.39 |
| push | hhr | -0.43 |
| squat | heavy | -0.44 |
| hinge | light | -0.53 |
| squat | hhr | -0.54 |
| pull | hhr | -0.55 |
| hinge | hhr | -0.64 |
| carry | light | -0.72 |
| carry | hhr | -0.83 |
| flexion | light | -0.98 |
| engine | light | -1.12 |

## Longest gaps at end of simulation

No hard overdue clock exists any more - a neglected cell's score grows without bound on its own (see `docs/GUIDE.md`'s Scoring section), but nothing forces a specific cell above the others by a fixed date. This table is the sanity check for that removal: days since each admissible cell was literally last trained, as of the end of the run. Sorted worst first - if anything here looks uncomfortably large, that's the signal the clock used to suppress by construction rather than by ranking.

| pattern | style | days since last touched |
|---|---|---:|
| squat | light | 9 |
| hinge | heavy | 7 |
| pull | light | 7 |
| pull | hhr | 5 |
| push | hhr | 5 |
| carry | light | 2 |
| flexion | light | 2 |
| hinge | light | 2 |
| push | heavy | 2 |
| push | light | 2 |
| squat | heavy | 2 |
| carry | hhr | 0 |
| engine | light | 0 |
| hinge | hhr | 0 |
| pull | heavy | 0 |
| squat | hhr | 0 |

## Movement variety

Top 10 most-picked exercises:

| exercise | times picked |
|---|---:|
| Toes-to-bar | 13 |
| Suitcase carry | 10 |
| Farmer's carry | 10 |
| Push-up | 7 |
| Strict pull-up | 7 |
| Air squat | 7 |
| Bent-over row | 7 |
| Ring row | 4 |
| Kettlebell swing | 4 |
| Power clean | 4 |

## Weekly recommend() verdicts

| Monday | style | band | margin |
|---|---|---|---:|
| 2026-11-02 | - | no strong signal | 0.0 |
| 2026-11-09 | hhr | leaning | 0.3 |
| 2026-11-16 | - | no strong signal | 0.0 |
| 2026-11-23 | hhr | leaning | 0.4 |
| 2026-11-30 | - | no strong signal | 0.0 |
| 2026-12-07 | - | no strong signal | 0.0 |
| 2026-12-14 | - | no strong signal | 0.0 |
| 2026-12-21 | - | no strong signal | 0.0 |
| 2026-12-28 | - | no strong signal | 0.0 |

