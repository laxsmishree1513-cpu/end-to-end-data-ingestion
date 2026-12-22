# Test results and final summary

Execution date: **2026-12-22** (Windows, Python 3.12.10).

## Automated Python suite

Command:

```text
python -m pytest -q
```

Actual final output:

```text
..............                                                           [100%]
17 passed, 1 warning in 10.30s
```

The single warning is from the installed Starlette TestClient adapter noting that its current `httpx` integration is deprecated. There were no failing tests. The test cases include the supervisor's 11 scenarios plus employee compatibility, auth/authorization, schema safety, and rollback.

## Frontend build

Command: `npm run build` from `frontend/`.

Actual result: Vite 8.4.5 production build **succeeded**. Vite emitted a non-failing warning that the minified JavaScript chunk is over 500 kB (663.56 kB before gzip; 198.12 kB gzip). Code splitting is a future optimization.

## Live local smoke check

Uvicorn and Vite development servers were started from the project directory. `http://localhost:8000/api/health`, `http://localhost:8000/docs`, and `http://localhost:5173/` each returned HTTP 200. Both development processes were stopped after verification.

## Actual SQLite CLI evidence

The final-code `employee.csv` CLI run reported 13 rows, 11 inserted, 2 rejected, 0 exact duplicate rows removed, success, and 0 existing rows skipped. SQL verification returned 11 rows in `employee_demo_release`; the rejected CSV had 2 rows. A second run reported 0 inserted and 11 existing records skipped. Rejection reasons were one invalid numeric age and one invalid joining date. See [data quality report](data_quality_report.md) and [ingestion validation report](ingestion_validation_report.md).

The existing employee-specific cleaner was separately run to a temporary directory and produced 4 valid and 9 rejected rows, matching the original behavior.

## Database connectivity

- SQLite: actual CLI ingestion, repeat run, and table count succeeded.
- MySQL: live service/credentials were not configured. Automated connection test used local port 1 and received the expected sanitized `unavailable` result.
- PostgreSQL: live service/credentials were not configured; no success is claimed.

## Final status

All automated cases recorded in [`test_cases.xlsx`](test_cases.xlsx) passed. Frontend-to-backend registration/session/upload/run/results/download paths passed through the API integration tests. Browser automation, live MySQL/PostgreSQL, and AWS EC2 deployment remain outside the verified environment.
