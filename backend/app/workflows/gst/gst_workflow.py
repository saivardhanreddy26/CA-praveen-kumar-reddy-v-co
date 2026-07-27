"""GST return workflow — SCAFFOLD.

Working today: app/tools/gst.py computes output tax / net payable from
taxable values and a supplied ITC figure (see compute_gst_liability).

TODO to reach parity with the Income Tax workflow:
  1. Document extraction: parse sales/purchase invoice PDFs or a GSTR-2B
     JSON export into OutwardSupply / inward-supply structures (reuse the
     Claude-PDF-extraction pattern from app/tools/document_extractor.py —
     a GST-specific prompt is needed since invoice line items differ a lot
     from a stock-plan statement).
  2. ITC eligibility: real matching against GSTR-2B (needs a GSTN/GSP API
     integration, or a manually-uploaded GSTR-2B export) rather than a
     checklist the human just confirms.
  3. Reverse charge detection: flag inward supplies from unregistered
     dealers / notified RCM categories automatically.
  4. Report: a GSTR-3B-shaped summary workbook (mirrors report_builder.py's
     approach) plus a computation row saved via
     engagement_service.save_computation(computation_type=GST_LIABILITY).
  5. Wire into a LangGraph StateGraph the same way schedule_fa_workflow.py
     does once step 1-2 exist, so it becomes a real multi-step agent
     instead of a single tool call.
"""

from app.tools.gst import compute_gst_liability, OutwardSupply, ITC_ELIGIBILITY_CHECKLIST  # noqa: F401
