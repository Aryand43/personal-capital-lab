import pandas as pd
import vectorbt as vbt

from capital_lab.config import BacktestConfig
from capital_lab.strategy import Plan

vbt.settings.returns["year_freq"] = "252 days"


def orders_for(plan: Plan, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    targets = plan.targets.loc[start:end]
    due = plan.schedule.loc[start:end].astype(bool)
    orders = targets.where(pd.concat({column: due for column in targets.columns}, axis=1))
    orders.iloc[0] = targets.iloc[0]
    return orders


def run(prices: pd.DataFrame, orders: pd.DataFrame, config: BacktestConfig) -> vbt.Portfolio:
    return vbt.Portfolio.from_orders(
        close=prices.loc[orders.index, orders.columns].bfill(),
        size=orders,
        size_type="targetpercent",
        group_by=True,
        cash_sharing=True,
        call_seq="auto",
        fees=config.fee_rate,
        init_cash=config.initial_cash,
        freq="1D",
    )


def run_plan(prices: pd.DataFrame, plan: Plan, start: pd.Timestamp, end: pd.Timestamp, config: BacktestConfig) -> vbt.Portfolio:
    return run(prices, orders_for(plan, start, end), config)


def realized_gains_by_year(pf: vbt.Portfolio) -> pd.Series:
    closed = pf.trades.closed.records_readable
    return closed.groupby(closed["Exit Timestamp"].dt.year)["PnL"].sum()


def after_tax_final_value(pf: vbt.Portfolio, tax_rate: float) -> float:
    value = pf.value()
    year_end = value.groupby(value.index.year).last()
    tax = realized_gains_by_year(pf).clip(lower=0).reindex(year_end.index, fill_value=0.0) * tax_rate
    return value.iloc[-1] * (1 - tax / year_end).prod()


def cagr(final_value: float, initial_cash: float, trading_days: int) -> float:
    return (final_value / initial_cash) ** (252 / trading_days) - 1


def summarize(portfolios: dict[str, vbt.Portfolio]) -> pd.DataFrame:
    metrics = {
        "Final value ($)": lambda pf: pf.final_value(),
        "Yearly return (%)": lambda pf: pf.annualized_return() * 100,
        "Worst drop (%)": lambda pf: pf.max_drawdown() * 100,
        "Sharpe ratio": lambda pf: pf.sharpe_ratio(),
        "Trades": lambda pf: pf.trades.count(),
    }
    table = pd.DataFrame({name: {m: f(pf) for m, f in metrics.items()} for name, pf in portfolios.items()})
    return table.T.round(2)


def yearly_returns(portfolios: dict[str, vbt.Portfolio], initial_cash: float) -> pd.DataFrame:
    def by_year(pf: vbt.Portfolio) -> pd.Series:
        value = pf.value()
        year_end = value.groupby(value.index.year).last()
        return (year_end / year_end.shift(1, fill_value=initial_cash) - 1) * 100

    return pd.DataFrame({name: by_year(pf) for name, pf in portfolios.items()}).T.round(1)
