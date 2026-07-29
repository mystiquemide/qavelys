# Qavelys QA CLI

Run the CLI from the repository root:

```bash
./bin/qavelys --help
```

The wrapper uses the project Python 3.12 environment when it exists.

## Common Commands

```bash
./bin/qavelys health
./bin/qavelys doctor
./bin/qavelys config check
./bin/qavelys auth check
./bin/qavelys api check
./bin/qavelys flow list
./bin/qavelys flow run read-only-proof
./bin/qavelys qa
./bin/qavelys qa full
./bin/qavelys deploy check --url https://origin.example
./bin/qavelys diagnose
./bin/qavelys report
```

## Output Flags

All substantive commands accept:

- `--json`
- `--quiet`
- `--verbose`
- `--ci`
- `--timeout SECONDS`
- `--environment local|ci|production`
- `--url URL`

## Exit Codes

- `0`: no failed checks. Warnings may be present.
- `1`: one or more checks failed or no report exists.
- `2`: invalid command or argument.

## Artifacts

The latest command writes:

- `artifacts/qa/summary.json`
- `artifacts/qa/summary.md`
- `artifacts/qa/junit.xml`

Artifacts are ignored by Git. JSON fields and check IDs are stable for CI and
agent use.

## Safety

The CLI does not call a generation-capable route. `read-only-proof` fetches a
known object through `/api/assets`, reads its receipt, and recomputes integrity.
It does not write or delete B2 objects and does not spend provider quota.
