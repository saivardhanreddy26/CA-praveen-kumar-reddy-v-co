"""Statutory audit support workflow — SCAFFOLD, not yet implemented.

Planned shape:

  1. Audit program checklist per engagement (standard programs for cash,
     receivables, payables, revenue, fixed assets, etc.) stored as
     structured data, not prose, so progress can be tracked per item.
  2. Sampling helper: given a population (e.g. all sales invoices for the
     year from the bookkeeping workflow's ledger), pick a statistically
     reasonable sample for vouching.
  3. Analytical procedures: ratio/trend flags (reuses the bookkeeping
     workflow's financial statement output once that exists).
  4. Working paper generation: an organized workbook/document per audit
     area, referencing the specific transactions sampled.

This is the least-defined domain of the four scaffolded here — a real
audit methodology (SA 200-series compliant) needs sign-off from the firm's
audit partner before being encoded as automation, not just an engineering
guess. Treat this file as a placeholder for that conversation.
"""
