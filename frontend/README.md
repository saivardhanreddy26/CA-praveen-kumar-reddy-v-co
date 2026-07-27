# CA Firm Frontend (minimal scaffold)

React + TypeScript + Vite. Talks to the FastAPI backend via `/api/*`
(proxied to `http://localhost:8000` in `vite.config.ts`).

## Run it

```
npm install
npm run dev
```

Then open http://localhost:5173. Register a staff account, sign in, add a
client, upload a broker/RSU statement, create an "Income Tax" engagement,
and click "Run" against a document + engagement to generate the Schedule
FA + Capital Gains workbook (opens the download automatically).

## What's here vs. not yet

Built: login/register, client list + add, per-client engagements and
document upload, triggering the Schedule FA workflow, a knowledge-base
chat page.

Not built yet: editing/deleting clients from the UI, a proper
document/engagement detail view beyond this single page, any GST/TDS/
bookkeeping/audit screens (their backend workflows are still stubs too —
see `backend/app/workflows/*/`), role-based views for client-portal logins
vs staff.
