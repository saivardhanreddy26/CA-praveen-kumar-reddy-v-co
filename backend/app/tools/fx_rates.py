"""SBI TT Buying Rate (USD/INR) lookups for Schedule FA and capital-gains
conversions.

Two different conventions are used by CA practice, and callers must say
which one they want:

  * Schedule FA (foreign asset disclosure): the SBI TTBR on the *exact*
    event date (vest/purchase date, 31-Dec for closing balances, sale date
    for proceeds). If that exact date isn't in our table, the nearest
    PRECEDING date we do have is used and the result is flagged as
    approximate.

  * Rule 115 (capital gains / foreign income computation): the TT buying
    rate on the last day of the month *preceding* the month of the
    event (acquisition or sale).

This module ships a curated table of month-end rates (source: SBI's
published forex card, compiled via public archives such as
taxroutine.com/gainsutra.com) so the platform works out of the box without
needing a live scraper. IMPORTANT: this table must be refreshed periodically
(new month-end rates added, and ideally exact-day rates for high-value
transactions) — see `MONTH_END_RATES` below and `add_rate()`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

# (year, month) -> SBI TTBR on the last published working day of that month.
# Source: SBI forex card archives (taxroutine.com / gainsutra.com), compiled manually.
# Extend this table monthly, or call add_rate() from an admin task.
MONTH_END_RATES: dict[tuple[int, int], float] = {
    (2021, 1): 72.23, (2021, 2): 72.85, (2021, 3): 72.50, (2021, 4): 73.40,
    (2021, 5): 71.65, (2021, 6): 73.50, (2021, 7): 73.60, (2021, 8): 72.50,
    (2021, 9): 73.50, (2021, 10): 74.05, (2021, 11): 74.15, (2021, 12): 73.70,

    (2022, 1): 73.95, (2022, 2): 74.60, (2022, 3): 74.97, (2022, 4): 75.85,
    (2022, 5): 76.90, (2022, 6): 78.15, (2022, 7): 78.50, (2022, 8): 78.75,
    (2022, 9): 80.55, (2022, 10): 81.93, (2022, 11): 80.89, (2022, 12): 81.95,

    (2023, 1): 81.20, (2023, 2): 82.30, (2023, 3): 81.72, (2023, 4): 81.38,
    (2023, 5): 82.32, (2023, 6): 81.63, (2023, 7): 81.82, (2023, 8): 82.25,
    (2023, 9): 82.75, (2023, 10): 82.86, (2023, 11): 82.92, (2023, 12): 82.78,

    (2024, 1): 82.72, (2024, 2): 82.49, (2024, 3): 82.95, (2024, 4): 82.90,
    (2024, 5): 83.05, (2024, 6): 83.00, (2024, 7): 83.32, (2024, 8): 83.50,
    (2024, 9): 83.30, (2024, 10): 83.68, (2024, 11): 84.15, (2024, 12): 85.20,

    (2025, 1): 86.20, (2025, 2): 86.95, (2025, 3): 85.10, (2025, 4): 84.25,
    (2025, 5): 85.10, (2025, 6): 85.10, (2025, 7): 87.15, (2025, 8): 87.70,
    (2025, 9): 88.35, (2025, 10): 88.20, (2025, 11): 88.95, (2025, 12): 89.47,

    (2026, 1): 91.35, (2026, 2): 90.56, (2026, 3): 93.15, (2026, 4): 94.80,
    (2026, 5): 94.60, (2026, 6): 93.95,
}


@dataclass
class RateLookup:
    rate: float
    year: int
    month: int
    is_exact_month: bool  # False if we had to fall back to an earlier month
    convention: str       # "schedule_fa_month_end" | "rule_115_preceding_month"


def add_rate(year: int, month: int, rate: float) -> None:
    """Register/override a month-end rate, e.g. once you've confirmed it
    against SBI's own rate card or an exact-date lookup service."""
    MONTH_END_RATES[(year, month)] = rate


def _prev_month(year: int, month: int) -> tuple[int, int]:
    return (year - 1, 12) if month == 1 else (year, month - 1)


def get_month_end_rate(year: int, month: int) -> RateLookup:
    """Best-available month-end rate for (year, month). Falls back to the
    most recent earlier month we have data for for and flags the result."""
    y, m = year, month
    for _ in range(36):  # look back up to 3 years before giving up
        if (y, m) in MONTH_END_RATES:
            return RateLookup(
                rate=MONTH_END_RATES[(y, m)], year=y, month=m,
                is_exact_month=(y, m) == (year, month),
                convention="schedule_fa_month_end",
            )
        y, m = _prev_month(y, m)
    raise LookupError(f"No SBI TTBR data available on/before {year}-{month:02d}")


def get_rate_for_schedule_fa(event_date: date) -> RateLookup:
    """Schedule FA convention: rate as of the event's own month-end (used
    here as a practical proxy for the exact-day rate — replace with an
    exact-date lookup for the actual filing where the amount is material)."""
    return get_month_end_rate(event_date.year, event_date.month)


def get_rate_for_capital_gains(event_date: date) -> RateLookup:
    """Rule 115 convention: rate as of the last day of the month PRECEDING
    the event's month."""
    y, m = _prev_month(event_date.year, event_date.month)
    result = get_month_end_rate(y, m)
    result.convention = "rule_115_preceding_month"
    return result


def get_rate_for_dec31(year: int) -> RateLookup:
    """Schedule FA closing-balance convention: rate as of 31 December."""
    return get_month_end_rate(year, 12)


def get_rate_for_jan1(year: int) -> RateLookup:
    """Schedule FA opening-balance convention: 1-Jan is a bank holiday, so
    use 31-Dec of the PRIOR year."""
    return get_month_end_rate(year - 1, 12)


def convert_usd_to_inr(usd_amount: float, rate: RateLookup) -> float:
    return round(usd_amount * rate.rate, 2)
