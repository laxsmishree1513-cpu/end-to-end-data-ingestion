# Test results and final summary

Execution date: **2026-12-23** on Windows, Python 3.12.10.

## Automated tests

`python -m pytest -q` completed with **26 passed, 0 failed** in 11.47 seconds. One non-failing warning remains: Starlette reports its current `httpx` TestClient adapter is deprecated. Tests use isolated temporary SQLite databases and files.

Coverage exercised CSV parsing/profiling/cleaning, delimiter and BOM handling, Unicode and multiline values, invalid data quarantine, size limits, auth/password boundaries, CSRF, repeat execution, user isolation, downloads, owner-only execution deletion and artifact cleanup, schema mismatch handling, transaction rollback, failed-load report retention, and schema preflight without unintended table creation.

## Frontend checks

- `npm ci`: passed; 71 packages audited, 0 vulnerabilities reported by npm.
- `npm run lint`: passed with no lint diagnostics.
- `npm run build`: passed using Vite 8.4.5. The JavaScript chunk is 664.61 kB minified and 198.46 kB gzip, above the 500 kB advisory.
- `npm run test:e2e`: **3 Playwright tests passed** in Chromium. Tests cover auth and session restore, protected-route redirect, CSV preview/run, cleaned/rejected/report downloads, repeat-ingestion counts, history deletion, and login-page widths at 360/768/1024/1440 px.
- `http://localhost:5173/`: HTTP 200 in the running local development server.
- The browser ETL flow had no uncaught page errors. Full browser console/network inspection and responsive checks for dashboard/results pages remain untested.
- The workbook records 30 scenarios: 28 passed, 2 blocked (live MySQL/PostgreSQL), 0 untested.

## API and CLI checks

The FastAPI integration tests passed registration/login, cookie flags, invalid token, logout, protected routes, CSRF, upload validation, API execution, history/results/download, cross-user denial, repeated ingestion, and schema-failure statistics. The running `http://localhost:8000/api/health` endpoint returned HTTP 200.

The standalone CLI was run twice on `employee.csv` against a temporary SQLite DB and `final_test` table. First run: 13 input, 11 inserted, 2 rejected, success. Repeat: 0 inserted, 11 existing skipped, 2 rejected, success. The output included stage states and rejection reasons. The isolated database was created under the system temporary directory.

## Database status

- **SQLite — PASS:** API tests, CLI insert/repeat, actual SQL row count, schema checks, and transaction rollback passed.
- **MySQL — BLOCKED:** no live server or credentials. The new-key counting regression is unit-tested, but advisory-lock behavior and full ingestion need a real MySQL run.
- **PostgreSQL — BLOCKED:** no live server or credentials; no successful connection is claimed.

## Performance

A deterministic 100,000-row SQLite core pipeline run passed with 100,000 reported inserts and 100,000 rows from SQL `COUNT(*)`. It took 122.968 seconds; Python-traced peak memory was 121,265,646 bytes. Details and methodology are in [`performance_report.md`](performance_report.md).

The public UCI Iris CSV was ingested twice through the CLI: first run read 150, removed 3 exact duplicate rows, inserted 147, and rejected 0; repeat inserted 0 and skipped 147. SQL count verified 147. See [`public_dataset_validation.md`](public_dataset_validation.md).

## Readiness

Local SQLite demonstration, 26 pytest tests, and 3 Playwright tests pass. Submission remains conditional on live MySQL/PostgreSQL verification if required by the evaluator. Additional browser console/network auditing and responsive checks outside the login page remain untested. AWS deployment is not implemented (stretch goal). See the [test workbook](test_cases.xlsx), [browser report](browser_test_report.md), [defect report](defect_report.md), and [final validation report](final_validation_report.md).
