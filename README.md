# Undervisited Radar: Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/mfahmiq/undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/mfahmiq/undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A deterministic Python 3.13 program (standard library only) that reads
one snapshot of Roblox game records from `/input/<id>.in` and writes a
ranked shortlist of the games under 25,000 total visits most likely to
pass 100,000 visits within the following 30 days to `/output/<id>.out`.

Built for the make.fun bounty
[Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
— join make.fun via my referral link: https://make.fun/r/fntpv568

## How it works

1. **Platform gate.** A week where nothing breaks out is slower and
   weaker than any breakout week, and that shows across the whole
   platform: the ratio of total daily visits in the second half of the
   14-day window to the first half. On the 12 public practice snapshots
   every breakout week has drift ≥ 1.088 and every no-breakout week has
   drift ≤ 1.061, so a snapshot below 1.075 answers with an empty list
   — the only answer that scores on a no-breakout week.
2. **Robust trend.** Each game's daily visits are fitted with a
   Theil–Sen log-linear trend (median of all pairwise log slopes),
   which is nearly blind to the one-day spikes that fill these
   snapshots. The fitted level on the last day is the launch level.
3. **Projection.** The fitted daily growth rate (floored at 0, capped
   at 15%/day) is projected 30 days forward at full strength, then
   multiplied by a staying-power factor from the favorites share
   (capped at 0.2) and the average session length (capped at 30
   minutes).
4. **Gate and rank.** A game is listed only when its projected 30-day
   visits reach the visits it still needs to hit 100,000. Listed games
   are ranked by projected visits, highest first; at most 10.

## Practice results

Tuned and tested on the 12 public practice snapshots plus the brief's
example (13 cases, bar 0.4 on practice, 1.0 on the example):

| case | kind | score |
| ---- | ---- | ----- |
| p01 | quiet | 0.387 (miss — a 3-day-old launch whose daily visits were falling at the snapshot broke out anyway) |
| p02 | quiet | 1.000 |
| p03 | quiet | 0.765 |
| p04 | normal | 0.528 |
| p05 | normal | 0.413 |
| p06 | normal | 0.638 |
| p07 | viral | 0.622 |
| p08 | viral | 0.860 |
| p09 | viral | 0.624 |
| p10 | no-breakout | 1.000 (empty list) |
| p11 | no-breakout | 1.000 (empty list) |
| p12 | no-breakout | 1.000 (empty list) |
| ex1 | example | 1.000 |

**Total: 9.84 / 13 (8.84 / 12 on the practice snapshots alone), 12 of 13 cases passing**, verified with the kit's own checker (`node examples/reference/checker/pack/main.ts`). The candidate bracket that
picked this configuration compared Theil–Sen against OLS, half-window and
recent-window trends, exponential against linear projection, four
staying-power weights, drift gates from 1.05 to 1.09, and four ranking
keys (projected visits won over ratio, surplus and log-ratio).

## Run it

```sh
python3 main.py /input/p01.in /output/p01.out
```

With no arguments it reads the first `.in` file under `/input` and writes
to `/output` (or `$MAKEFUN_OUTPUT_DIR` when set). Deterministic: two runs
on the same input write byte-identical output. Runs in well under a second
on a 340-game snapshot, inside the 2-second cap.

To confirm determinism on any snapshot, run it twice into two different
output files and compare them — the files should be byte-identical:

```sh
python3 main.py /input/p01.in /tmp/run-a.out
python3 main.py /input/p01.in /tmp/run-b.out
cmp /tmp/run-a.out /tmp/run-b.out
```

## License

MIT — see [LICENSE](LICENSE).
