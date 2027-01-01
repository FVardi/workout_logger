# Training advisor - two-month synthetic simulation report

Not real data. A closed-loop check: the simulated trainee always follows `advise()`'s top pick, three sessions/week, one heavy piece then four workout pieces (see `docs/GUIDE.md`, "Capacity arithmetic"). Regenerate with `python -m training.simulate`. See `docs/AUDIT.md` for which constants this can and can't validate.

- Dictionary version: 13
- Period: 2026-11-02 to 2026-12-30 (26 sessions)
- Total pieces logged: 129
- Distinct exercises used: 31 / 31 pattern-bearing exercises in the dictionary
- **1 session(s) had no candidates for a requested mode** - see below

## Final EWMA scores per (pattern, style) cell

score = -log(ewma / MEMORY_K). 0 = exactly on target, positive = behind (grows without bound as neglect continues; `inf` means never trained at that style at all), negative = ahead. Sorted worst (most behind) first.

| pattern | style | score |
|---|---|---:|
| hinge | heavy | -0.09 |
| pull | heavy | -0.18 |
| push | light | -0.20 |
| squat | hhr | -0.27 |
| push | hhr | -0.33 |
| squat | heavy | -0.39 |
| pull | light | -0.40 |
| hinge | hhr | -0.47 |
| squat | light | -0.48 |
| push | heavy | -0.49 |
| hinge | light | -0.54 |
| pull | hhr | -0.58 |
| brace | light | -0.70 |
| brace | hhr | -0.82 |
| engine | light | -1.07 |
| flexion | light | -1.13 |

## Longest gaps at end of simulation

No hard overdue clock exists any more - a neglected cell's score grows without bound on its own (see `docs/GUIDE.md`'s Scoring section), but nothing forces a specific cell above the others by a fixed date. This table is the sanity check for that removal: days since each admissible cell was literally last trained, as of the end of the run. Sorted worst first - if anything here looks uncomfortably large, that's the signal the clock used to suppress by construction rather than by ranking.

| pattern | style | days since last touched |
|---|---|---:|
| pull | heavy | 9 |
| push | light | 9 |
| squat | hhr | 9 |
| hinge | heavy | 5 |
| pull | light | 5 |
| squat | light | 5 |
| brace | light | 2 |
| engine | light | 2 |
| hinge | hhr | 2 |
| pull | hhr | 2 |
| push | heavy | 2 |
| brace | hhr | 0 |
| flexion | light | 0 |
| hinge | light | 0 |
| push | hhr | 0 |
| squat | heavy | 0 |

## Movement variety

Top 10 most-picked exercises:

| exercise | times picked |
|---|---:|
| Toes-to-bar | 14 |
| Suitcase carry | 10 |
| Farmer's carry | 9 |
| Air squat | 8 |
| Kettlebell swing | 8 |
| Strict pull-up | 7 |
| Bent-over row | 7 |
| Deadlift | 6 |
| Push-up | 5 |
| Ring row | 4 |

## Weekly recommend() verdicts

| Monday | style | band | margin |
|---|---|---|---:|
| 2026-11-02 | - | no strong signal | 0.0 |
| 2026-11-09 | - | no strong signal | 0.1 |
| 2026-11-16 | - | no strong signal | 0.3 |
| 2026-11-23 | - | no strong signal | 0.2 |
| 2026-11-30 | - | no strong signal | 0.0 |
| 2026-12-07 | - | no strong signal | 0.0 |
| 2026-12-14 | - | no strong signal | 0.0 |
| 2026-12-21 | - | no strong signal | 0.0 |
| 2026-12-28 | - | no strong signal | 0.0 |

## Empty-candidate events

| date | mode |
|---|---|
| 2026-11-23 | workout |

