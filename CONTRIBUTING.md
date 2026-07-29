# Contributing to Qavelys

Contributions that improve reliability, provider boundaries, storage
verification, documentation, and accessibility are welcome.

## Start Here

Look for issues labeled `good first issue` or `help wanted`. For larger changes,
open an issue first so the behavior, security boundary, and test scope can be
agreed before implementation.

By participating, you agree to follow the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Local Setup

Prerequisites:

- Python 3.12
- Node.js 22
- Docker for container checks

```bash
git clone https://github.com/mystiquemide/qavelys.git
cd qavelys

python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt

npm --prefix frontend ci
npm --prefix cloudflare ci
```

Copy `.env.example` to `.env.local` only when integration work requires live
providers. Unit and browser tests use controlled fixtures and do not need live
credentials.

## Development

Start the backend:

```bash
.venv/bin/python -m uvicorn app.main:app \
  --app-dir backend \
  --host 127.0.0.1 \
  --port 8000
```

Start the frontend:

```bash
npm --prefix frontend run dev
```

## Verification

Run the checks affected by your change:

```bash
PYTHONPATH=backend PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  .venv/bin/python -m pytest -q

npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend run test:e2e
npm --prefix cloudflare run check
```

Do not run live generation checks unless you own the configured provider quota
and intend to spend it.

## Pull Requests

- Keep changes focused.
- Add tests for behavioral changes.
- Update public documentation when contracts change.
- Do not commit `.env.local`, credentials, local memory, generated QA output,
  dependency folders, or build artifacts.
- Include screenshots for visible interface changes.
- Confirm `git diff --check` passes.

Security vulnerabilities should follow [SECURITY.md](SECURITY.md), not a public
issue.
