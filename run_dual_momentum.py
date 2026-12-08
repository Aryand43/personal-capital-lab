from dataclasses import replace

import pandas as pd

from capital_lab import backtest, strategy
from capital_lab.config import HYBRID_12, BacktestConfig
from capital_lab.data import load_prices
from run_backtest import periods
from run_costs import cost_table

CRASH_YEARS = (2000, 2001, 2002, 2008, 2022)


def build_plans(prices: pd.DataFrame, config: BacktestConfig) -> dict[str, strategy.Plan]:
    known = prices.shift(1)
    etfs, market, haven = known[list(HYBRID_12.tickers)], known[config.benchmark], known[config.safe_haven]
    top = HYBRID_12.top_n
    return {
        "v3 + BIL (current best)": strategy.guarded_momentum(etfs, market, top, config, haven),
        "Dual momentum, yearly": strategy.dual_momentum(etfs, haven, top, config, "YS"),
        "Dual momentum, monthly": strategy.dual_momentum(etfs, haven, top, config, "MS"),
        "v3 + dual, yearly": strategy.guarded_dual_momentum(etfs, market, haven, top, config, "YS"),
        "v3 + dual, monthly": strategy.guarded_dual_momentum(etfs, market, haven, top, config, "MS"),
        "Equal weight (12 hybrid)": strategy.rebalanced_yearly(etfs),
        f"Hold {config.benchmark}": strategy.hold(known[[config.benchmark]]),
    }


def era_table(prices: pd.DataFrame, plans: dict[str, strategy.Plan], config: BacktestConfig) -> tuple[pd.DataFrame, pd.DataFrame]:
    growth, drops, yearly = {}, {}, None
    for label, (start, end) in periods(prices.index, config).items():
        portfolios = {name: backtest.run_plan(prices, plan, start, end, config) for name, plan in plans.items()}
        growth[label] = {name: pf.annualized_return() * 100 for name, pf in portfolios.items()}
        drops[label] = {name: pf.max_drawdown() * 100 for name, pf in portfolios.items()}
        if yearly is None:
            yearly = backtest.yearly_returns(portfolios, config.initial_cash)
            trades = {name: pf.trades.count() for name, pf in portfolios.items()}
    table = pd.DataFrame(growth).round(2)
    table.insert(len(table.columns), "Worst drop, full (%)", pd.DataFrame(drops)["Full period"].round(1))
    table.insert(len(table.columns), "Trades", pd.Series(trades))
    return table, yearly[list(CRASH_YEARS)]


def main(config: BacktestConfig = BacktestConfig()) -> None:
    prices = load_prices(config.tickers, config.start, config.end)
    plans = build_plans(prices, config)
    eras, crashes = era_table(prices, plans, config)
    print(f"Dual momentum on {HYBRID_12.name}: {prices.index[config.warmup].date()} to {prices.index[-1].date()}\n")
    print("CAGR (%) by era, 0.1% fees, no tax")
    print(eras.to_string(), "\n")
    print("Crash-year returns (%)")
    print(crashes.to_string(), "\n")
    growth, _ = cost_table(prices, plans, config)
    print("Full-period CAGR (%) after fees and tax")
    print(growth.round(2).to_string())


if __name__ == "__main__":
    main()
