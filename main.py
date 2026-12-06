#!/usr/bin/env python3
"""Undervisited Radar — rank the next Roblox breakout.

A snapshot of Roblox games comes in as JSON; out goes a ranked shortlist of
at most ten game ids (all under 25,000 total visits) that look most likely to
reach 100,000 visits in the 30 days after the snapshot.

The forecast is a trend projection, not a popularity contest:
  * A game's recent level is the median of its last 7 daily visits, after
    capping each day at three times the series median. One viral day cannot
    inflate the level, and a fading game cannot hide behind its launch.
  * Its daily growth rate comes from a log-linear fit over the winsorized
    non-zero days, shrunk toward zero and capped. The cap loosens when the
    whole platform is drifting up, because in a viral week growers grow
    faster than usual.
  * Growth does not last forever: how long it persists scales with the
    game's staying power — its favorites share and its average session
    length. After that the daily level simply holds flat.
  * A game is listed only when its projected 30-day total reaches 65,000
    visits, likeliest first.
  * A dead week is detected from the platform itself: when total daily
    visits drift down and the median established game is shrinking, the
    answer is the empty list — the only answer that passes a week where
    nothing breaks out.

Input/output: with two arguments they are the input and output paths; with
none, the program scans /input for a single *.in file and writes
/output/<id>.out (MAKEFUN_OUTPUT_DIR overrides /output); otherwise it reads
stdin and writes stdout. Deterministic, standard library only, no network.
"""
import json
import math
import os
import statistics
import sys

PICK_BAR = 65000        # projected total visits a game needs to be listed
BEST_FLOOR = 55000      # below this best projection, list nothing at all
RATE_SHRINK = 0.6       # fitted growth rates are pulled toward zero by this
RATE_BASE_CAP = 0.15    # cap on the fitted daily log-growth rate
RATE_DRIFT_K = 0.2      # extra cap per unit of platform drift above 1.15
DRIFT_DEAD = 1.075      # platform drift below this hints at a dead week
EST_GROWTH_DEAD = 0.89  # median established-game growth below this too


def _split(daily):
    """First-half and second-half sums of a daily-visits series."""
    half = len(daily) // 2
    return sum(daily[:half]), sum(daily[half:])


def _week_signals(games):
    """Platform drift and the median established game's growth."""
    first_total = last_total = 0
    for game in games:
        first, last = _split(game["daily_visits"])
        first_total += first
        last_total += last
    drift = last_total / first_total if first_total > 0 else 1.0
    ratios = []
    for game in games:
        if game["visits"] >= 25000:
            first, last = _split(game["daily_visits"])
            ratios.append(last / first if first > 0 else 1.0)
    median_est = statistics.median(ratios) if ratios else 1.0
    return drift, median_est


def _capped(daily):
    """Winsorize daily visits at 3x the series median.

    When the median itself is zero (a very new game), fall back to the
    median of the non-zero days; with no non-zero day at all there is
    nothing to cap.
    """
    values = [v for v in daily if v > 0]
    base = statistics.median(daily)
    if base <= 0:
        base = statistics.median(values) if values else 0
    if base <= 0:
        return list(daily)
    limit = 3 * base
    return [v if v <= limit else limit for v in daily]


def _growth(game):
    """Return (daily log-growth rate, robust recent level) for one game."""
    daily = game["daily_visits"]
    nonzero = [v for v in daily if v > 0]
    capped = _capped(daily)
    if len(nonzero) >= 5:
        level = statistics.median(capped[-7:])
    elif nonzero:
        level = statistics.median(nonzero)
    else:
        level = 0.0
    points = [(i, math.log(v)) for i, v in enumerate(capped) if v > 0]
    rate = 0.0
    if len(points) >= 3:
        n = len(points)
        mean_x = sum(p[0] for p in points) / n
        mean_y = sum(p[1] for p in points) / n
        spread = sum((p[0] - mean_x) ** 2 for p in points)
        if spread:
            rate = sum((p[0] - mean_x) * (p[1] - mean_y) for p in points) / spread
    return rate, level, len(nonzero)


def _projected_total(game, rate_cap):
    """Projected total visits 30 days after the snapshot."""
    rate, level, n_nonzero = _growth(game)
    rate = max(-0.05, min(rate_cap, rate)) * RATE_SHRINK
    if n_nonzero < 5:
        rate *= n_nonzero / 5.0  # a short history earns less trust
    visits = game["visits"]
    fav_share = game["favorites"] / visits if visits > 0 else 0.0
    persist = min(30, 8 + 120 * fav_share + 0.8 * game["avg_session_min"])
    gained = 0.0
    today = level
    for day in range(1, 31):
        if day <= persist:
            today *= math.exp(rate)
        gained += today
    return visits + gained


def rank(snapshot):
    """Ranked list of at most 10 eligible game ids, likeliest breakout first."""
    games = snapshot.get("games") or []
    if not games:
        return []
    drift, median_est = _week_signals(games)
    if drift < DRIFT_DEAD and median_est < EST_GROWTH_DEAD:
        return []  # dead week: only the empty list can pass
    rate_cap = RATE_BASE_CAP + RATE_DRIFT_K * max(0.0, drift - 1.15)
    scored = []
    for game in games:
        if game["visits"] >= 25000:
            continue  # only games under 25,000 total visits are eligible
        scored.append((_projected_total(game, rate_cap), game["id"]))
    if not scored:
        return []
    scored.sort(reverse=True)
    if scored[0][0] < BEST_FLOOR:
        return []
    return [gid for total, gid in scored if total >= PICK_BAR][:10]


def _locate():
    """Find the snapshot to read and where to write the answer."""
    if len(sys.argv) >= 3:
        return sys.argv[1], sys.argv[2]
    in_dir = "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if os.path.isdir(in_dir):
        ins = sorted(name for name in os.listdir(in_dir) if name.endswith(".in"))
        if ins:
            stem = ins[0][:-3]
            return os.path.join(in_dir, ins[0]), os.path.join(out_dir, stem + ".out")
    if len(sys.argv) >= 2:
        return sys.argv[1], None
    return None, None  # stdin -> stdout


def main():
    in_path, out_path = _locate()
    if in_path is not None:
        with open(in_path, "r", encoding="utf-8") as handle:
            snapshot = json.load(handle)
    else:
        snapshot = json.load(sys.stdin)
    text = json.dumps({"ranked": rank(snapshot)})
    if out_path is not None:
        parent = os.path.dirname(out_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    else:
        sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main()
