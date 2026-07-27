# AI CA Firm — Architecture

A multi-client platform for a Chartered Accountancy firm: staff log in,
manage clients, upload documents, and run agent workflows that automate
CA work — starting with the Income Tax / Schedule FA + Capital Gains
workflow this project was bootstrapped from (proven by hand against two
real clients' Amazon and Oracle RSU statements before being encoded here).

## Stack

- **Backend**: FastAPI + SQLAlchemy + Alembic, Postgres (Supabase-hosted).
  JWT auth, already working before this build.
- **Agents/workflows**: LangGraph for multi-step pipelines (currently just
  Income Tax; GST/TDS/Bookkeeping/Audit are scaffolded, see below).
  Claude (Anthropic SDK) for document understanding (native PDF reading)
  and the knowledge-base chat.
- **RAG**: sentence-transformers (local embeddings, no API key) + Chroma
  (persisted under `Knowledge_base/.chroma_index`).
- **Frontend**: React + TypeScript + Vite, minimal.

## Backend layout

```
backend/app/
  models/       SQLAlchemy tables: User, Client, Document, Engagement, TaxComputation
  schemas/      Pydantic request/response shapes
  services/     DB access functions (one file per model, thin — no business logic)
  tools/        The actual CA logic, framework-agnostic, unit-testable in isolation:
                  fx_rates.py        SBI TTBR lookups (Schedule FA + Rule 115 conventions)
                  schedule_fa.py     Initial/Peak/Closing value computation
                  capital_gains.py   FIFO lot matching, LTCG/STCG classification
                  stock_prices.py    yfinance-backed historical price lookup
                  document_extractor.py   Claude-based PDF -> structured JSON
                  report_builder.py  openpyxl workbook generation
                  gst.py             Basic GST liability calc (output tax - ITC)
  workflows/    LangGraph pipelines that call the tools above:
                  income_tax/  — DONE: extract -> schedule_fa -> capital_gains -> report
                  gst/ tds/ bookkeeping/ audit/  — scaffolds only, see each file's docstring
  agents/       (reserved for a router/orchestrator agent once >1 workflow is live)
  rag/          ingest.py (build the knowledge base index), retriever.py (query it)
  prompts/      All LLM prompts, kept as plain text/constants, separate from code
  api/          FastAPI routers: auth, clients, documents, engagements, tax, chat
```

## Why the tools/workflows split

Every number that ends up in a client's tax return should be traceable to
a deterministic function you can unit test without an LLM in the loop. The
LLM's job is narrowly scoped to reading messy PDFs into structured JSON
(`document_extractor.py`) and answering knowledge-base questions
(`chat.py`) — it never computes a tax figure itself. `app/tools/*.py` has
no FastAPI/LangGraph/DB dependency, so each one was verified directly
against the real Amazon/Oracle numbers while building this (see the git
history / session — every function reproduced the manually-computed
figures exactly before being wired into the API).

## Known environment constraint (read before debugging "why doesn't X import")

This scaffold was built in a sandboxed environment with **no access to
PyPI or npm** — only syntax-level verification (`py_compile`) and pure-
Python logic tests were possible there. Your own machine's venv already
has the full `requirements.txt` stack installed (see `backend/venv`), so:

```
cd backend
venv\Scripts\activate        # Windows
pip install -r requirements.txt   # picks up the newly-added deps (openpyxl, pypdf, yfinance, chromadb, sentence-transformers)
alembic upgrade head          # applies the new clients/documents/engagements/tax_computations tables
uvicorn app.main:app --reload
```

```
cd frontend
npm install
npm run dev
```

Run `python -m app.rag.ingest` once (from `backend/`, venv active) to build
the knowledge-base vector index before using the chat page.

## What's genuinely done vs. scaffolded

**Done and tested** (logic verified against real data, wired into the API):
FX rate lookups, Schedule FA computation, Capital Gains computation
(FIFO + LTCG/STCG), report generation, the Income Tax LangGraph workflow,
client/document/engagement CRUD, JWT auth (pre-existing).

**Scaffolded, not implemented**: document extraction has never been run
against a real PDF in this environment (no API access) — test it first
against a known statement and compare to a manual computation before
trusting it for a real filing. GST/TDS/Bookkeeping/Audit workflows are
documented stubs (see each workflow file's docstring for the concrete next
steps). The RAG knowledge base has only 4 seed documents — it will say "I
don't have that" for almost everything until more reference material is
added.
