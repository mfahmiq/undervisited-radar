# ENTRY-STATUS — Undervisited Radar (u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

- Bounty: $500, deadline 2026-12-06T20:00Z, free entry (no entry fee).
- Entry: Python 3.13, standard library only, `main.py` at the repo root.
- Status: **built and verified locally; NOT pushed, NOT submitted.**
  The parent session handles push, bundle, check, and (only after
  Fahmi says "lanjut") submit.

## What the practice data showed (before any candidate was built)

- Breakouts are steady growers: median last-day visits 829 vs 115 for
  non-breakouts, median last7/first7 growth ratio 3.83 vs 1.15,
  favorites share 0.07 vs 0.05, session 17.1 vs 12.9 min.
- The top of any "most visits on the last day" list is one-day spikes
  (e.g. a flat ~250/day game jumping to 7,498 for one day) that never
  break out — that is why naive rankings score ~0.08/week.
- Breakouts come in three shapes: steady growers (median daily log
  growth ~0.12–0.23/day), new launches with 1–4 days of history
  (~1 in 8 of the high-level ones break out), and flat games that
  only start rising inside the 30 days after the snapshot (invisible
  by construction — the rules say so).
- Platform drift (total daily visits, second half / first half of the
  14 days) separates the practice weeks: breakout weeks 1.088–1.699,
  no-breakout weeks 0.982–1.061.

## Candidate bracket (every candidate scored on the 12 practice snapshots with the official scoring formula; totals out of 12)

Round 1 — naive and first-principles baselines:
- C01 last-day visits: 0.77
- C02 total visits: 0.55
- C03 growth ratio (last7/first7) x level: 0.58
- C04 linear-trend slope x level: 0.35
- C05 exponential projection from last-7 log slope: 0.96
- C06 exponential projection from 14-day log slope: 0.43
- C07 C05 x favorites/session quality: 1.05
- C08 ratio x level / spike penalty: 1.02
- C09 acceleration (last3 vs prior 4 days) x level: 0.81
- C10 14-day log slope x level: 0.49
- C11 robust median-ratio x level: 0.60
- C12 C05 with new-launch age bonus: 0.96
- C13 damped exponential projection + reach-100k gate: 1.02
- C14 C13 x quality: 1.06
- C15 platform-normalized ratio x level: 0.58
- C16 spike-robust (median last-3) damped projection x quality + gate: 1.06

Round 2 — spike-robust growth estimators:
- C17 winsorized log-slope projection: 1.23
- C18 median daily log-ratio x level: 3.20
- C19 winsorized projection + spike filter: 0.95
- C20 median daily log-ratio projection: 2.79
- C21 winsorized projection + gate: 1.23
- C22 winsorized projection x quality + gate: 1.51
- C23 winsorized last-7 slope projection + gate: 0.91
- C24 C22 + up-days requirement: 1.94
- C25 median-ratio projection + gate: 2.79
- C26 winsorized projection x quality, no gate: 1.51
- C27 winsorized projection + gate, damping 0.5: 0.75
- C28 level x smooth growth: 0.46

Round 3 — Theil-Sen log-linear trend (median of all pairwise log
slopes; robust to a single spike day) + fitted level:
- C29 Theil-Sen projection + gate: 4.05
- C30 C29 x quality: 4.62
- C31 C29, growth cap 15%/day: 4.04
- C32 C29, new-launch slope cap: 4.05
- C33 C30, new-launch slope cap: 4.62
- C34 C29, gate 2x the needed visits: 4.93
- C35 C29, no gate: 3.82
- C36 C29 with median-last-3 level: 3.92
- C37 C36 x quality: 4.49
- C38 median-of-halves growth + gate: 1.16
- C39 C29 + slope floor 0.08/day: 4.13
- C40 C29 + drift-strict gate: 4.05
- C41 C30 + drift-strict gate: 4.62
- C42 median-ratio with new-launch split + gate: 2.94

Round 4 — quality weights, damping, gate multiplier, drift empty-list rule:
- D01 C30 + empty list when platform drift < 1.075: 7.62
- D02 C34 (2x gate) + drift-empty: 8.03
- D03 C30, quality weights halved: 5.22
- D04 C30 + growth damping 0.97/day: 5.57
- D05 C30 + damping 0.95/day: 5.47
- D06 C30, gate 1.5x: 5.24
- D07 C30, gate 1.2x: 4.84
- D08 C30 + slope floor: 4.49
- D09 C30, cap 15% + damping 0.97: 5.71 (best on breakout weeks alone)
- D10/D11 C30 + drift-empty at 1.08 / 1.07: 7.62
- D12 C30, new-launch slope cap 0.12: 4.62
- D13/D14 C30, favorites/session weight 1.5: 4.59 / 4.55
- D15 gate 2x + damping 0.97 + drift-empty: 6.79

Round 5 — grid around D09 (cap 15%, damping 0.97, quality 1.0):
- E01 gate 1.0x, quality 0.5: 6.31 (drift-empty on)
- E02 gate 1.5x: 4.22 — gate too strict, lists collapse to 0–1 games
- E03 gate 2.0x: 3.34
- E11 gate 1.0x, quality 0.7: 7.86
- E14 gate 1.5x, no drift-empty: 3.22 (p12 scores 0 — proves the
  drift-empty rule is doing the work on no-breakout weeks)

Round 6 — decoupled rank/gate projections:
- F01 D09 + drift-empty, gate on undamped projection: 7.85
- F06 F01, quality 0.7: 8.45
- F08 D09 + drift-empty, gate on the SAME damped projection: 8.71

Round 7 — stability neighbourhood of F08 (cap 15%, damp 0.97,
quality 1.0, gate 1.0x, drift-empty 1.075):
- G01 F08 base: 8.71
- G02 damp 0.96: 8.05
- G03 damp 0.98: 8.60
- G04 cap 13%: 8.20
- G05 cap 17%: 8.73
- G06 quality 0.7: 7.86
- G08 gate 0.9x: 8.43
- G09 gate 1.1x: 8.45
- G10 drift-empty 1.06: 7.71 (p12 no longer emptied)
- G11 drift-empty 1.085: 8.71

## Pairwise tournament (single elimination, seeded by total score; winner = higher total, tie-breaks: passes @0.4, then @0.6)

Quarter-finals:
- F-A cap 17% (8.73) beat F-H no-damp 1x gate (7.62)
- F-D decoupled gate quality 0.7 (8.45) beat F-E gate 1.1x (8.45) on the 0.6-bar tie-break (6 vs 4)
- F-C damp 0.98 (8.60) beat F-F gate 0.9x (8.43)
- F-B cap 15% (8.71) beat F-G 2x gate no damp (8.03)

Semi-finals:
- F-A (8.73) beat F-D (8.45)
- F-B (8.71) beat F-C (8.60)

Final:
- **F-A (8.73) beat F-B (8.71)** — margin 0.018, effectively tied,
  but F-A wins the bracket and is the more central point of the
  stable neighbourhood (cap 15–17%, damp 0.97–0.98 all score 8.6+).

## Champion (F-A) — built as main.py

- Theil-Sen log-linear trend per game (median pairwise log slope),
  fitted level on the last day.
- 30-day projection: daily growth floored at 0, capped at 17%/day,
  decaying 3% per day, from the fitted level.
- Multiplied by staying power: (0.5 + favorites-share/0.2) x
  (0.5 + session-minutes/30), each share capped.
- Listed only if projected 30-day visits >= 100,000 - current visits.
- Ranked by projected visits, highest first, at most 10.
- Empty list when platform drift (second-half / first-half total
  daily visits) < 1.075.
- Deterministic (ties break on game id), stdlib only, ~60 ms per
  snapshot (cap is 2 s).

### Why F-A won the bracket

The final was decided by 0.018 points, so the choice between F-A and
F-B is not really about the score — it is about where each one sits
inside the stable neighbourhood. Every nearby configuration (cap
15–17%, damping 0.97–0.98, gate 0.9x–1.1x) scores 8.4 or better, and
F-A sits in the middle of that plateau rather than on its edge, so
small differences between the practice snapshots and the hidden test
set are less likely to move it off a cliff. The drift-empty rule is
the single biggest contributor: without it the same configuration
drops from 8.71 to the 4–5 range, because any pick at all on a
no-breakout week scores 0.

## Practice scores — kit checker (node examples/reference/checker/pack/main.ts), bar 0.4

| case | kind | breakouts | picks | correct | score | pass |
|------|------|-----------|-------|---------|-------|------|
| ex1 | example | 1 | 1 | 1 | 1.0000 | yes |
| p01 | quiet | 2 | 3 | 1 | 0.2346 | no |
| p02 | quiet | 2 | 2 | 2 | 1.0000 | yes |
| p03 | quiet | 3 | 3 | 2 | 0.7039 | yes |
| p04 | normal | 5 | 6 | 3 | 0.5275 | yes |
| p05 | normal | 4 | 6 | 2 | 0.4935 | yes |
| p06 | normal | 7 | 8 | 4 | 0.5681 | yes |
| p07 | viral | 15 | 9 | 6 | 0.6311 | yes |
| p08 | viral | 14 | 10 | 7 | 0.8701 | yes |
| p09 | viral | 16 | 10 | 7 | 0.7026 | yes |
| p10 | none | 0 | 0 | — | 1.0000 | yes |
| p11 | none | 0 | 0 | — | 1.0000 | yes |
| p12 | none | 0 | 0 | — | 1.0000 | yes |

Total practice score 8.7314 / 12 (plus ex1 1.0). 12 of 13 dev cases
pass at the 0.4 bar. All 9 breakout weeks score >= 0.2 (8 of 9
>= 0.4, 5 of 9 >= 0.6); all 3 no-breakout weeks score 1.0.

The only miss, p01 (0.23), is a 2-breakout quiet week where one
breakout is a 3-day-old launch whose daily series is falling
(1,195 -> 954 -> 810) — a shape the growth-based ranker cannot
credit — and the other needs 75,000 more visits from a 1,588/day
level. Two runs of every case were byte-identical (deterministic),
and the no-argument /input -> /output path was verified to match
the explicit-argument path exactly.

## Files

- main.py — the program (written, then edited again in a later pass:
  the pairwise-slope loop was split out into its own helper)
- README.md — badges, method, results, caveats (written over 3 passes)
- LICENSE — MIT
- .makefun/owner.json — claim file, wallet EmxMs7b4c1ZWGwU24Qzau6Wv3bFBNjTqKpYcS9kRYWLX
- ENTRY-STATUS.md — this file
