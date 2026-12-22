# Database schema

## Application metadata (SQLite)

Metadata is stored separately from ETL destinations in `META_DATABASE_URL` (default `data/metadata.db`).

| Table | Key columns | Purpose |
|---|---|---|
| `users` | `id` primary key; `email` unique and indexed | Authentication identity, Argon2 hash, active state, creation time |
| `etl_runs` | `id` UUID primary key; `user_id` foreign key and indexed | Per-user execution summary, status, counts, duration, sanitized error, result JSON |

`etl_runs.user_id` references `users.id` with cascade delete. The ORM creates the indexes and foreign key at startup, and SQLite foreign-key enforcement is enabled on each connection. No automatic schema migration is performed; this MVP's metadata schema is initialized on an empty or compatible database.

## Dynamic destination tables

For a user-supplied `staff`, the isolated name is like `u17_staff`. The rejected companion uses `u17_staff_rejected` and appends `rejection_reason`. User IDs and names are sanitized and capped. SQLAlchemy quotes identifiers; SQL values are bound parameters.

Each destination table has `_etl_hash VARCHAR(64)` as a synthetic primary key. It is the SHA-256 of the full normalized row (not an invented business relationship). CSV columns are inferred as integer or text; names suggestive of IDs, codes, phones, and postal identifiers stay text. Existing column order/names and basic integer-vs-text compatibility are checked before loading. A mismatch is rejected without altering the destination schema.

## Keys, indexes, and integrity

- Metadata: primary keys on user and execution ID; unique email; indexes on email and `etl_runs.user_id`.
- Dynamic destination: synthetic row-hash primary key for idempotency; no cross-dataset foreign keys are inferred.
- Inserts are parameterized, batched up to 500, and wrapped in one SQLAlchemy transaction for clean and rejected tables. Dialect conflict-ignore prevents duplicate fingerprints. DDL occurs before inserts and transaction semantics vary by database engine.

## Connection settings

SQLite destination defaults to `data/destinations.sqlite3`. MySQL and PostgreSQL are configured with separate discrete `.env` fields. The API does not accept arbitrary SQL or database URLs from the browser and never returns credentials.

See [`../sql/create_tables.sql`](../sql/create_tables.sql) and [`../sql/validation_queries.sql`](../sql/validation_queries.sql) for representative SQL.
