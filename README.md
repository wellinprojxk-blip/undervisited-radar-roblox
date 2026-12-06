[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/wellinprojxk-blip/undervisited-radar-roblox/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/wellinprojxk-blip/undervisited-radar-roblox/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar — Rank the Next Roblox Breakout

A make.fun forecasting entry: a Python program that reads one JSON snapshot
of Roblox game records and writes a ranked shortlist of at most 10 game ids
(under 25,000 total visits) most likely to pass 100,000 visits within the
30 days after the snapshot.

## How it works

- **Spike-robust level**: the median of the last 7 daily visits, each day
  winsorized at 3x the series median, so a one-day spike cannot inflate it.
- **Growth rate**: a log-linear fit over the winsorized non-zero days,
  shrunk toward zero (x0.6) and capped; the cap rises with the platform
  drift, because in viral weeks growing games grow faster.
- **Staying power**: growth persists longer for games with a higher
  favorites share and longer sessions, then the level holds flat.
- **Projection**: visits + the 30-day geometric sum from the recent level.
  Only games projecting to at least 65,000 total visits are listed,
  likeliest first.
- **Dead week**: when the platform drifts down and the median established
  game is shrinking, nothing breaks out, so the answer is the empty list —
  the only answer that passes a no-breakout week.

## Run

```sh
python3 main.py /input/<id>.in /output/<id>.out
```

Reads `/input/<id>.in` and writes `/output/<id>.out` when run with no
arguments; with two arguments they are the input and output paths; with
neither it reads stdin and writes stdout. Deterministic, stdlib only, no
network. About 50 ms per snapshot, far inside the 2-second cap.

## Dev result

**100/100 points on the kit's 13 public examples** (ex1 + 12 practice
snapshots) with the bundled checker: every case passes, including all three
no-breakout weeks (answered with the empty list).
