# Qavelys frontend

Vite + React + TypeScript UI for the generative media origin.

## Scripts

```bash
npm install
npm run dev      # http://127.0.0.1:5173 with API proxy
npm run build
npm run preview
```

## Backend proxy

Dev server proxies relative paths to `http://127.0.0.1:8000`:

- `/health`
- `/assets`
- `/api`
- `/judge`
- `/openapi.json`

Start the backend first:

```bash
# from repo root
.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

## Routes

| Path | Screen |
|---|---|
| `/` | Landing |
| `/studio` | Origin studio |
| `/runs/:runId` | Receipt |

See `docs/FRONTEND_PLAN.md` for gates and acceptance criteria.
