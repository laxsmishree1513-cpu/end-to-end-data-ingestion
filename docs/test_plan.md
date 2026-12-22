# Test plan

## Objective

Verify the supervisor's phases 1–6, including source profiling, cleansing and quarantine, SQL loading, repeat-run behavior, auth/session protection, ownership isolation, API/frontend compatibility, and generated reports.

## Scope and approach

- Unit tests exercise CSV parsing, profiling, normalization, validation, employee compatibility behavior, size limits, schema checks, and transaction rollback.
- FastAPI `TestClient` tests registration, duplicate email, login, cookies, CSRF, session errors, user isolation, upload, execution, history, results, download, and database failure.
- Integration tests use separate temporary metadata and destination SQLite databases from `tests/conftest.py`.
- A 5,000-row CSV measures a large file inside the 25 MiB limit.
- Frontend integration uses Playwright Chromium with isolated temporary metadata and destination SQLite databases on dedicated ports. FastAPI TestClient remains the API-level integration suite.
- Playwright covers registration/password minimum, protected-route redirect, session restoration, CSV preview/run, output downloads, repeat ingestion, execution deletion, page errors, and login widths at 360/768/1024/1440 pixels.
- MySQL/PostgreSQL connectivity is checked through actual driver connection attempts only when configured. No service was configured for this test run.

## Entry and exit criteria

Entry: Python requirements installed and test-only environment configured. Exit: mandatory scenarios pass; failed tests are fixed and rerun; actual result evidence is captured; frontend build succeeds; known external database limitations are stated.

## Isolation and safety

Tests use a temporary test root and never point to the repository's demo destination database. The rollback test creates a test-only SQLite table with a constraint and confirms that a failing batch leaves zero rows. Tests make no network calls except a local MySQL driver probe at `127.0.0.1:1`, which is expected to fail quickly and validates sanitized unavailable handling.

## Official cases

The detailed case IDs, expected outcomes, automation references, and actual results are in [`test_cases.xlsx`](test_cases.xlsx). Authentication/authorization and schema/transaction cases are included in addition to the supervisor's 11 input scenarios.
