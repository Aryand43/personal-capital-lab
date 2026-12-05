from dataclasses import replace
from itertools import product

import pandas as pd

from capital_lab import backtest, strategy
from capital_lab.config import HYBRID_12, BacktestConfig, Guard
from capital_lab.data import load_prices

BUFFERS = (0.0, 0.03, 0.05, 0.07, 0.10)
CONFIRM_MONTHS = (1, 2, 3)
SELL_SHARES = (0.3, 0.5, 0.7, 1.0)


def scorecard(pf, initial_cash: float) -> dict[str, float]:
    value = pf.value()
    year_end = value.groupby(value.index.year).last()
    return {
        "CAGR (%)": pf.annualized_return() * 100,
        "Worst drop (%)": pf.max_drawdown() * 100,
        "2008 (%)": (year_end[2008] / year_end[2007] - 1) * 100,
    }


def simulate(prices: pd.DataFrame, plan: strategy.Plan, config: BacktestConfig):
    start, end = prices.index[config.warmup], prices.index[-1]
    return backtest.run(prices, backtest.orders_for(plan, start, end), config)


def guard_grid(prices: pd.DataFrame, config: BacktestConfig) -> pd.DataFrame:
    known = prices.shift(1)
    etfs, market, haven = known[list(HYBRID_12.tickers)], known[config.benchmark], known[config.safe_haven]
    rows = {}
    for sell, buffer, months in product(SELL_SHARES, BUFFERS, CONFIRM_MONTHS):
        variant = replace(config, guard=Guard(buffer=buffer, confirm_months=months, off_exposure=1 - sell))
        plan = strategy.guarded_momentum(etfs, market, HYBRID_12.top_n, variant, haven)
        rows[(sell, buffer, months)] = scorecard(simulate(prices, plan, variant), config.initial_cash)
    return pd.DataFrame(rows).T.rename_axis(["sell", "buffer", "months"])


def baselines(prices: pd.DataFrame, config: BacktestConfig) -> pd.DataFrame:
    known = prices.shift(1)
    plans = {
        "Equal weight (12 hybrid)": strategy.rebalanced_yearly(known[list(HYBRID_12.tickers)]),
        f"Hold {config.benchmark}": strategy.hold(known[[config.benchmark]]),
    }
    return pd.DataFrame({name: scorecard(simulate(prices, plan, config), config.initial_cash) for name, plan in plans.items()}).T


def heat_grid(results: pd.DataFrame, metric: str, ours: tuple[float, float, int]) -> pd.DataFrame:
    def cell(key: tuple[float, float, int]) -> str:
        return f"{results.loc[key, metric]:6.1f}{'*' if key == ours else ' '}"

    return pd.DataFrame(
        {f"sell {sell:.0%}, {months}m": [cell((sell, b, months)) for b in BUFFERS] for sell in SELL_SHARES for months in CONFIRM_MONTHS},
        index=[f"buffer {b:.0%}" for b in BUFFERS],
    )


def main(config: BacktestConfig = BacktestConfig()) -> None:
    prices = load_prices(config.tickers, config.start, config.end)
    results = guard_grid(prices, config)
    ours = (round(1 - config.guard.off_exposure, 2), config.guard.buffer, config.guard.confirm_months)
    bench = baselines(prices, config)

    print(f"Crash-guard sensitivity: {HYBRID_12.name} + {config.safe_haven}, {prices.index[config.warmup].date()} to {prices.index[-1].date()}")
    print("* = current setting (5% buffer, 2 months, sell 50%)\n")
    for metric in results.columns:
        print(f"{metric}")
        print(heat_grid(results, metric, ours).to_string(), "\n")

    cagr = results["CAGR (%)"]
    print("Benchmarks")
    print(bench.round(1).to_string(), "\n")
    print("Summary across all 60 settings")
    print(results.describe().loc[["min", "25%", "50%", "75%", "max"]].round(2).to_string())
    print(f"\nCurrent setting CAGR: {cagr[ours]:.2f}% (beats {(cagr < cagr[ours]).mean():.0%} of settings)")
    for name, row in bench.iterrows():
        print(f"Settings beating {name} on CAGR: {(cagr > row['CAGR (%)']).mean():.0%}")


if __name__ == "__main__":
    main()
