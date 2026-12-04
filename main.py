#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) from
/input/<id>.in and writes {"ranked": [<game id>, ...]} to
/output/<id>.out: the eligible games (under 25,000 total visits) most
likely to pass 100,000 visits within the 30 days after the snapshot,
likeliest first, at most 10 of them.

Method (tournament champion, tuned on the 12 public practice
snapshots; see ENTRY-STATUS.md for the full candidate list and bracket):

1.  Week gate.  A week where nothing breaks out is "slower and weaker
    still", and that shows in the whole platform: the ratio of total
    daily visits in the second half of the 14-day window to the first
    half.  On the practice snapshots every breakout week has drift
    >= 1.088 and every no-breakout week has drift <= 1.061, so a
    snapshot with drift below 1.075 answers with an empty list.  An
    empty list is the only answer that scores on a no-breakout week,
    and any pick scores 0 there.
2.  Per-game growth.  Each game's daily visits are fitted with a
    Theil-Sen log-linear trend (median of all pairwise log slopes),
    which is robust to the single-day spikes that fill these
    snapshots: a game that jumps 250 -> 7,498 for one day gets almost
    no slope credit, while a game climbing 300 -> 1,200 day after day
    does.  The fitted level at the last day is the launch level.
3.  Projection.  The fitted daily growth rate (floored at 0, capped
    at 17%/day) is projected 30 days forward, decaying 3% a day
    (growth does not last forever), from the fitted level.  The
    projection is multiplied by a staying-power factor from the
    favorites share (capped at 0.2) and the average session length
    (capped at 30 minutes): both are noisy but real signals of a
    game that keeps its players.
4.  Gate and rank.  A game is listed only when its projected 30-day
    visits reach the visits it still needs to hit 100,000.  Listed
    games are ranked by projected visits, highest first; at most 10.
    Listing extra weak games only dilutes the score, so quiet weeks
    naturally produce short lists.

Only the standard library is used.  The program is deterministic:
no randomness, no clock, no network, and ties break on game id.
It runs in well under a second on a 340-game snapshot.
"""

import json
import math
import os
import statistics
import sys

CAP = 0.17          # fastest daily growth rate credited (17%/day)
DAMP = 0.97         # growth rate decays 3% per projected day
HORIZON = 30        # days projected after the snapshot
TARGET = 100000     # visits a breakout reaches
MAX_VISITS = 25000  # eligibility ceiling
DRIFT_EMPTY = 1.075  # platform drift below this -> empty list
MAX_PICKS = 10


def theil_sen(daily):
    """Robust log-linear trend of daily visits.

    Returns (slope, level): the median pairwise slope of log visits
    against day, and the fitted level on the last day.  Games with
    fewer than three nonzero days get slope 0 and their median
    nonzero level, so brand-new launches are not credited with
    growth they have not shown.
    """
    points = [(i, math.log(v)) for i, v in enumerate(daily) if v > 0]
    if len(points) < 3:
        nonzero = [v for v in daily if v > 0]
        level = statistics.median(nonzero) if nonzero else 0.0
        return 0.0, level
    slopes = []
    for a in range(len(points)):
        for b in range(a + 1, len(points)):
            slopes.append((points[b][1] - points[a][1])
                          / (points[b][0] - points[a][0]))
    slope = statistics.median(slopes)
    intercept = statistics.median([y - slope * x for x, y in points])
    level = math.exp(intercept + slope * (len(daily) - 1))
    return slope, level


def project(slope, level):
    """30-day visits from a fitted level and daily growth rate."""
    rate = min(max(slope, 0.0), CAP)
    total = 0.0
    current = level
    for _ in range(HORIZON):
        total += current
        current *= 1.0 + rate
        rate *= DAMP
    return total


def staying_power(game):
    """Favorites share and session length, each worth up to 2x."""
    visits = max(1, game.get("visits", 0))
    fav_share = min(game.get("favorites", 0) / visits, 0.2) / 0.2
    session = min(game.get("avg_session_min", 0.0), 30.0) / 30.0
    return (0.5 + fav_share) * (0.5 + session)


def platform_drift(games):
    """Second-half / first-half ratio of total platform daily visits."""
    if not games:
        return 1.0
    series = [g.get("daily_visits") or [] for g in games]
    n = max((len(day) for day in series), default=0)
    if n < 2:
        return 1.0
    half = n // 2
    first = sum(sum(day[d] for day in series if d < len(day))
                for d in range(half))
    second = sum(sum(day[d] for day in series if d < len(day))
                 for d in range(half, n))
    if first <= 0:
        return 1.0
    return (second / (n - half)) / (first / half)


def rank(snapshot):
    games = snapshot.get("games", [])
    if platform_drift(games) < DRIFT_EMPTY:
        return []
    scored = []
    for game in games:
        visits = game.get("visits", 0)
        if visits >= MAX_VISITS:
            continue
        slope, level = theil_sen(game.get("daily_visits") or [])
        projected = project(slope, level) * staying_power(game)
        if projected < TARGET - visits:
            continue
        scored.append((projected, game["id"]))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [game_id for _, game_id in scored[:MAX_PICKS]]


def find_input():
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


def main():
    in_path = find_input()
    stem = os.path.splitext(os.path.basename(in_path))[0]
    if len(sys.argv) > 2:
        out_path = sys.argv[2]
    else:
        out_path = os.path.join("/output", stem + ".out")
    with open(in_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    ranked = rank(snapshot)
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"ranked": ranked}, handle)
        handle.write("\n")


if __name__ == "__main__":
    main()
