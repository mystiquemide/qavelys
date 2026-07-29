# Documentation Information Architecture

The in-app portal is mounted at `/docs`. Canonical page source lives in
`frontend/src/content/docs/` and renders through React Markdown with GFM and
Mermaid support.

| Category | Slug | Purpose | Source evidence |
| --- | --- | --- | --- |
| Start | `/docs` | Product scope and learning paths | README, routes, settings |
| Tutorials | `/docs/quickstart` | Local installation and safe startup | README, Dockerfile |
| Tutorials | `/docs/first-asset` | Authenticated miss, receipt, verify, hit | origin tests and runbook |
| How-to | `/docs/authentication` | Access code setup and rotation | `main.py`, `config.py` |
| How-to | `/docs/rules` | Generation rule authoring | `rules.py`, `rules.json` |
| Reference | `/docs/api` | Real HTTP routes and examples | FastAPI routes, tests |
| Reference | `/docs/configuration` | Every supported environment variable | `config.py`, `.env.example` |
| Reference | `/docs/errors` | Status and quota contract | `main.py`, origin exceptions |
| Explanation | `/docs/architecture` | Components and deployment shape | Dockerfile, architecture docs |
| Explanation | `/docs/core-concepts` | Keys, hits, candidates, receipts | origin and storage code |
| Explanation | `/docs/storage-verification` | B2 layout and integrity chain | origin, storage, verification tests |
| Operations | `/docs/security` | Threats, controls, honest limits | security docs and middleware |
| Operations | `/docs/operations` | Build, health, recovery, deployment | Dockerfile, CI, runbook |
| Operations | `/docs/troubleshooting` | Evidence-led diagnosis | tests and runbook |
| Operations | `/docs/faq` | Common integration questions | verified project boundaries |
| Operations | `/docs/changelog` | Release notes and migration | Git history and current release |

## Navigation

The desktop portal uses a persistent sidebar. Mobile uses an explicit
documentation-menu control. Search matches page title, purpose, category, and
keywords. Every page has previous and next links.

## Accuracy boundaries

- No SDK is documented because none exists.
- No user-account flow, database, queue, webhook, pagination cursor, OAuth,
  JWT, RBAC, tracing, compliance certification, or Kubernetes support is
  claimed.
- Cloudflare Containers are documented as requiring the Workers Paid plan.
- Hash verification is not described as digital signing.

## Maintenance

Each page frontmatter records title, slug, section, order, purpose, keywords,
and last-updated date. Route changes must update the API page, changelog, and
any affected cross-links in the same checkpoint.
