import pandas as pd

from capital_lab import backtest, strategy
from capital_lab.config import BacktestConfig, Universe
from capital_lab.data import load_prices


def universe_plans(known: pd.DataFrame, universe: Universe, config: BacktestConfig) -> dict[str, strategy.Plan]:
    etfs, market, haven = known[list(universe.tickers)], known[config.benchmark], known[config.safe_haven]
    top = f"top {universe.top_n}"
    return {
        f"v3 Core, {top} ({universe.name})": strategy.guarded_momentum(etfs, market, universe.top_n, config),
        f"v3 + {config.safe_haven}, {top} ({universe.name})": strategy.guarded_momentum(
            etfs, market, universe.top_n, config, haven
        ),
        f"Momentum, {top} ({universe.name})": strategy.momentum(etfs, universe.top_n, config),
        f"Equal weight ({universe.name})": strategy.rebalanced_yearly(etfs),
    }


def build_plans(prices: pd.DataFrame, config: BacktestConfig) -> dict[str, strategy.Plan]:
    known = prices.shift(1)
    plans = {name: plan for u in config.universes for name, plan in universe_plans(known, u, config).items()}
    return {**plans, f"Hold {config.benchmark}": strategy.hold(known[[config.benchmark]])}


def periods(index: pd.DatetimeIndex, config: BacktestConfig) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
    first, last = index[config.warmup], index[-1]
    cuts = [index[index >= date][0] for date in config.era_starts]
    starts, ends = [first, *cuts], [*(index[index < cut][-1] for cut in cuts), last]
    eras = {f"Era {s.year}-{e.year}": (s, e) for s, e in zip(starts, ends)}
    return {"Full period": (first, last), **eras}


def simulate(prices: pd.DataFrame, plans: dict[str, strategy.Plan], start: pd.Timestamp, end: pd.Timestamp, config: BacktestConfig):
    return {name: backtest.run(prices, backtest.orders_for(plan, start, end), config) for name, plan in plans.items()}


def main(config: BacktestConfig = BacktestConfig()) -> None:
    prices = load_prices(config.tickers, config.start, config.end)
    plans = build_plans(prices, config)
    for label, (start, end) in periods(prices.index, config).items():
        portfolios = simulate(prices, plans, start, end, config)
        print(f"\n{label}: {start.date()} to {end.date()} | Starting cash: ${config.initial_cash:,.0f}")
        print(backtest.summarize(portfolios).to_string())
        if label == "Full period":
            print("\nYear-by-year return (%)")
            print(backtest.yearly_returns(portfolios, config.initial_cash).to_string())


if __name__ == "__main__":
    main()
