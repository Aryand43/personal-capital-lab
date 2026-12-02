from dataclasses import dataclass


@dataclass(frozen=True)
class Guard:
    buffer: float = 0.0
    confirm_months: int = 1
    off_exposure: float = 0.0


@dataclass(frozen=True)
class Universe:
    name: str
    tickers: tuple[str, ...]
    top_n: int


CORE_5 = Universe("5 ETFs", ("XLP", "XLV", "XLU", "XLK", "SMH"), top_n=2)
SECTORS_11 = Universe(
    "11 sectors",
    ("XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY"),
    top_n=3,
)
HYBRID_12 = Universe("12 hybrid", (*SECTORS_11.tickers, "SMH"), top_n=3)


@dataclass(frozen=True)
class BacktestConfig:
    universes: tuple[Universe, ...] = (CORE_5, SECTORS_11, HYBRID_12)
    benchmark: str = "SPY"
    safe_haven: str = "BIL"
    start: str = "1999-01-01"
    end: str | None = None
    era_starts: tuple[str, ...] = ("2016-01-01", "2022-01-01")
    initial_cash: float = 30_000.0
    fee_rate: float = 0.001
    trend_window: int = 200
    momentum_lookback: int = 252
    top_share: float = 0.6
    guard: Guard = Guard(buffer=0.05, confirm_months=2, off_exposure=0.5)

    @property
    def tickers(self) -> list[str]:
        return sorted({t for u in self.universes for t in u.tickers} | {self.benchmark, self.safe_haven})

    @property
    def warmup(self) -> int:
        return max(self.trend_window, self.momentum_lookback) + 1
