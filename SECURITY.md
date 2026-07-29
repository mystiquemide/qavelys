# Security Policy

## Reporting

Do not open a public issue for a suspected vulnerability.

Send a private report to `splashmediahub@gmail.com` with:

- affected route, component, or commit
- impact and required preconditions
- reproduction steps or proof of concept
- suggested mitigation, when available

Do not include live credentials, private prompts, or customer data. You should
receive an acknowledgement within five business days.

## Supported Version

Security fixes target the current `main` branch and the active production
deployment.

## Security Boundaries

- Provider and B2 credentials are server-side secrets.
- Generation must fail closed when production authentication is unavailable.
- Public receipts include prompt provenance.
- The B2 bucket is private.
- Process-local quotas and locks require replacement before multi-instance
  scaling.

Implementation details and accepted dependency constraints are documented in
[Backend Security Status](docs/SECURITY.md).
