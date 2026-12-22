# Architecture

```mermaid
flowchart LR
  Browser[React + Vite dashboard] -->|HttpOnly JWT cookie + CSRF token| API[FastAPI REST API]
  API --> Auth[Argon2 authentication and ownership checks]
  API --> Meta[(SQLite metadata: users and runs)]
  API --> Core[Reusable CSV profiler and ETL service]
  Core --> Files[(Per-user input, clean, reject, report files)]
  Core --> Loader[Transactional SQLAlchemy loader]
  Loader --> SQLite[(SQLite destination)]
  Loader --> MySQL[(MySQL destination)]
  Loader --> Postgres[(PostgreSQL destination)]
  CLI[Python CLI] --> Core
  CLI --> Loader
```

## Request flow

1. The browser submits registration/login to `/api/auth/*`. Passwords are Argon2 hashed; a short-lived signed token is stored in an HttpOnly cookie. A second, readable cookie provides the CSRF value sent in `X-CSRF-Token` on state-changing protected calls.
2. `/api/preview` validates the upload and returns a real source profile plus a small preview. Preview files are removed after parsing.
3. `/api/etl/run` creates a UUID, stores source and output files under `data/users/{user_id}/{run_id}`, runs shared `etl_core` rules, loads valid and quarantined rows, and persists a JSON result and summary to metadata SQLite.
4. History, results, preview and download routes require the authenticated owner. Every run lookup includes both run ID and user ID.
5. Destination rows are isolated in `u{user_id}_{table}`. `_etl_hash` fingerprints the complete cleaned row and is the synthetic primary key used for idempotent re-runs.

Metadata and destination databases are separate. Destination table DDL is dynamic, but schema changes are rejected rather than silently applied. Inserts use a SQLAlchemy transaction and dialect-specific conflict-ignore semantics.

## Boundaries and limitations

- Synchronous processing runs in the API worker; there is no background queue or streaming progress.
- Authentication rate limits are process-local. Stateless logout clears the local cookie but cannot revoke a copied JWT before expiry.
- A crash between writing files and committing run metadata can leave an orphaned private directory. There is no cleanup job in this MVP.
- MySQL and PostgreSQL are supported through environment-configured drivers but require external services to verify end-to-end connectivity.
- The source parser currently reads the entire accepted 25 MB upload into memory, which is appropriate for this demonstration limit.
