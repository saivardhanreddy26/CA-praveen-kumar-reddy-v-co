"""Schedule FA (foreign asset disclosure) value computation.

Given a handful of (date, quantity, USD price) checkpoints across a calendar
year for one foreign holding, works out the Initial / Peak / Closing value
in INR the way Schedule FA Table A3 expects — same method used (by hand) for
the Amazon and Oracle RSU cases this platform is bootstrapped from.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.tools.fx_rates import (
    get_rate_for_jan1,
    get_rate_for_dec31,
    get_rate_for_schedule_fa,
    convert_usd_to_inr,
    RateLookup,
)


@dataclass
class ValuationPoint:
    event_date: date
    quantity: float
    price_usd: float

    @property
    def value_usd(self) -> float:
        return self.quantity * self.price_usd


@dataclass
class ScheduleFAResult:
    entity_name: str
    country: str = "United States of America"
    address: str = ""
    zip_code: str = ""

    initial_value_inr: float = 0.0
    peak_value_inr: float = 0.0
    closing_value_inr: float = 0.0

    initial_point: ValuationPoint | None = None
    peak_point: ValuationPoint | None = None
    closing_point: ValuationPoint | None = None

    initial_rate: RateLookup | None = None
    peak_rate: RateLookup | None = None
    closing_rate: RateLookup | None = None

    peak_is_estimate: bool = False
    notes: list[str] | None = None


def compute_schedule_fa(
    entity_name: str,
    year: int,
    checkpoints: list[ValuationPoint],
    address: str = "",
    zip_code: str = "",
    peak_is_estimate: bool = False,
    notes: list[str] | None = None,
) -> ScheduleFAResult:
    """`checkpoints` should include at least the calendar-year-start and
    calendar-year-end holding (quantity/price as of 1-Jan and 31-Dec), plus
    any additional points you can price (e.g. a vesting date) so the peak
    can be identified. The point with the highest USD value is treated as
    the peak; the earliest as initial; the latest as closing.
    """
    if not checkpoints:
        raise ValueError("compute_schedule_fa needs at least one checkpoint")

    ordered = sorted(checkpoints, key=lambda c: c.event_date)
    initial_point = ordered[0]
    closing_point = ordered[-1]
    peak_point = max(ordered, key=lambda c: c.value_usd)

    initial_rate = get_rate_for_jan1(year) if initial_point.event_date.year < year or (
        initial_point.event_date.year == year and initial_point.event_date.month == 1
        and initial_point.event_date.day == 1
    ) else get_rate_for_schedule_fa(initial_point.event_date)

    closing_rate = get_rate_for_dec31(year) if (
        closing_point.event_date.year == year and closing_point.event_date.month == 12
    ) else get_rate_for_schedule_fa(closing_point.event_date)

    peak_rate = get_rate_for_schedule_fa(peak_point.event_date)

    return ScheduleFAResult(
        entity_name=entity_name,
        address=address,
        zip_code=zip_code,
        initial_value_inr=convert_usd_to_inr(initial_point.value_usd, initial_rate),
        peak_value_inr=convert_usd_to_inr(peak_point.value_usd, peak_rate),
        closing_value_inr=convert_usd_to_inr(closing_point.value_usd, closing_rate),
        initial_point=initial_point,
        peak_point=peak_point,
        closing_point=closing_point,
        initial_rate=initial_rate,
        peak_rate=peak_rate,
        closing_rate=closing_rate,
        peak_is_estimate=peak_is_estimate,
        notes=notes or [],
    )
