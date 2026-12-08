import json
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import polars as pl
import yfinance as yf

STORE = Path(__file__).resolve().parent.parent / "data"
PRICES = STORE / "prices.parquet"
MANIFEST = STORE / "manifest.json"
SCHEMA = {"date": pl.Date, "ticker": pl.Utf8, "close": pl.Float64}
OVERLAP = timedelta(days=10)
TOLERANCE = 1e-6
RETRIES = 3


def fetch(ticker: str, start: date) -> pl.DataFrame:
    for attempt in range(RETRIES):
        history = yf.Ticker(ticker).history(start=start.isoformat(), auto_adjust=True)
        if not history.empty:
            return pl.DataFrame(
                {"date": list(history.index.date), "ticker": ticker, "close": history["Close"].to_numpy()},
                schema=SCHEMA,
            )
        time.sleep(2**attempt)
    raise RuntimeError(f"No prices returned for {ticker} from {start}")


def adjusted_since_saved(saved: pl.DataFrame, recent: pl.DataFrame) -> bool:
    last = saved["date"].max()
    overlap = saved.join(recent, on=["date", "ticker"], suffix="_new").filter(pl.col("date") < last)
    drift = ((pl.col("close_new") / pl.col("close")) - 1).abs()
    return overlap.select((drift > TOLERANCE).any()).item() or False


def refresh_ticker(saved: pl.DataFrame, ticker: str, start: date, covered_from: date | None) -> tuple[pl.DataFrame, date]:
    if saved.is_empty() or covered_from is None or start < covered_from:
        return fetch(ticker, start), start
    recent = fetch(ticker, saved["date"].max() - OVERLAP)
    if adjusted_since_saved(saved, recent):
        return fetch(ticker, covered_from), covered_from
    kept = saved.filter(pl.col("date") < recent["date"].min())
    return pl.concat([kept, recent]), covered_from


def read_store() -> tuple[pl.DataFrame, dict]:
    prices = pl.read_parquet(PRICES) if PRICES.exists() else pl.DataFrame(schema=SCHEMA)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    return prices, manifest


def write_store(prices: pl.DataFrame, manifest: dict) -> None:
    STORE.mkdir(exist_ok=True)
    prices.sort("ticker", "date").write_parquet(PRICES)
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True))


def refresh(tickers: list[str], start: date) -> pl.DataFrame:
    prices, manifest = read_store()
    today = date.today().isoformat()
    stale = [t for t in tickers if manifest.get(t, {}).get("checked") != today or date.fromisoformat(manifest[t]["from"]) > start]
    if not stale:
        return prices
    for ticker in stale:
        entry = manifest.get(ticker, {})
        covered_from = date.fromisoformat(entry["from"]) if entry else None
        updated, covered_from = refresh_ticker(prices.filter(pl.col("ticker") == ticker), ticker, start, covered_from)
        prices = pl.concat([prices.filter(pl.col("ticker") != ticker), updated])
        manifest[ticker] = {"from": covered_from.isoformat(), "checked": today}
    write_store(prices, manifest)
    return prices


def load_prices(tickers: list[str], start: str, end: str | None = None) -> pd.DataFrame:
    first = date.fromisoformat(start)
    window = pl.col("ticker").is_in(tickers) & (pl.col("date") >= first)
    if end is not None:
        window &= pl.col("date") <= date.fromisoformat(end)
    wide = refresh(tickers, first).filter(window).pivot(on="ticker", index="date", values="close").sort("date")
    frame = wide.to_pandas().set_index("date")
    frame.index = pd.DatetimeIndex(frame.index, name="Date")
    return frame[tickers]
