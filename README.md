[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/subandihadi03-boop/roblox-undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/subandihadi03-boop/roblox-undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar

`main.py` (Python 3.13, standard library only) reads each `/input/<id>.in` snapshot and writes
`/output/<id>.out` as `{"ranked": [...]}`: up to 10 games under 25,000 visits, likeliest to pass
100,000 visits within 30 days first.

## Method

1. **Week kind from platform drift.** For established games (released at least 28 days ago) take the log
   ratio of the last 5 days' visits to the first 5 days'. The median is the platform drift. On the practice
   weeks: nothing −0.17 to −0.19, quiet −0.02 to −0.07, normal about +0.05, viral +0.26 to +0.28.
2. **Projection per game.** If one day is at least 6× the median of the days before it, it is treated as a
   spike and the days from the jump on are dropped. Level = median of the last 3 days. Growth = the lower of
   the log-slope over the last 10 days and over the whole live window, capped at +0.14 and floored at −0.3
   per day. Projected 30-day visits = level × Σ exp(growth·t) for t = 1..30.
3. **Probability.** A logistic model with 6 weights uses log(projection / (100,000 − visits)), a
   launch flag (2 days of data or fewer), favorites/visits, log session length and the drift. The weights
   were fitted on the 12 practice weeks (`tools/fit.py`). The probabilities are well calibrated: on every
   practice week their sum is close to the real number of breakouts.
4. **List length.** A seeded simulation (1,500 draws from those probabilities) picks the k from 1 to 10 that
   maximises the chance of clearing the 0.2/0.4/0.6 bars. If the drift is below −0.12 and the expected
   number of breakouts is below 2.5, the program writes an empty list (a week where nothing broke out).

## Local results

`node KIT/cli/makefun.mjs grade-local --kit KIT --bot . --driver process --worktree`: **92 / 100 points,
12 / 13 tests**. Every case passes except p01, which scores 0.387 against a 0.4 bar. The two runs were
reproduced byte for byte.

| case | score | | case | score |
|---|---|---|---|---|
| ex1 | 1.000 pass | | p07 viral | 0.695 pass |
| p01 quiet | 0.387 fail | | p08 viral | 0.867 pass |
| p02 quiet | 0.765 pass | | p09 viral | 0.548 pass |
| p03 quiet | 0.704 pass | | p10 nothing | 1.000 pass |
| p04 normal | 0.485 pass | | p11 nothing | 1.000 pass |
| p05 normal | 0.637 pass | | p12 nothing | 1.000 pass |
| p06 normal | 0.684 pass | | | |

Leave-one-week-out (each week scored with weights fitted on the other 11): 10 / 12 pass at 0.4, mean
score 0.725. When any constant or weight is moved by ±20%, the practice weeks still pass 9 to 11 of 12
(`tools/robust.py`). One run takes about 0.2 s, including interpreter start-up.

These are scores on the practice weeks, which were also used to fit the model. Hidden weeks will score lower.

## Run

```
python main.py                                   # reads /input/*.in, writes /output/*.out
MAKEFUN_INPUT_DIR=dir MAKEFUN_OUTPUT_DIR=out python main.py
python tools/fit.py KIT        # refit weights, in-sample and leave-one-week-out report
python tools/robust.py KIT     # perturbation check
```
