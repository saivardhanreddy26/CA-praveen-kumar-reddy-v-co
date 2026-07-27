# AI CA Firm — Backend

FastAPI backend. See `../ARCHITECTURE.md` for the full picture.

## Setup

```
python -m venv venv          # already exists in this repo (Windows venv)
venv\Scripts\activate
pip install -r requirements.txt
```

`.env` already has `DATABASE_URL` (Supabase Postgres) and
`ANTHROPIC_API_KEY` configured.

## Migrate the database

```
alembic upgrade head
```

This applies the newest migration (`1608f4886fb6`), which adds `clients`,
`documents`, `engagements`, `tax_computations`, and a `role` column on
`users`. Existing users get `role='staff'` by default.

## Build the knowledge-base index (once, and after editing Knowledge_base/*.md)

```
python -m app.rag.ingest
```

## Run

```
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## Run the tools layer's own tests

The `app/tools/*.py` modules have no FastAPI/DB dependency and can be
exercised directly, e.g.:

```
python -c "
from datetime import date
from app.tools.capital_gains import Lot, Sale, compute_capital_gains, summarize
lots = [Lot('Grant A', 10, date(2023,6,20), 125.9952), Lot('Grant B', 52, date(2024,6,18), 182.2204)]
sale = Sale(quantity=62, sale_date=date(2026,3,18), sale_price_usd=214.00, transfer_expense_usd=7.50)
print(summarize(compute_capital_gains(lots, sale)))
"
```
