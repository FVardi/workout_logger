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
| pull | heavy | -0.03 |
| push | light | -0.11 |
| push | hhr | -0.27 |
| squat | heavy | -0.30 |
| hinge | heavy | -0.35 |
| squat | hhr | -0.38 |
| hinge | light | -0.41 |
| push | heavy | -0.55 |
| squat | light | -0.56 |
| pull | hhr | -0.56 |
| brace | hhr | -0.65 |
| pull | light | -0.67 |
| hinge | hhr | -0.69 |
| brace | light | -0.74 |
| flexion | light | -0.96 |
| engine | light | -1.08 |

## Longest gaps at end of simulation

No hard overdue clock exists any more - a neglected cell's score grows without bound on its own (see `docs/GUIDE.md`'s Scoring section), but nothing forces a specific cell above the others by a fixed date. This table is the sanity check for that removal: days since each admissible cell was literally last trained, as of the end of the run. Sorted worst first - if anything here looks uncomfortably large, that's the signal the clock used to suppress by construction rather than by ranking.

| pattern | style | days since last touched |
|---|---|---:|
| pull | heavy | 12 |
| push | light | 12 |
| hinge | light | 7 |
| pull | hhr | 5 |
| push | hhr | 5 |
| squat | heavy | 5 |
| brace | hhr | 2 |
| flexion | light | 2 |
| hinge | heavy | 2 |
| pull | light | 2 |
| squat | hhr | 2 |
| brace | light | 0 |
| engine | light | 0 |
| hinge | hhr | 0 |
| push | heavy | 0 |
| squat | light | 0 |

## Movement variety

Top 10 most-picked exercises:

| exercise | times picked |
|---|---:|
| Toes-to-bar | 13 |
| Suitcase carry | 9 |
| Kettlebell swing | 9 |
| Farmer's carry | 9 |
| Air squat | 8 |
| Strict pull-up | 7 |
| Bent-over row | 7 |
| Deadlift | 6 |
| Ring row | 5 |
| Push-up | 5 |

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

