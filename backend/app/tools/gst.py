"""Basic GST liability computation.

Deliberately minimal: computes output tax and net payable from taxable
values you supply, and enforces the core ITC eligibility rule as a
checklist rather than pretending to verify GSTR-2B matching automatically
(that needs a live GSTN/GSP integration — see TODO in
app/workflows/gst/gst_workflow.py).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class OutwardSupply:
    description: str
    taxable_value: float
    gst_rate: float  # e.g. 0.18 for 18%


@dataclass
class GSTLiabilityResult:
    total_taxable_value: float
    output_tax: float
    itc_claimed: float
    net_payable: float
    per_supply: list[dict]


def compute_gst_liability(
    outward_supplies: list[OutwardSupply],
    eligible_itc: float,
) -> GSTLiabilityResult:
    per_supply = []
    total_taxable_value = 0.0
    output_tax = 0.0

    for s in outward_supplies:
        tax = round(s.taxable_value * s.gst_rate, 2)
        total_taxable_value += s.taxable_value
        output_tax += tax
        per_supply.append({
            "description": s.description,
            "taxable_value": s.taxable_value,
            "gst_rate": s.gst_rate,
            "tax": tax,
        })

    output_tax = round(output_tax, 2)
    net_payable = round(output_tax - eligible_itc, 2)

    return GSTLiabilityResult(
        total_taxable_value=round(total_taxable_value, 2),
        output_tax=output_tax,
        itc_claimed=round(eligible_itc, 2),
        net_payable=net_payable,
        per_supply=per_supply,
    )


ITC_ELIGIBILITY_CHECKLIST = [
    "Supplier has filed their GSTR-1 for the period (invoice visible in GSTR-2B)",
    "A valid tax invoice / debit note is held",
    "Goods or services have actually been received",
    "Payment (including the GST component) made to the supplier within 180 days",
    "Not a blocked credit under Section 17(5) (e.g. motor vehicles, club memberships, etc.)",
]


@dataclass
class InwardSupply:
    description: str
    taxable_value: float
    gst_rate: float
    supplier_gstin: str | None = None
    has_valid_tax_invoice: bool = True


@dataclass
class ITCResult:
    total_input_tax: float
    total_eligible_itc: float
    total_blocked_itc: float
    per_supply: list[dict]


# Section 17(5) blocked-credit categories that can be recognised from a plain-
# text invoice description. This is a heuristic first pass, not a substitute
# for GSTR-2B matching (see ITC_ELIGIBILITY_CHECKLIST) — every flagged/passed
# item still needs human confirmation before being claimed.
BLOCKED_CREDIT_KEYWORDS = [
    "motor vehicle", "motor car", "car purchase", "car insurance",
    "club membership", "health insurance", "life insurance",
    "food and beverage", "outdoor catering", "beauty treatment",
    "health services", "cosmetic and plastic surgery", "rent-a-cab",
    "employee travel benefit", "works contract service for construction",
]


def _blocked_credit_reason(description: str) -> str | None:
    lowered = description.lower()
    for keyword in BLOCKED_CREDIT_KEYWORDS:
        if keyword in lowered:
            return f"Blocked credit under Section 17(5): matched '{keyword}' in description"
    return None


def compute_eligible_itc(inward_supplies: list[InwardSupply]) -> ITCResult:
    """Computes candidate eligible ITC from purchase invoices. Flags (does not
    silently drop) supplies with no valid tax invoice, or a description
    matching a known Section 17(5) blocked-credit category. Everything else
    is treated as eligible pending the human GSTR-2B/payment confirmations
    in ITC_ELIGIBILITY_CHECKLIST — this function never claims to have done
    that matching itself."""
    per_supply = []
    total_input_tax = 0.0
    total_eligible = 0.0
    total_blocked = 0.0

    for s in inward_supplies:
        tax = round(s.taxable_value * s.gst_rate, 2)
        total_input_tax += tax

        reason = None
        if not s.has_valid_tax_invoice:
            reason = "No valid tax invoice on file"
        else:
            reason = _blocked_credit_reason(s.description)

        eligible = reason is None
        if eligible:
            total_eligible += tax
        else:
            total_blocked += tax

        per_supply.append({
            "description": s.description,
            "supplier_gstin": s.supplier_gstin,
            "taxable_value": s.taxable_value,
            "gst_rate": s.gst_rate,
            "tax": tax,
            "eligible": eligible,
            "reason": reason,
        })

    return ITCResult(
        total_input_tax=round(total_input_tax, 2),
        total_eligible_itc=round(total_eligible, 2),
        total_blocked_itc=round(total_blocked, 2),
        per_supply=per_supply,
    )
