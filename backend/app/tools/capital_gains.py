"""Capital gains computation for foreign shares (RSU/ESPP), FIFO-matched.

Cost basis for RSU/ESPP shares is the FMV at vesting (already taxed as a
salary perquisite) — NOT the $0 grant price. Sale proceeds are matched
against acquisition lots on a FIFO basis (oldest shares sold first), which
is the standard convention when specific-lot identification isn't elected.

Long-term vs short-term: for shares of a foreign (non-Indian-listed)
company, the long-term threshold is > 24 months holding period.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from app.tools.fx_rates import get_rate_for_capital_gains, convert_usd_to_inr, RateLookup

LTCG_THRESHOLD_MONTHS = 24


@dataclass
class Lot:
    label: str                 # e.g. "Grant 09/15/2023"
    quantity: float
    acquisition_date: date
    cost_price_usd: float      # FMV per share at vesting/acquisition


@dataclass
class Sale:
    quantity: float
    sale_date: date
    sale_price_usd: float
    transfer_expense_usd: float = 0.0   # e.g. wire/brokerage fee, total for the whole sale


@dataclass
class LotGainResult:
    lot_label: str
    quantity: float
    acquisition_date: date
    sale_date: date
    holding_period_months: int
    classification: str  # "LTCG" | "STCG"

    cost_usd: float
    cost_inr: float
    cost_rate: RateLookup

    consideration_usd: float
    consideration_inr: float
    transfer_expense_usd: float
    transfer_expense_inr: float
    sale_rate: RateLookup

    gain_inr: float


def months_between(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + (end.month - start.month) - (1 if end.day < start.day else 0)


def classify(acquisition_date: date, sale_date: date) -> str:
    return "LTCG" if months_between(acquisition_date, sale_date) > LTCG_THRESHOLD_MONTHS else "STCG"


def compute_capital_gains(lots: list[Lot], sale: Sale) -> list[LotGainResult]:
    """FIFO-matches `sale.quantity` against `lots` (oldest acquisition_date
    first) and returns one LotGainResult per lot consumed, splitting the
    sale's proceeds and transfer expense pro-rata by quantity."""
    remaining_to_sell = sale.quantity
    ordered_lots = sorted(lots, key=lambda l: l.acquisition_date)
    sale_rate = get_rate_for_capital_gains(sale.sale_date)

    results: list[LotGainResult] = []
    for lot in ordered_lots:
        if remaining_to_sell <= 0:
            break
        qty_from_this_lot = min(lot.quantity, remaining_to_sell)
        remaining_to_sell -= qty_from_this_lot

        cost_rate = get_rate_for_capital_gains(lot.acquisition_date)
        cost_usd = qty_from_this_lot * lot.cost_price_usd
        cost_inr = convert_usd_to_inr(cost_usd, cost_rate)

        consideration_usd = qty_from_this_lot * sale.sale_price_usd
        consideration_inr = convert_usd_to_inr(consideration_usd, sale_rate)

        expense_share_usd = (
            sale.transfer_expense_usd * (qty_from_this_lot / sale.quantity)
            if sale.quantity else 0.0
        )
        expense_share_inr = convert_usd_to_inr(expense_share_usd, sale_rate)

        gain_inr = round(consideration_inr - expense_share_inr - cost_inr, 2)

        results.append(LotGainResult(
            lot_label=lot.label,
            quantity=qty_from_this_lot,
            acquisition_date=lot.acquisition_date,
            sale_date=sale.sale_date,
            holding_period_months=months_between(lot.acquisition_date, sale.sale_date),
            classification=classify(lot.acquisition_date, sale.sale_date),
            cost_usd=cost_usd,
            cost_inr=cost_inr,
            cost_rate=cost_rate,
            consideration_usd=consideration_usd,
            consideration_inr=consideration_inr,
            transfer_expense_usd=expense_share_usd,
            transfer_expense_inr=expense_share_inr,
            sale_rate=sale_rate,
            gain_inr=gain_inr,
        ))

    if remaining_to_sell > 1e-9:
        raise ValueError(
            f"Sale quantity {sale.quantity} exceeds total lots available "
            f"({sale.quantity - remaining_to_sell} matched, {remaining_to_sell} short)"
        )

    return results


def summarize(results: list[LotGainResult]) -> dict:
    ltcg_total = round(sum(r.gain_inr for r in results if r.classification == "LTCG"), 2)
    stcg_total = round(sum(r.gain_inr for r in results if r.classification == "STCG"), 2)
    return {
        "ltcg_total_inr": ltcg_total,
        "stcg_total_inr": stcg_total,
        "total_gain_inr": round(ltcg_total + stcg_total, 2),
    }
