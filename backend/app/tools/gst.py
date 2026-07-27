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
