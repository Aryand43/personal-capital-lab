from dataclasses import replace

import pandas as pd

from capital_lab import backtest, strategy
from capital_lab.config import HYBRID_12, BacktestConfig
from capital_lab.data import load_prices

SCENARIOS = {
    "Ideal: 0.1% fees, no tax": (0.001, 0.0),
    "0.3% fees, no tax": (0.003, 0.0),
    "0.3% fees, 15% tax": (0.003, 0.15),
    "0.3% fees, 30% tax": (0.003, 0.30),
}


def build_plans(prices: pd.DataFrame, config: BacktestConfig) -> dict[str, strategy.Plan]:
    known = prices.shift(1)
    etfs, market, haven = known[list(HYBRID_12.tickers)], known[config.benchmark], known[config.safe_haven]
    return {
        f"v3 + {config.safe_haven} (12 hybrid)": strategy.guarded_momentum(etfs, market, HYBRID_12.top_n, config, haven),
        "Equal weight (12 hybrid)": strategy.rebalanced_yearly(etfs),
        f"Hold {config.benchmark}": strategy.hold(known[[config.benchmark]]),
    }


def cost_table(prices: pd.DataFrame, plans: dict[str, strategy.Plan], config: BacktestConfig) -> tuple[pd.DataFrame, pd.DataFrame]:
    start, end = prices.index[config.warmup], prices.index[-1]
    days = len(prices.loc[start:end])
    growth, final = {}, {}
    for scenario, (fee, tax) in SCENARIOS.items():
        variant = replace(config, fee_rate=fee)
        for name, plan in plans.items():
            value = backtest.after_tax_final_value(backtest.run_plan(prices, plan, start, end, variant), tax)
            final[(name, scenario)] = value
            growth[(name, scenario)] = backtest.cagr(value, config.initial_cash, days) * 100
    unstack = lambda d: pd.Series(d).unstack().reindex(index=list(plans), columns=list(SCENARIOS))
    return unstack(growth), unstack(final)


def main(config: BacktestConfig = BacktestConfig()) -> None:
    prices = load_prices(config.tickers, config.start, config.end)
    growth, final = cost_table(prices, build_plans(prices, config), config)
    print(f"Realistic costs: {prices.index[config.warmup].date()} to {prices.index[-1].date()}, ${config.initial_cash:,.0f} start")
    print("Tax is charged each year on net realized gains; gains never sold are not taxed.\n")
    print("CAGR (%)")
    print(growth.round(2).to_string(), "\n")
    print("Final value ($)")
    print(final.round(0).to_string(), "\n")
    benchmarks = growth.iloc[-2:]
    for name, row in benchmarks.iterrows():
        print(f"Edge over {name} (CAGR points)")
        print((growth.iloc[:-2] - row).round(2).to_string(), "\n")


if __name__ == "__main__":
    main()
