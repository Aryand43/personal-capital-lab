# personal-capital-lab

A paper-money backtest of simple ETF strategies, built with vectorbt. Starts with a pretend $30,000.

## Strategies

Each strategy runs on two universes:

- **5 ETFs:** XLP, XLV, XLU, XLK, SMH. Momentum picks the top 2.
- **11 sectors:** XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY. Momentum picks the top 3. ETFs that launched later join once they have a year of history.

The strategies:

- **Momentum:** once a year, put 60% of the money into the top ETFs by 12-month return and split the rest evenly.
- **v3 Core:** momentum, plus a crash guard on SPY with a 5% buffer, two-month confirmation, and a half sell.
- **Equal weight:** split evenly across the universe and rebalance yearly.
- **Benchmark:** hold SPY.

Results are split into build years (2016–2021) and unseen years (2022 onward), with a year-by-year return table.

## Run

```bash
uv sync
uv run python run_backtest.py
```

## Layout

- `capital_lab/config.py`: settings
- `capital_lab/data.py`: price download
- `capital_lab/strategy.py`: trading rules
- `capital_lab/backtest.py`: simulation and metrics
- `run_backtest.py`: entry point

Educational only. Not investment advice.
