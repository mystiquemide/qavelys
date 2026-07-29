---
title: Local quickstart
slug: quickstart
section: Tutorials
order: 10
purpose: Install Qavelys, validate configuration, and open the local application.
keywords: install, local, quickstart, python, node, docker
updated: July 29, 2026
---

This tutorial starts the FastAPI backend and React frontend for local development. It does not generate media until you explicitly use the Studio.

## Prerequisites

- Python 3.12
- Node.js 22
- Docker 29 or compatible
- A private Backblaze B2 bucket and application key
- NVIDIA NIM and Groq API keys

## 1. Install backend dependencies

From the repository root:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
```

## 2. Configure local secrets

```bash
cp .env.example .env.local
openssl rand -hex 32
```

Put the generated value in `ORIGIN_GENERATION_TOKEN`. Fill the B2, NVIDIA, and Groq values in `.env.local`. Never commit that file.

See [Configuration reference](/docs/configuration) for every variable.

## 3. Start the backend

```bash
.venv/bin/uvicorn app.main:app \
  --app-dir backend \
  --host 127.0.0.1 \
  --port 8000
```

In another terminal:

```bash
curl -fsS http://127.0.0.1:8000/health
```

Expected output includes `"status":"ok"`. Confirm `b2.configured`, `genblaze.configured`, `groq.configured`, and `origin.generation_auth_configured` are `true`.

## 4. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The Vite server proxies API routes to port `8000`.

## 5. Check the read-only path

1. Open the landing page.
2. Open **Studio**.
3. Confirm the verified seed image appears.
4. Select **Check B2 cache**.
5. Confirm the result is `HIT`.

This path reads an existing B2 object and does not spend provider quota.

## Build the production image

```bash
docker build -t qavelys .
docker run --rm --env-file .env.local \
  -p 127.0.0.1:8000:8000 \
  qavelys
```

The image serves the built frontend and API from one origin at port `8000`.

## Next step

Continue to [Generate your first asset](/docs/first-asset).
