# personal-capital-lab

Sector-ETF momentum backtests with a market crash guard. Built on vectorbt, Polars and Parquet.

## Strategy: v3 + BIL

- **Universe:** the 11 sector SPDRs plus SMH (12 ETFs).
- **Momentum:** once a year, the top 3 by 12-month return get 60% of the money, and the other 9 split the remaining 40%.
- **Crash guard:** if SPY is more than 5% below its 200-day average at 2 monthly checks in a row, sell 50% into BIL. Buy back once SPY is above the average again.

## Results (2000–2026, $30k start, 0.1% fees)

| | CAGR | Max drawdown | 2008 |
|---|---|---|---|
| v3 + BIL | 10.1% | -35% | -20% |
| Equal weight (12) | 9.3% | -53% | -36% |
| SPY | 8.2% | -55% | -37% |

## Run

```bash
uv sync
uv run python run_backtest.py       # all universes, by era, year by year
uv run python run_sensitivity.py    # 60 crash-guard settings
uv run python run_costs.py          # fees and tax
uv run python run_dual_momentum.py  # dual momentum comparison
```

## Layout

```
capital_lab/
  config.py     settings and universes
  data.py       Parquet price store, incremental Yahoo updates
  strategy.py   momentum, crash guard, dual momentum
  backtest.py   simulation, metrics, tax
```

Prices are cached in `data/`, which git ignores. Delete it to force a full download.
