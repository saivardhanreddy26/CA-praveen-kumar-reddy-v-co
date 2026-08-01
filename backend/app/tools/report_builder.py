"""Builds the client-facing Schedule FA + Capital Gains Excel workbook from
computed results (see schedule_fa.py / capital_gains.py). Same layout style
proven out by hand for the Amazon/Oracle cases: an Assumptions tab with
every source figure and flagged caveat, plus clean Schedule FA / Schedule CG
tables an assessee (or their CA) can copy straight into the ITR portal.
"""

from __future__ import annotations

import os
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.tools.schedule_fa import ScheduleFAResult
from app.tools.capital_gains import LotGainResult
from app.tools.gst import GSTLiabilityResult, ITCResult

FONT = "Arial"
_blue = Font(name=FONT, color="0000FF")
_black = Font(name=FONT, color="000000")
_bold = Font(name=FONT, bold=True)
_header_font = Font(name=FONT, bold=True, color="FFFFFF")
_header_fill = PatternFill("solid", fgColor="1F4E78")
_note_fill = PatternFill("solid", fgColor="FFFF00")
_thin = Side(style="thin", color="999999")
_border = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)


def _header_row(ws, row: int, headers: list[str], n_cols: int | None = None):
    for i, h in enumerate(headers):
        c = ws.cell(row=row, column=1 + i, value=h)
        c.font = _header_font
        c.fill = _header_fill
        c.border = _border
        c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")


def build_schedule_fa_sheet(wb: Workbook, results: list[ScheduleFAResult], year: int):
    ws = wb.create_sheet("Schedule FA")
    ws.sheet_view.showGridLines = False
    ws["A1"] = f"Schedule FA - Table A3 (Foreign Equity/Debt Interest) - CY{year}"
    ws["A1"].font = Font(name=FONT, bold=True, size=13)
    ws.merge_cells("A1:L1")

    headers = [
        "Sl. No.", "Country", "Name of the entity", "Address of the entity", "ZIP Code",
        "Nature of entity", "Initial value (INR)", "Peak value (INR)", "Closing value (INR)",
    ]
    _header_row(ws, 3, headers)

    row = 4
    for i, r in enumerate(results, start=1):
        values = [
            i, r.country, r.entity_name, r.address, r.zip_code,
            "Foreign Equity", r.initial_value_inr, r.peak_value_inr, r.closing_value_inr,
        ]
        for j, v in enumerate(values):
            c = ws.cell(row=row, column=1 + j, value=v)
            c.font = _black
            c.border = _border
            c.alignment = Alignment(wrap_text=True, vertical="center")
            if j in (6, 7, 8):
                c.number_format = "#,##0"
        row += 1

    note_row = row + 1
    flagged = [r for r in results if r.peak_is_estimate]
    if flagged:
        names = ", ".join(r.entity_name for r in flagged)
        ws.cell(
            row=note_row, column=1,
            value=(f"Peak value flagged as an ESTIMATE for: {names}. "
                   f"Confirm the exact peak date/price before filing."),
        ).font = Font(name=FONT, italic=True, size=9, color="9C0006")
        ws.cell(row=note_row, column=1).fill = _note_fill
        ws.merge_cells(f"A{note_row}:I{note_row + 1}")

    widths = [8, 16, 26, 32, 10, 20, 16, 16, 16]
    for i, w in enumerate(widths):
        ws.column_dimensions[get_column_letter(1 + i)].width = w
    return ws


def build_schedule_cg_sheet(wb: Workbook, results: list[LotGainResult]):
    ws = wb.create_sheet("Schedule CG")
    ws.sheet_view.showGridLines = False
    ws["A1"] = "Capital Gains on Sale of Foreign Shares"
    ws["A1"].font = Font(name=FONT, bold=True, size=13)
    ws.merge_cells("A1:J1")

    headers = [
        "Lot", "Qty", "Date of Acquisition", "Date of Transfer", "Holding (months)",
        "LTCG/STCG", "Cost (INR)", "Full Value of Consideration (INR)",
        "Expenditure on Transfer (INR)", "Capital Gain (INR)",
    ]
    _header_row(ws, 3, headers)

    row = 4
    for r in results:
        values = [
            r.lot_label, r.quantity, r.acquisition_date.isoformat(), r.sale_date.isoformat(),
            r.holding_period_months, r.classification, r.cost_inr, r.consideration_inr,
            r.transfer_expense_inr, r.gain_inr,
        ]
        for j, v in enumerate(values):
            c = ws.cell(row=row, column=1 + j, value=v)
            c.font = _black
            c.border = _border
            if j in (6, 7, 8, 9):
                c.number_format = "#,##0"
        row += 1

    total_row = row
    ws.cell(row=total_row, column=1, value="Total").font = _bold
    ws.merge_cells(f"A{total_row}:F{total_row}")
    for col in (7, 8, 9, 10):
        letter = get_column_letter(col)
        c = ws.cell(row=total_row, column=col, value=f"=SUM({letter}4:{letter}{total_row - 1})")
        c.font = _bold
        c.number_format = "#,##0"

    widths = [22, 8, 16, 16, 14, 12, 14, 20, 18, 16]
    for i, w in enumerate(widths):
        ws.column_dimensions[get_column_letter(1 + i)].width = w
    return ws


def build_gst_summary_sheet(
    wb: Workbook,
    liability: GSTLiabilityResult | None,
    itc: ITCResult | None,
    period_label: str,
):
    ws = wb.create_sheet("GST Summary")
    ws.sheet_view.showGridLines = False
    ws["A1"] = f"GST Summary - {period_label}"
    ws["A1"].font = Font(name=FONT, bold=True, size=13)
    ws.merge_cells("A1:F1")

    row = 3
    ws.cell(row=row, column=1, value="Outward Supplies").font = _bold
    row += 1
    if liability and liability.per_supply:
        headers = ["Description", "Taxable Value (INR)", "GST Rate", "Tax (INR)"]
        _header_row(ws, row, headers)
        row += 1
        for s in liability.per_supply:
            ws.cell(row=row, column=1, value=s["description"]).border = _border
            ws.cell(row=row, column=2, value=s["taxable_value"]).border = _border
            ws.cell(row=row, column=2).number_format = "#,##0"
            ws.cell(row=row, column=3, value=s["gst_rate"]).border = _border
            ws.cell(row=row, column=3).number_format = "0%"
            ws.cell(row=row, column=4, value=s["tax"]).border = _border
            ws.cell(row=row, column=4).number_format = "#,##0"
            row += 1
    else:
        ws.cell(row=row, column=1, value="(none uploaded this run)").font = Font(name=FONT, italic=True)
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="Input Tax Credit (Inward Supplies)").font = _bold
    row += 1
    if itc and itc.per_supply:
        headers = ["Description", "Supplier GSTIN", "Taxable Value (INR)", "GST Rate", "Tax (INR)", "Eligible?", "Reason if blocked"]
        _header_row(ws, row, headers)
        row += 1
        for s in itc.per_supply:
            values = [
                s["description"], s.get("supplier_gstin") or "", s["taxable_value"],
                s["gst_rate"], s["tax"], "Yes" if s["eligible"] else "No", s.get("reason") or "",
            ]
            for j, v in enumerate(values):
                c = ws.cell(row=row, column=1 + j, value=v)
                c.border = _border
                if j == 2 or j == 4:
                    c.number_format = "#,##0"
                if j == 3:
                    c.number_format = "0%"
                if j == 5 and v == "No":
                    c.font = Font(name=FONT, color="9C0006")
            row += 1
    else:
        ws.cell(row=row, column=1, value="(none uploaded this run)").font = Font(name=FONT, italic=True)
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="Net Summary").font = _bold
    row += 1
    summary_rows = [
        ("Total Output Tax", liability.output_tax if liability else 0.0),
        ("Total Eligible ITC", itc.total_eligible_itc if itc else 0.0),
        ("Total Blocked/Ineligible ITC (excluded)", itc.total_blocked_itc if itc else 0.0),
        ("Net GST Payable", liability.net_payable if liability else -(itc.total_eligible_itc if itc else 0.0)),
    ]
    for label, value in summary_rows:
        ws.cell(row=row, column=1, value=label).font = _bold if label == "Net GST Payable" else _black
        c = ws.cell(row=row, column=2, value=value)
        c.number_format = "#,##0"
        c.font = _bold if label == "Net GST Payable" else _black
        row += 1

    if itc and itc.per_supply:
        note_row = row + 1
        ws.cell(
            row=note_row, column=1,
            value=("ITC eligibility above is a first-pass check (valid tax invoice + Section 17(5) "
                   "keyword screen only). Confirm each 'Eligible' item against GSTR-2B, actual receipt "
                   "of goods/services, and the 180-day payment rule before filing."),
        ).font = Font(name=FONT, italic=True, size=9, color="9C0006")
        ws.cell(row=note_row, column=1).fill = _note_fill
        ws.merge_cells(f"A{note_row}:G{note_row + 1}")

    widths = [30, 18, 18, 12, 14, 10, 40]
    for i, w in enumerate(widths):
        ws.column_dimensions[get_column_letter(1 + i)].width = w
    return ws


def build_gst_workbook(
    liability: GSTLiabilityResult | None,
    itc: ITCResult | None,
    period_label: str,
    out_path: str,
) -> str:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    build_gst_summary_sheet(wb, liability, itc, period_label)
    wb.save(out_path)
    return out_path


def build_workbook(
    fa_results: list[ScheduleFAResult],
    cg_results: list[LotGainResult],
    year: int,
    out_path: str,
) -> str:
    """Writes the workbook to `out_path` (creating parent dirs as needed)
    and returns the path. Caller is responsible for running it through
    LibreOffice/Excel once (or shipping cached values) if formulas must
    display correctly in non-Excel viewers — see the xlsx skill notes this
    project was bootstrapped from."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)

    if fa_results:
        build_schedule_fa_sheet(wb, fa_results, year)
    if cg_results:
        build_schedule_cg_sheet(wb, cg_results)

    if not fa_results and not cg_results:
        wb.create_sheet("Empty")

    wb.save(out_path)
    return out_path
