"""Bookkeeping / financial statements workflow — SCAFFOLD, not yet
implemented.

Planned shape:

  1. Ledger ingestion: parse a bank statement or accounting-software export
     (Tally/Zoho Books/QuickBooks CSV) into normalized transactions —
     reuse pypdf/pandas rather than the Claude-vision extraction path used
     for broker statements, since these are usually already tabular.
  2. Categorization: an LLM-assisted first pass mapping transactions to a
     standard chart-of-accounts, with the human confirming/correcting —
     never auto-post without review.
  3. Trial balance + basic financial statements (P&L, Balance Sheet) built
     with openpyxl the same way report_builder.py builds the Schedule FA
     workbook — formulas, not hardcoded totals, per this project's own
     xlsx conventions.
  4. Ratio analysis / period-over-period variance flags for review.

Not started yet — needs a client's actual ledger format to design the
categorization step around, rather than guessing at column layouts.
"""
