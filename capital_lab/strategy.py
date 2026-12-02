from typing import NamedTuple

import pandas as pd

from capital_lab.config import BacktestConfig, Guard


class Plan(NamedTuple):
    targets: pd.DataFrame
    schedule: pd.Series


def calendar_schedule(index: pd.DatetimeIndex, rule: str) -> pd.Series:
    firsts = pd.Series(index, index=index).resample(rule).first().dropna()
    return pd.Series(index.isin(firsts), index=index)


def never(index: pd.DatetimeIndex) -> pd.Series:
    return pd.Series(False, index=index)


def equal_weight(known: pd.DataFrame) -> pd.DataFrame:
    listed = known.notna().astype(float)
    return listed.div(listed.sum(axis=1).where(lambda n: n > 0), axis=0).fillna(0.0)


def momentum_tilt(prices: pd.DataFrame, lookback: int, top_n: int, top_share: float) -> pd.DataFrame:
    trailing = prices.pct_change(lookback, fill_method=None)
    eligible = trailing.notna()
    leaders = trailing.rank(axis=1, ascending=False) <= top_n
    followers = eligible & ~leaders
    rest = ((1 - top_share) / followers.sum(axis=1)).where(followers.any(axis=1), 0.0)
    return leaders.astype(float) * (top_share / top_n) + followers.astype(float).mul(rest, axis=0)


def guarded_exposure(market: pd.Series, window: int, guard: Guard) -> tuple[pd.Series, pd.Series]:
    monthly = calendar_schedule(market.index, "MS")
    price, average = market[monthly], market.rolling(window).mean()[monthly]
    exposure, streak, decisions = 1.0, 0, []
    for now, avg in zip(price, average):
        streak = streak + 1 if now < avg * (1 - guard.buffer) else 0
        if exposure == 1.0 and streak >= guard.confirm_months:
            exposure = guard.off_exposure
        elif exposure < 1.0 and now > avg:
            exposure = 1.0
        decisions.append(exposure)
    seen = pd.Series(decisions, index=price.index).reindex(market.index).ffill()
    return seen, monthly & seen.ne(seen.shift())


def hold(known: pd.DataFrame) -> Plan:
    return Plan(equal_weight(known), never(known.index))


def rebalanced_yearly(known: pd.DataFrame) -> Plan:
    return Plan(equal_weight(known), calendar_schedule(known.index, "YS"))


def momentum(known: pd.DataFrame, top_n: int, config: BacktestConfig) -> Plan:
    targets = momentum_tilt(known, config.momentum_lookback, top_n, config.top_share)
    return Plan(targets, calendar_schedule(known.index, "YS"))


def guarded_momentum(
    known: pd.DataFrame, market: pd.Series, top_n: int, config: BacktestConfig, haven: pd.Series | None = None
) -> Plan:
    exposure, flips = guarded_exposure(market, config.trend_window, config.guard)
    targets = momentum(known, top_n, config).targets.mul(exposure, axis=0)
    if haven is not None:
        targets[haven.name] = (1 - exposure).where(haven.notna(), 0.0)
    return Plan(targets, calendar_schedule(known.index, "YS") | flips)
