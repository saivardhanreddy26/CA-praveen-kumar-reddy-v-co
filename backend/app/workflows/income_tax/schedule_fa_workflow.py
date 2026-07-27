"""LangGraph workflow: broker statement PDF -> Schedule FA + Capital Gains
report. This is the automated version of the manual process used to
produce the Amazon/Oracle Schedule FA workbooks this platform is
bootstrapped from.

Graph shape (linear, but expressed as a graph so branching — e.g. multiple
documents per engagement, or a human-review pause — can be added later
without restructuring):

    extract_document -> build_schedule_fa -> build_capital_gains -> generate_report -> END

The graph itself is DB-agnostic: it takes a PDF path and a target calendar
year and returns computed results + a report file path. Persisting that
against a Document/Engagement/TaxComputation row is the caller's job (see
app/api/tax.py) so this module stays independently testable.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Optional, TypedDict

from app.tools.document_extractor import extract_from_pdf
from app.tools.schedule_fa import compute_schedule_fa, ValuationPoint, ScheduleFAResult
from app.tools.capital_gains import Lot, Sale, compute_capital_gains, LotGainResult
from app.tools.report_builder import build_workbook


class IncomeTaxState(TypedDict, total=False):
    document_path: str
    year: int
    company_address: str
    company_zip: str
    report_out_path: str

    extracted: dict
    fa_results: list[ScheduleFAResult]
    cg_results: list[LotGainResult]
    report_path: str
    errors: list[str]


def node_extract_document(state: IncomeTaxState) -> IncomeTaxState:
    errors = state.get("errors", [])
    try:
        extracted = extract_from_pdf(state["document_path"])
    except Exception as e:  # noqa: BLE001 - surface any extraction failure into state
        errors.append(f"extraction failed: {e}")
        extracted = {}
    return {**state, "extracted": extracted, "errors": errors}


def _checkpoints_from_extracted(extracted: dict, year: int) -> list[ValuationPoint]:
    points: list[ValuationPoint] = []
    for cp in extracted.get("holding_checkpoints", []) or []:
        d = date.fromisoformat(cp["date"])
        qty = cp.get("quantity")
        price = cp.get("price_usd")
        value = cp.get("value_usd")
        if qty is None:
            continue
        if price is None and value is not None and qty:
            price = value / qty
        if price is None:
            continue
        points.append(ValuationPoint(d, qty, price))
    return points


def node_build_schedule_fa(state: IncomeTaxState) -> IncomeTaxState:
    errors = state.get("errors", [])
    extracted = state.get("extracted", {})
    year = state["year"]

    points = _checkpoints_from_extracted(extracted, year)
    fa_results: list[ScheduleFAResult] = []
    if points:
        try:
            result = compute_schedule_fa(
                entity_name=extracted.get("company_name", "Unknown"),
                year=year,
                checkpoints=points,
                address=state.get("company_address", ""),
                zip_code=state.get("company_zip", ""),
                peak_is_estimate=len(points) < 3,
                notes=extracted.get("extraction_notes", []),
            )
            fa_results.append(result)
        except Exception as e:  # noqa: BLE001
            errors.append(f"schedule_fa computation failed: {e}")
    else:
        errors.append("no holding_checkpoints with quantity+price found; Schedule FA skipped")

    return {**state, "fa_results": fa_results, "errors": errors}


def node_build_capital_gains(state: IncomeTaxState) -> IncomeTaxState:
    errors = state.get("errors", [])
    extracted = state.get("extracted", {})

    lots = [
        Lot(
            label=f"Grant {vl.get('grant_date') or vl['vest_or_settlement_date']}",
            quantity=vl["quantity_retained"],
            acquisition_date=date.fromisoformat(vl["vest_or_settlement_date"]),
            cost_price_usd=vl["fair_market_value_usd_per_share"],
        )
        for vl in extracted.get("vesting_lots", []) or []
    ]

    cg_results: list[LotGainResult] = []
    for sale in extracted.get("sale_transactions", []) or []:
        try:
            s = Sale(
                quantity=sale["quantity"],
                sale_date=date.fromisoformat(sale["sale_date"]),
                sale_price_usd=sale["price_usd_per_share"],
                transfer_expense_usd=sale.get("fees_usd") or 0.0,
            )
            cg_results.extend(compute_capital_gains(lots, s))
        except Exception as e:  # noqa: BLE001
            errors.append(f"capital gains computation failed for sale {sale}: {e}")

    return {**state, "cg_results": cg_results, "errors": errors}


def node_generate_report(state: IncomeTaxState) -> IncomeTaxState:
    errors = state.get("errors", [])
    out_path = state.get("report_out_path") or "reports/schedule_fa_cg_report.xlsx"
    try:
        report_path = build_workbook(
            fa_results=state.get("fa_results", []),
            cg_results=state.get("cg_results", []),
            year=state["year"],
            out_path=out_path,
        )
    except Exception as e:  # noqa: BLE001
        errors.append(f"report generation failed: {e}")
        report_path = ""
    return {**state, "report_path": report_path, "errors": errors}


def build_graph():
    # Imported lazily so this module (and its node functions) can be used/
    # tested without langgraph installed — only building/compiling the
    # actual graph needs it.
    from langgraph.graph import StateGraph, END

    graph = StateGraph(IncomeTaxState)
    graph.add_node("extract_document", node_extract_document)
    graph.add_node("build_schedule_fa", node_build_schedule_fa)
    graph.add_node("build_capital_gains", node_build_capital_gains)
    graph.add_node("generate_report", node_generate_report)

    graph.set_entry_point("extract_document")
    graph.add_edge("extract_document", "build_schedule_fa")
    graph.add_edge("build_schedule_fa", "build_capital_gains")
    graph.add_edge("build_capital_gains", "generate_report")
    graph.add_edge("generate_report", END)
    return graph.compile()


def run_income_tax_workflow(
    document_path: str,
    year: int,
    company_address: str = "",
    company_zip: str = "",
    report_out_path: Optional[str] = None,
) -> IncomeTaxState:
    app_graph = build_graph()
    initial_state: IncomeTaxState = {
        "document_path": document_path,
        "year": year,
        "company_address": company_address,
        "company_zip": company_zip,
        "report_out_path": report_out_path or f"reports/schedule_fa_cg_{year}.xlsx",
        "errors": [],
    }
    return app_graph.invoke(initial_state)
