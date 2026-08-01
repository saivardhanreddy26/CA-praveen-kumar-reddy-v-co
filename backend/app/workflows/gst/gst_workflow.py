"""LangGraph workflow: GST invoice PDF(s) -> liability + ITC eligibility
report. Mirrors app/workflows/income_tax/schedule_fa_workflow.py's shape.

Graph shape (linear; extraction of each document only runs if that
document's path was actually supplied):

    extract_sales -> extract_purchases -> compute_itc -> compute_liability
        -> generate_report -> END

Sales and purchase invoices are each optional so a single period close can
be run against whichever documents exist (sales-only, purchase-only, or
both). The graph is DB-agnostic: it takes PDF paths and a period label and
returns computed results + a report file path. Persisting that against a
Document/Engagement/TaxComputation row is the caller's job (see
app/api/tax.py) so this module stays independently testable.

What's still a TODO to reach full parity with the Income Tax workflow (see
this file's git history for the original scaffold notes):
  - Real ITC eligibility needs GSTR-2B matching via a GSTN/GSP API — today
    compute_eligible_itc() only checks "has a tax invoice" + a Section
    17(5) keyword screen, both flagged in the report as needing human
    confirmation.
  - Reverse-charge detection on inward supplies from unregistered dealers.
"""

from __future__ import annotations

from typing import Optional, TypedDict

from app.tools.document_extractor import extract_gst_invoices_from_pdf
from app.tools.gst import (
    OutwardSupply,
    InwardSupply,
    GSTLiabilityResult,
    ITCResult,
    compute_gst_liability,
    compute_eligible_itc,
)
from app.tools.report_builder import build_gst_workbook


class GSTState(TypedDict, total=False):
    sales_document_path: Optional[str]
    purchase_document_path: Optional[str]
    period_label: str
    report_out_path: str

    sales_extracted: dict
    purchase_extracted: dict
    outward_supplies: list[OutwardSupply]
    inward_supplies: list[InwardSupply]
    liability_result: Optional[GSTLiabilityResult]
    itc_result: Optional[ITCResult]
    report_path: str
    errors: list[str]


def _invoices_to_outward(invoices: list[dict]) -> list[OutwardSupply]:
    supplies = []
    for inv in invoices:
        desc = inv.get("description") or inv.get("invoice_number") or "Unlabelled supply"
        taxable_value = inv.get("taxable_value")
        gst_rate = inv.get("gst_rate")
        if taxable_value is None or gst_rate is None:
            continue
        supplies.append(OutwardSupply(description=desc, taxable_value=taxable_value, gst_rate=gst_rate))
    return supplies


def _invoices_to_inward(invoices: list[dict]) -> list[InwardSupply]:
    supplies = []
    for inv in invoices:
        desc = inv.get("description") or inv.get("invoice_number") or "Unlabelled supply"
        taxable_value = inv.get("taxable_value")
        gst_rate = inv.get("gst_rate")
        if taxable_value is None or gst_rate is None:
            continue
        supplies.append(InwardSupply(
            description=desc,
            taxable_value=taxable_value,
            gst_rate=gst_rate,
            supplier_gstin=inv.get("counterparty_gstin"),
            has_valid_tax_invoice=inv.get("has_visible_tax_invoice_number", True),
        ))
    return supplies


def node_extract_sales(state: GSTState) -> GSTState:
    errors = state.get("errors", [])
    path = state.get("sales_document_path")
    extracted: dict = {}
    outward: list[OutwardSupply] = []
    if path:
        try:
            extracted = extract_gst_invoices_from_pdf(path)
            outward = _invoices_to_outward(extracted.get("invoices", []) or [])
            if not outward:
                errors.append("no usable invoices found in sales document")
        except Exception as e:  # noqa: BLE001
            errors.append(f"sales invoice extraction failed: {e}")
    return {**state, "sales_extracted": extracted, "outward_supplies": outward, "errors": errors}


def node_extract_purchases(state: GSTState) -> GSTState:
    errors = state.get("errors", [])
    path = state.get("purchase_document_path")
    extracted: dict = {}
    inward: list[InwardSupply] = []
    if path:
        try:
            extracted = extract_gst_invoices_from_pdf(path)
            inward = _invoices_to_inward(extracted.get("invoices", []) or [])
            if not inward:
                errors.append("no usable invoices found in purchase document")
        except Exception as e:  # noqa: BLE001
            errors.append(f"purchase invoice extraction failed: {e}")
    return {**state, "purchase_extracted": extracted, "inward_supplies": inward, "errors": errors}


def node_compute_itc(state: GSTState) -> GSTState:
    errors = state.get("errors", [])
    inward = state.get("inward_supplies", [])
    itc_result = compute_eligible_itc(inward) if inward else None
    return {**state, "itc_result": itc_result, "errors": errors}


def node_compute_liability(state: GSTState) -> GSTState:
    errors = state.get("errors", [])
    outward = state.get("outward_supplies", [])
    itc_result = state.get("itc_result")
    eligible_itc = itc_result.total_eligible_itc if itc_result else 0.0

    liability_result = None
    if outward:
        try:
            liability_result = compute_gst_liability(outward, eligible_itc)
        except Exception as e:  # noqa: BLE001
            errors.append(f"GST liability computation failed: {e}")
    elif not itc_result:
        errors.append("no sales or purchase invoices supplied; nothing to compute")

    return {**state, "liability_result": liability_result, "errors": errors}


def node_generate_report(state: GSTState) -> GSTState:
    errors = state.get("errors", [])
    out_path = state.get("report_out_path") or "reports/gst_summary.xlsx"
    try:
        report_path = build_gst_workbook(
            liability=state.get("liability_result"),
            itc=state.get("itc_result"),
            period_label=state["period_label"],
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

    graph = StateGraph(GSTState)
    graph.add_node("extract_sales", node_extract_sales)
    graph.add_node("extract_purchases", node_extract_purchases)
    graph.add_node("compute_itc", node_compute_itc)
    graph.add_node("compute_liability", node_compute_liability)
    graph.add_node("generate_report", node_generate_report)

    graph.set_entry_point("extract_sales")
    graph.add_edge("extract_sales", "extract_purchases")
    graph.add_edge("extract_purchases", "compute_itc")
    graph.add_edge("compute_itc", "compute_liability")
    graph.add_edge("compute_liability", "generate_report")
    graph.add_edge("generate_report", END)
    return graph.compile()


def run_gst_workflow(
    period_label: str,
    sales_document_path: Optional[str] = None,
    purchase_document_path: Optional[str] = None,
    report_out_path: Optional[str] = None,
) -> GSTState:
    if not sales_document_path and not purchase_document_path:
        raise ValueError("at least one of sales_document_path/purchase_document_path is required")

    app_graph = build_graph()
    initial_state: GSTState = {
        "sales_document_path": sales_document_path,
        "purchase_document_path": purchase_document_path,
        "period_label": period_label,
        "report_out_path": report_out_path or f"reports/gst_summary_{period_label}.xlsx",
        "errors": [],
    }
    return app_graph.invoke(initial_state)
