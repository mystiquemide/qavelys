# Qavelys frontend

Vite + React + TypeScript UI for the generative media origin.

## Scripts

```bash
npm install
npm run dev      # http://127.0.0.1:5173 with API proxy
npm run build
npm run preview
npm run test:e2e # deterministic mocked backend, desktop + mobile
```

## Backend proxy

Dev server proxies relative paths to `http://127.0.0.1:8000`:

- `/health`
- `/assets`
- `/api`
- `/reports`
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
| `/docs` | Searchable developer documentation |

The production Docker image builds `frontend/dist` and serves the SPA from the
FastAPI origin, including deep-link fallback and runtime absolute OG URLs.
Only the explicit generate action uses `/assets/{key}`. Read-only UI paths use
`/api/assets/{key}` and cannot generate on a miss.

When backend health reports generation authentication as required, the Studio
shows a password-style access-code field. The value stays in `sessionStorage`
for the current tab and is sent only as a bearer token to the explicit
generation request. It is never part of the frontend build.

Product behavior and interface constraints are documented in
`../docs/DESIGN.md` and `../docs/ARCHITECTURE.md`.
