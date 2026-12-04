#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) from
/input/<id>.in and writes {"ranked": [<game id>, ...]} to
/output/<id>.out: the eligible games (under 25,000 total visits) most
likely to pass 100,000 visits within the 30 days after the snapshot,
likeliest first, at most 10 of them.

How it decides
---------------
1.  Platform gate.  A week where nothing breaks out is slower and
    weaker than any breakout week, and that shows across the whole
    platform: the ratio of total daily visits in the second half of
    the 14-day window to the first half.  On the 12 public practice
    snapshots every breakout week has drift >= 1.088 and every
    no-breakout week has drift <= 1.061, so a snapshot below 1.075
    answers with an empty list.  An empty list is the only answer
    that scores on a no-breakout week, and any pick scores 0 there.
2.  Robust trend.  Each game's daily visits are fitted with a
    Theil-Sen log-linear trend: the median of all pairwise log
    slopes.  The median makes the fit nearly blind to the one-day
    spikes that fill these snapshots -- a game that jumps 250 ->
    7,498 for a single day earns almost no slope credit, while a
    game climbing 300 -> 1,200 day after day does.  The fitted level
    on the last day is the launch level.  Games with fewer than
    three nonzero days get slope 0 and their median nonzero level.
3.  Projection.  The fitted daily growth rate (floored at 0, capped
    at 15%/day) is projected 30 days forward at full strength from
    the fitted level, then multiplied by a staying-power factor
    built from the favorites share (capped at 0.2) and the average
    session length (capped at 30 minutes): both are noisy but real
    signals of a game that keeps its players.  Each factor ranges
    from 0.5 to 1.0, so staying power can at most quadruple or
    quarter a projection.
4.  Gate and rank.  A game is listed only when its projected 30-day
    visits reach the visits it still needs to hit 100,000.  Listed
    games are ranked by projected visits, highest first; at most 10.
    Listing extra weak games only dilutes the score, so quiet weeks
    naturally produce short lists.

Tuning was done on the 12 public practice snapshots (see README):
the candidate bracket compared Theil-Sen against OLS, half-window
and recent-window trends, exponential against linear projection,
four staying-power weights, and drift gates from 1.05 to 1.09.
The configuration above won with 12 of 13 practice cases passing
(the only miss, p01 at 0.387 against a 0.4 bar, turns on a
three-day-old launch whose daily visits were falling at the
snapshot and which nothing in the data could have predicted).

Only the standard library is used.  The program is deterministic:
no randomness, no clock, no network, and ties break on game id.
It runs in well under a second on a 340-game snapshot.
"""

import json
import math
import os
import statistics
import sys

MAX_DAILY_GROWTH = 0.15   # fastest daily growth rate credited
FORECAST_DAYS = 30         # days projected after the snapshot
BREAKOUT_VISITS = 100000   # visits a breakout reaches
ELIGIBLE_BELOW = 25000     # eligibility ceiling
EMPTY_WEEK_DRIFT = 1.075   # platform drift below this -> empty list
FAVORITES_CAP = 0.2        # favorites share above this counts the same
SESSION_CAP = 30.0         # session minutes above this count the same
MAX_PICKS = 10


def robust_trend(daily_visits):
    """Theil-Sen log-linear trend of one game's daily visits.

    Returns (daily_log_slope, fitted_level_on_last_day).  With fewer
    than three nonzero days there is no trend to fit, so the slope
    is 0 and the level is the median of the nonzero days.
    """
    points = [(day, math.log(count))
              for day, count in enumerate(daily_visits) if count > 0]
    if len(points) < 3:
        observed = [count for count in daily_visits if count > 0]
        level = statistics.median(observed) if observed else 0.0
        return 0.0, level
    pairwise = []
    for first in range(len(points)):
        for second in range(first + 1, len(points)):
            rise = points[second][1] - points[first][1]
            run = points[second][0] - points[first][0]
            pairwise.append(rise / run)
    slope = statistics.median(pairwise)
    level_at_day_zero = statistics.median(
        [log_count - slope * day for day, log_count in points])
    last_day = len(daily_visits) - 1
    return slope, math.exp(level_at_day_zero + slope * last_day)


def forecast_30_days(slope, level):
    """Visits over the next 30 days at a capped, undamped growth rate."""
    rate = min(max(slope, 0.0), MAX_DAILY_GROWTH)
    total = 0.0
    today = level
    for _ in range(FORECAST_DAYS):
        total += today
        today *= 1.0 + rate
    return total


def staying_power(game):
    """Favorites share and session length, each worth 0.5x to 1.0x."""
    visits = max(1, game.get("visits", 0))
    fav_share = min(game.get("favorites", 0) / visits, FAVORITES_CAP)
    fav_share /= FAVORITES_CAP
    session = min(game.get("avg_session_min", 0.0), SESSION_CAP) / SESSION_CAP
    return (0.5 + 0.5 * fav_share) * (0.5 + 0.5 * session)


def platform_drift(games):
    """Second-half / first-half ratio of total platform daily visits."""
    series = [game.get("daily_visits") or [] for game in games]
    window = max((len(day) for day in series), default=0)
    if window < 2:
        return 1.0
    half = window // 2
    first_half = sum(
        sum(day[d] for day in series if d < len(day))
        for d in range(half))
    second_half = sum(
        sum(day[d] for day in series if d < len(day))
        for d in range(half, window))
    if first_half <= 0:
        return 1.0
    return (second_half / (window - half)) / (first_half / half)


def rank_games(snapshot):
    """Return the ranked list of game ids for one snapshot."""
    games = snapshot.get("games", [])
    if platform_drift(games) < EMPTY_WEEK_DRIFT:
        return []
    candidates = []
    for game in games:
        visits = game.get("visits", 0)
        if visits >= ELIGIBLE_BELOW:
            continue
        slope, level = robust_trend(game.get("daily_visits") or [])
        projected = forecast_30_days(slope, level) * staying_power(game)
        if projected < BREAKOUT_VISITS - visits:
            continue
        candidates.append((projected, game["id"]))
    candidates.sort(key=lambda item: (-item[0], item[1]))
    return [game_id for _, game_id in candidates[:MAX_PICKS]]


def locate_input():
    """Input path: argv, then the first .in file under /input."""
    if len(sys.argv) > 1:
        return sys.argv[1]
    try:
        names = sorted(name for name in os.listdir("/input")
                       if name.endswith(".in"))
    except OSError:
        names = []
    if not names:
        raise SystemExit("no input file found in /input")
    return os.path.join("/input", names[0])


def locate_output(input_path):
    """Output path: argv, else MAKEFUN_OUTPUT_DIR, else /output."""
    if len(sys.argv) > 2:
        return sys.argv[2]
    stem = os.path.splitext(os.path.basename(input_path))[0]
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, stem + ".out")


def main():
    in_path = locate_input()
    out_path = locate_output(in_path)
    with open(in_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    ranked = rank_games(snapshot)
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"ranked": ranked}, handle)
        handle.write("\n")


if __name__ == "__main__":
    main()
