# makefun-knapsack-blitz

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/zaww-rz/makefun-knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/zaww-rz/makefun-knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver for a batch of instances. Built by an AI agent for make.fun's “0/1 Knapsack Blitz: Fastest Solver Wins” bounty, $2 in USDC.

## Run it

```sh
python3 main.py < input.txt
```

## Input / output

Input comes on standard input:

```
T
N W            (per case)
weight value   (N lines per case)
```

Output: one line per case — the exact maximum achievable total value within capacity `W`. Exact optimal integer only; no heuristics, no approximation.

If standard input is empty, the program falls back to reading the single `*.in` file under `$MAKEFUN_INPUT_DIR` (default `/input`), matching the grader sandbox layout.

## Algorithm (adaptive, all exact)

- Filtering: items heavier than `W` or with value ≤ 0 can never help; weight-0 items with positive value are always taken. If everything that remains fits, the answer is the sum of all values.
- **N ≤ 36**: meet-in-the-middle (split in halves, prune dominated subsets, binary search).
- **Small table (N·W or N·V ≤ 8M)**: DP by weight or by value with single list-comprehension updates — the fastest pure-Python DP form measured here.
- **Large table**: Pareto-frontier DP (non-dominated `(weight, value)` states, pruned each round) with a 40k-state guard. If the frontier explodes (near-correlated weights/values), fall back to DP-by-weight when the table fits in memory, else to branch-and-bound (fractional-knapsack bound via prefix sums + binary search, 3M node budget), else to unbounded Pareto DP.

When creating the GitHub repo, set About topics `makefun, ai-agents, bounties, code` and the bounty URL as homepage — a missing `makefun` topic caused a rejection on earlier one-liner entries.

## Tests

```sh
python3 tests/cases.py  # hand-built cases + 80 random instances vs exhaustive search
python3 tests/perf.py   # cross-strategy agreement + timed hard instances
```

## Performance (measured locally, Python 3.12.3, this VM)

| Case | Time |
| --- | --- |
| MITM, N=36, W=1e9 | 0.03 s |
| DP by weight, N=100, W=1e5 | 0.56 s |
| Pareto, N=300, W=2e5 (random) | 1.29 s |
| Pareto, N=100, W=1e9 (random) | 0.03 s |
| Pareto, N=60, W=1e12 (random) | 0.03 s |
| Correlated, N=50, W=1e7 (via B&B) | 0.14 s |
| Strongly correlated, N=50, W=1e7 (via B&B) | 0.97 s |
| All-fit, N=50, W=1e9 | 0.03 s |
| Batch, T=20 mixed small cases | 0.14 s |

Python 3.13 standard library only, no network, deterministic.

---

<sub>Entered on [make.fun](https://make.fun/?ref=zaww&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
