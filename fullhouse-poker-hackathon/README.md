# FullHouse 2026 — Algorithmic Poker Agent

**11th on the official leaderboard**, with a net gain of 370,000 chips across 13,976 hands.

A Texas Hold'em agent combining range-conditioned Monte Carlo equity estimation, combinatorial hand modelling and adaptive opponent-dependent betting policies.

## Competition Performance

| Metric | Result |
|---|---:|
| Leaderboard position | 11th |
| Matches | 33 |
| Hands played | 13,976 |
| Net chip gain | +370,000 |
| Chips gained per 100 hands | +2,647 |
| Average gain per match | +11,212 |
| Match win rate | 36.4% |
| Full-table win rate | 33.3% |
| Bust rate | 63.6% |
| Aggression factor | 1.32 |


## Methodology

### Hand representation

The agent represents preflop holdings using the 169 canonical starting-hand classes, accounting for their combinatorial multiplicities:

$$
13(6)+78(4)+78(12)=1326.
$$

Opponent ranges are constructed from ranked hand classes and expanded into concrete card combinations subject to card-removal constraints.

### Equity estimation

Showdown equity is estimated through Monte Carlo simulation of opponent holdings and remaining community cards:

$$
\widehat e_N=\frac{1}{N}\sum_{k=1}^{N}X_k,
$$

where $X_k$ represents the fraction of the pot awarded to the hero at showdown under equal pot eligibility.

The implementation uses `eval7` for hand evaluation and adaptive simulation budgets subject to wall-clock constraints.

### Opponent modelling

Opponent fold and aggression frequencies are estimated from recent match-action histories and used to adapt inferred ranges, opening thresholds and betting decisions.

### Decision policy

The agent combines conditional equity estimates with pot odds, position, effective stack size and board texture.

For a simplified terminal call decision:

$$
EV(\mathrm{call})=e(P+C)-C,
$$

where $P$ is the current pot and $C$ is the amount required to call.

## Retrospective Research

The maintained implementation investigates:

- Correct multiway split-pot accounting.
- Jointly compatible opponent-range sampling.
- Bayesian regularisation of opponent frequencies.
- Monte Carlo estimation error against exact enumeration.
- Computational efficiency under restricted simulation budgets.

The original submission's historical performance is reported separately from subsequent implementation changes.

## Repository

- `archive/competition_bot.py` — original 2026 submission, with non-functional comment edits.
- `src/bot.py` — maintained implementation.
- `research/benchmark.py` — equity estimation benchmarks.
- `tests/test_bot.py` — deterministic correctness tests.

## Reproduction

```bash
pip install -r requirements.txt
python -m pytest -q
python research/benchmark.py
```

The agent is an exploitative heuristic policy rather than a solved game-theoretic strategy. Retrospective estimator improvements do not establish improved tournament performance without further match-level evaluation.
