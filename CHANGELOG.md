# Changelog

All notable changes to Qavelys are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Changed

- Public repository structure and documentation cleaned for product release
- Canonical server-rendered run report moved to `/reports/{run_id}`
- Legacy `/judge/{run_id}` links redirect to the canonical report route
- Run reports load media through the non-generating read-only asset route

## 0.1.0 - 2026-07-29

### Added

- B2-first generative media origin with authenticated generation misses
- Groq prompt refinement and Genblaze NVIDIA candidate generation
- Deterministic quality gate with final and reject persistence
- Canonical B2 receipts with nine integrity checks
- React Origin Studio, run history, receipt views, and in-app documentation
- Production QA CLI, Docker image, and Render deployment configuration
- Backend, frontend, and Cloudflare CI workflows
