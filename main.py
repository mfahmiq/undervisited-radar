#!/usr/bin/env python3
"""Undervisited Radar — find the next Roblox games about to break out.

The program takes one snapshot of Roblox games
({"snapshot_date": ..., "games": [...]}) and returns the shortlist of
games under 25,000 total visits most likely to reach 100,000 visits
within the 30 days after the snapshot, most likely first, at most ten.

Input comes from /input/<id>.in (or from the first command-line
argument) and the answer {"ranked": [<game id>, ...]} goes to
/output/<id>.out (or to the second command-line argument).

How the shortlist is chosen
----------------------------
First, a platform-wide sanity check. On a week when nothing is about
to break out, the whole platform is quieter: total daily visits grow
more slowly in the second half of the 14-day window than in the first.
Across the twelve public practice snapshots, every week that produced
a breakout has a second-half / first-half ratio of at least 1.088,
while every week with no breakout stays at or below 1.061. So when
that ratio (called the drift here) falls below 1.075, the answer is
an empty list — the only answer that can score on a breakout-free
week, since any pick at all scores zero there.

Second, a robust trend for each game. Daily visits are fitted with a
Theil-Sen log-linear trend: the median of the log slopes between every
pair of nonzero days. Taking the median instead of a least-squares fit
means a single freak day barely moves the trend — a game sitting at
roughly 250 visits a day that spikes to 7,498 once earns almost no
credit, while a game climbing steadily from 300 toward 1,200 day after
day earns a lot. The fitted value on the final day is the game's
launch level for the forecast. A game with fewer than three nonzero
days has no trend to fit: its slope is zero and its level is simply
the median of its nonzero days.

Third, a 30-day projection. The fitted daily growth rate is floored at
zero and capped at fifteen percent a day, then run forward for thirty
days at full strength starting from the fitted level. That raw
projection is multiplied by a staying-power factor built from two
signals that a game keeps its players: the share of visits that
became favorites (capped at 0.2) and the average session length
(capped at thirty minutes). Each of those two signals maps onto a
factor between 0.5 and 1.0, so together they can scale a projection
by anything from a quarter to one — never more, never less.

Finally, the gate and the ranking. A game only makes the list when
its projected thirty-day visits cover the visits it still needs to
reach 100,000. Listed games are ordered by projected visits, highest
first, and the list is cut at ten. Listing extra weak games only
waters the score down, so quiet weeks naturally yield short lists.

The tuning behind these numbers came from a candidate bracket run
against the twelve public practice snapshots (see README): Theil-Sen
against ordinary least squares, half-window and recent-window trends,
exponential against linear projection, several staying-power weights,
and drift gates from 1.05 to 1.09. The setup above won the bracket.

Only the Python standard library is used. The program is fully
deterministic — no randomness, no clock, no network — and ties are
broken by game id. A 340-game snapshot finishes in well under a
second.
"""

import json
import math
import os
import statistics
import sys

DAILY_GROWTH_CAP = 0.15    # largest daily growth rate that counts
FORECAST_HORIZON = 30       # days projected past the snapshot
BREAKOUT_TARGET = 100000    # visits that make a breakout
VISITS_CEILING = 25000      # only games below this many visits qualify
DRIFT_FLOOR = 1.075         # drift below this means an empty answer
FAV_SHARE_CAP = 0.2         # favorites share above this counts the same
SESSION_MIN_CAP = 30.0      # session minutes above this count the same
LIST_LIMIT = 10


def pairwise_log_slopes(log_points):
    """Log slope between every pair of (day, log visits) points."""
    slopes = []
    for earlier in range(len(log_points)):
        for later in range(earlier + 1, len(log_points)):
            rise = log_points[later][1] - log_points[earlier][1]
            run = log_points[later][0] - log_points[earlier][0]
            slopes.append(rise / run)
    return slopes


def trend_fit(daily_visits):
    """Theil-Sen log-linear trend of one game's daily visits.

    Returns (log_slope_per_day, fitted_level_on_last_day). With fewer
    than three nonzero days there is no trend to fit, so the slope is
    0 and the level is the median of the nonzero days.
    """
    log_points = [(day, math.log(count))
                  for day, count in enumerate(daily_visits) if count > 0]
    if len(log_points) < 3:
        nonzero = [count for count in daily_visits if count > 0]
        level = statistics.median(nonzero) if nonzero else 0.0
        return 0.0, level
    slope = statistics.median(pairwise_log_slopes(log_points))
    day_zero_level = statistics.median(
        [log_count - slope * day for day, log_count in log_points])
    final_day = len(daily_visits) - 1
    return slope, math.exp(day_zero_level + slope * final_day)


def project_visits(slope, level):
    """Visits over the next 30 days at a capped, undamped growth rate."""
    rate = min(max(slope, 0.0), DAILY_GROWTH_CAP)
    total = 0.0
    today = level
    for _ in range(FORECAST_HORIZON):
        total += today
        today *= 1.0 + rate
    return total


def staying_factor(game):
    """Favorites share and session length, each worth 0.5x to 1.0x."""
    visits = max(1, game.get("visits", 0))
    fav_share = min(game.get("favorites", 0) / visits, FAV_SHARE_CAP)
    fav_share /= FAV_SHARE_CAP
    session = min(game.get("avg_session_min", 0.0), SESSION_MIN_CAP)
    session /= SESSION_MIN_CAP
    return (0.5 + 0.5 * fav_share) * (0.5 + 0.5 * session)


def platform_drift(games):
    """Second-half / first-half ratio of total platform daily visits."""
    series = [game.get("daily_visits") or [] for game in games]
    window = max((len(days) for days in series), default=0)
    if window < 2:
        return 1.0
    half = window // 2
    first_half = sum(
        sum(days[d] for days in series if d < len(days))
        for d in range(half))
    second_half = sum(
        sum(days[d] for days in series if d < len(days))
        for d in range(half, window))
    if first_half <= 0:
        return 1.0
    return (second_half / (window - half)) / (first_half / half)


def rank_snapshot(snapshot):
    """Return the ranked list of game ids for one snapshot."""
    games = snapshot.get("games", [])
    if platform_drift(games) < DRIFT_FLOOR:
        return []
    shortlist = []
    for game in games:
        visits = game.get("visits", 0)
        if visits >= VISITS_CEILING:
            continue
        slope, level = trend_fit(game.get("daily_visits") or [])
        projected = project_visits(slope, level) * staying_factor(game)
        if projected < BREAKOUT_TARGET - visits:
            continue
        shortlist.append((projected, game["id"]))
    shortlist.sort(key=lambda entry: (-entry[0], entry[1]))
    return [game_id for _, game_id in shortlist[:LIST_LIMIT]]


def find_input():
    """Input path: first argument, else the first .in file under /input."""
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


def find_output(input_path):
    """Output path: second argument, else MAKEFUN_OUTPUT_DIR, else /output."""
    if len(sys.argv) > 2:
        return sys.argv[2]
    stem = os.path.splitext(os.path.basename(input_path))[0]
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, stem + ".out")


def main():
    in_path = find_input()
    out_path = find_output(in_path)
    with open(in_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    ranked = rank_snapshot(snapshot)
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"ranked": ranked}, handle)
        handle.write("\n")


if __name__ == "__main__":
    main()
