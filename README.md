# personal-capital-lab

A paper-money backtest of simple ETF strategies, built with vectorbt. Starts with a pretend $30,000.

## Strategies

Each strategy runs on three universes:

- **5 ETFs:** XLP, XLV, XLU, XLK, SMH. Momentum picks the top 2.
- **11 sectors:** XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY. Momentum picks the top 3. ETFs that launched later join once they have a year of history.
- **12 hybrid:** the 11 sectors plus SMH. Momentum picks the top 3.

The strategies:

- **Momentum:** once a year, put 60% of the money into the top ETFs by 12-month return and split the rest evenly.
- **v3 Core:** momentum, plus a crash guard on SPY with a 5% buffer, two-month confirmation, and a half sell.
- **v3 + BIL:** v3, but the half it sells goes into BIL (T-bills) instead of sitting as cash. Before BIL launched in 2007, that half stays in cash.
- **Equal weight:** split evenly across the universe and rebalance yearly.
- **Benchmark:** hold SPY.

Prices start in 1999, and trading starts in 2000 after a one-year warmup. Results are shown for the full period and for three eras: 2000–2015 (dot-com crash and 2008), 2016–2021 (build years) and 2022 onward (test years), plus a year-by-year return table.

## Run

```bash
uv sync
uv run python run_backtest.py
uv run python run_sensitivity.py
uv run python run_costs.py
uv run python run_dual_momentum.py
```

`run_dual_momentum.py` compares v3 + BIL with dual momentum on the 12-ETF hybrid. In dual momentum, an ETF is held only if its 12-month return beats BIL, and otherwise its slot goes to BIL. It's tested with yearly or monthly checks, with and without the crash guard.

`run_costs.py` reruns v3 + BIL, equal weight and SPY with 0.1% or 0.3% fees and a 0%, 15% or 30% yearly tax on net realized gains.

`run_sensitivity.py` reruns the 12-ETF hybrid with BIL under 60 crash-guard settings: buffer 0–10%, 1–3 months of confirmation, and selling 30–100%. It prints CAGR, worst drop and 2008 return as grids.

## Price data

Daily adjusted closes are stored in `data/prices.parquet`, and git ignores the folder. The first run downloads full history from Yahoo. Each later day fetches only about the last 10 days per ticker. If Yahoo has re-adjusted older prices (after a dividend or split), that ticker's full history is downloaded again. Runs on the same day read straight from disk. Delete `data/` to force a clean download.

## Layout

- `capital_lab/config.py`: settings
- `capital_lab/data.py`: local price store (Parquet + Polars) with incremental Yahoo updates
- `capital_lab/strategy.py`: trading rules
- `capital_lab/backtest.py`: simulation and metrics
- `run_backtest.py`: main backtest
- `run_sensitivity.py`: crash-guard sensitivity grid
- `run_costs.py`: fees and tax test
- `run_dual_momentum.py`: dual momentum test

Educational only. Not investment advice.
