"""Historical stock price lookups, used to fill in Schedule FA valuation
checkpoints (opening/peak/closing) when a client's broker statement doesn't
already state the USD value directly.

Uses yfinance (free, no API key) against Yahoo Finance. Network access is
required at call time — this module is NOT used at import time by anything
else, so the rest of the platform still works if yfinance/network is
unavailable in a given environment (e.g. a sandboxed CI runner)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class PricePoint:
    trade_date: date
    close: float


def _yf():
    try:
        import yfinance as yf
        return yf
    except ImportError as e:
        raise ImportError(
            "yfinance is not installed. Run `pip install -r requirements.txt` "
            "in the backend venv to enable live stock price lookups."
        ) from e


def get_price_on_or_before(ticker: str, target_date: date, lookback_days: int = 7) -> PricePoint:
    """Returns the closing price on `target_date` if it was a trading day,
    else the most recent prior trading day within `lookback_days`."""
    yf = _yf()
    start = target_date - timedelta(days=lookback_days)
    end = target_date + timedelta(days=1)
    hist = yf.Ticker(ticker).history(start=start.isoformat(), end=end.isoformat())
    if hist.empty:
        raise LookupError(f"No {ticker} price data between {start} and {target_date}")
    last_row = hist.iloc[-1]
    trade_date = hist.index[-1].date()
    return PricePoint(trade_date=trade_date, close=round(float(last_row["Close"]), 4))


def get_year_open_high_low_close(ticker: str, year: int) -> dict:
    """Returns {"open": PricePoint, "high": PricePoint, "low": PricePoint,
    "close": PricePoint} for the given calendar year — handy for a rough
    Schedule FA peak estimate when exact intra-year prices at every
    quantity-change date aren't available."""
    yf = _yf()
    hist = yf.Ticker(ticker).history(start=f"{year}-01-01", end=f"{year + 1}-01-01")
    if hist.empty:
        raise LookupError(f"No {ticker} price data for {year}")

    open_row = hist.iloc[0]
    close_row = hist.iloc[-1]
    high_idx = hist["High"].idxmax()
    low_idx = hist["Low"].idxmin()

    return {
        "open": PricePoint(hist.index[0].date(), round(float(open_row["Open"]), 4)),
        "close": PricePoint(hist.index[-1].date(), round(float(close_row["Close"]), 4)),
        "high": PricePoint(high_idx.date(), round(float(hist.loc[high_idx, "High"]), 4)),
        "low": PricePoint(low_idx.date(), round(float(hist.loc[low_idx, "Low"]), 4)),
    }
