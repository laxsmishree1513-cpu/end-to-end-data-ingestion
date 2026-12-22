# Project documentation

## Objective and scope

ETL Studio is an end-to-end CSV ingestion demonstration covering profiling, cleansing, validation, rejection quarantine, SQL loading, repeat execution, reporting, and tests. It implements official internship phases 1–6. AWS EC2 is an optional stretch goal and is not deployed.

## Components

- `etl_core.py`: reusable UTF-8/BOM and delimiter-aware CSV reader, source/after profiler, normalization, validation, deduplication, output writers, and report writer.
- `database.py`: SQLAlchemy URL configuration, safe SQL identifiers, user table namespace, destination schema validation, synthetic row fingerprints, and inserts.
- `main.py`: CLI ingestion and summary reports. `data_cleaning.py` keeps a cleaning-only CLI using the same core.
- `backend/`: FastAPI auth, ownership, metadata models, ETL adapter, downloads, connection checks, logging, and dashboard APIs.
- `frontend/`: React/Vite dashboard, registration/login, protected views, pipeline preview/execution, history, results, profile, and connection checks.
- `sql/`: representative schema and validation queries.

## Installation and execution

Follow the root [README](../README.md) for Windows PowerShell setup. API configuration is environment-based via `.env`. Local SQLite starts without credentials. MySQL and PostgreSQL use discrete host/port/database/user/password environment values rather than browser-provided connection strings.

## Input and output

CSV uploads must have a `.csv` extension, content, unique non-empty header names, parseable rows, UTF-8 encoding, and fit the 25 MB limit. Profiles report dimensions, inferred types, missing counts and percentages, unique counts, duplicate records, numeric statistics, and issues. The ETL report includes source count, cleaned/valid, rejected, within-file duplicates removed, existing database records skipped, inserted rows, target database, status, duration, and reason counts. Output CSVs and JSON report remain available to the owning user.

## Database design

Application metadata tables are described in [database schema documentation](database_schema.md). Destination table names are sanitized and namespaced by user. Columns are dynamically inferred from source values; `_etl_hash` is a synthetic row primary key. Arbitrary CSV relationships and natural keys are not assumed. SQL files show metadata and representative employee demonstration design.

## Verification

The test plan and cases were prepared before final test evidence. See [test results](test_results.md), [test cases workbook](test_cases.xlsx), and [defect report](defect_report.md). Tests exercise temporary SQLite storage and do not target user databases.

## Known limitations and next steps

The application is a local MVP. It has no password reset, email verification, MFA, database credential UI, job queue, migration system, archival policy, or public deployment hardening. Login limiting is process-local. Stateless JWTs cannot be revoked after a cookie is copied. Next improvements include a durable rate limiter, async jobs, explicit per-dataset schema contracts, report retention controls, migration tooling, and AWS deployment after cost/security planning.
