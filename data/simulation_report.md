# Training advisor - two-month synthetic simulation report

Not real data. A closed-loop check: the simulated trainee always follows `advise()`'s top pick, three sessions/week, one heavy piece then four workout pieces (see `docs/GUIDE.md`, "Capacity arithmetic"). Regenerate with `python -m training.simulate`. See `docs/AUDIT.md` for which constants this can and can't validate.

- Dictionary version: 12
- Period: 2026-11-02 to 2026-12-30 (26 sessions)
- Total pieces logged: 130
- Distinct exercises used: 31 / 31 pattern-bearing exercises in the dictionary

## Final EWMA scores per (pattern, style) cell

score = -log(ewma / MEMORY_K). 0 = exactly on target, positive = behind (grows without bound as neglect continues; `inf` means never trained at that style at all), negative = ahead. Sorted worst (most behind) first.

| pattern | style | score |
|---|---|---:|
| squat | hhr | -0.08 |
| squat | heavy | -0.11 |
| hinge | light | -0.13 |
| push | light | -0.13 |
| hinge | hhr | -0.19 |
| pull | heavy | -0.21 |
| push | heavy | -0.30 |
| hinge | heavy | -0.33 |
| push | hhr | -0.34 |
| squat | light | -0.38 |
| pull | hhr | -0.39 |
| brace | light | -0.40 |
| brace | hhr | -0.46 |
| pull | light | -0.55 |
| flexion | light | -0.62 |
| engine | light | -0.74 |

## Longest gaps at end of simulation

No hard overdue clock exists any more - a neglected cell's score grows without bound on its own (see `docs/GUIDE.md`'s Scoring section), but nothing forces a specific cell above the others by a fixed date. This table is the sanity check for that removal: days since each admissible cell was literally last trained, as of the end of the run. Sorted worst first - if anything here looks uncomfortably large, that's the signal the clock used to suppress by construction rather than by ranking.

| pattern | style | days since last touched |
|---|---|---:|
| hinge | hhr | 9 |
| pull | hhr | 9 |
| push | hhr | 9 |
| squat | hhr | 9 |
| brace | hhr | 5 |
| pull | heavy | 5 |
| brace | light | 2 |
| hinge | light | 2 |
| push | light | 2 |
| squat | heavy | 2 |
| engine | light | 0 |
| flexion | light | 0 |
| hinge | heavy | 0 |
| pull | light | 0 |
| push | heavy | 0 |
| squat | light | 0 |

## Movement variety

Top 10 most-picked exercises:

| exercise | times picked |
|---|---:|
| Toes-to-bar | 14 |
| Air squat | 10 |
| Suitcase carry | 9 |
| Farmer's carry | 8 |
| Ring row | 6 |
| Kettlebell swing | 6 |
| Push-up | 6 |
| Devil's press | 6 |
| Deadlift | 5 |
| Strict pull-up | 5 |

## Weekly recommend() verdicts

| Monday | style | band | margin |
|---|---|---|---:|
| 2026-11-02 | - | no strong signal | 0.0 |
| 2026-11-09 | - | no strong signal | 0.2 |
| 2026-11-16 | - | no strong signal | 0.0 |
| 2026-11-23 | - | no strong signal | 0.1 |
| 2026-11-30 | - | no strong signal | 0.0 |
| 2026-12-07 | - | no strong signal | 0.0 |
| 2026-12-14 | - | no strong signal | 0.0 |
| 2026-12-21 | - | no strong signal | 0.0 |
| 2026-12-28 | - | no strong signal | 0.0 |

