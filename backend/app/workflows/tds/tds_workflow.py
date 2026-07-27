"""TDS return workflow — SCAFFOLD, not yet implemented.

Planned shape (mirrors app/workflows/income_tax/schedule_fa_workflow.py):

  1. app/tools/tds.py: a TDS_SECTION_RATES table (192, 194C, 194J, 194Q,
     194-IB, 195, ...) + compute_tds(section, amount, deductee_type,
     has_valid_pan, lower_deduction_certificate=None) -> deducted amount,
     applying the higher rate under Section 206AA where PAN is missing/
     invalid, and honouring a Section 197 lower/nil-deduction certificate
     where one is on file.
  2. Document extraction: parse a payroll register / vendor payment ledger
     export into per-payee transactions (reuse the Claude-PDF/CSV
     extraction pattern from document_extractor.py).
  3. Late deduction / late deposit / late filing interest & fee computation
     (Sections 201(1A), 234E) for a compliance-health report.
  4. Report: a 24Q/26Q-shaped summary workbook + a computation row saved
     via engagement_service.save_computation(computation_type=TDS_LIABILITY).

Not building the rate table yet because TDS section rates/thresholds are
exactly the kind of number that goes stale fast — starting stub here so
the next work session can seed it from a current, dated source rather than
training-data recall.
"""
