# Database validation report

## SQLite — PASS

Executed in isolated pytest and temporary CLI databases. Verified table creation, valid insertion, duplicate prevention, repeated ingestion, schema mismatch without modifying existing rows, incompatible integer/text schema detection, foreign-key enforcement for metadata, and atomic clean/rejected table rollback. The CLI first run inserted 11 valid records and the repeat inserted 0/skipped 11. A separate 100,000-row run reported 100,000 new records and SQL `COUNT(*)` returned 100,000.

Destination non-integer fields now use SQLAlchemy `Text` rather than fixed `VARCHAR(4096)`, reducing MySQL row-size pressure. Integer inference is computed once per source column. A remaining design limit is that the loader materializes the full CSV and row payload in memory.

## MySQL — BLOCKED

No test server or credentials were available. The implementation counts hashes absent before insertion, under per-table MySQL advisory locks, rather than using `ON DUPLICATE KEY UPDATE` rowcount. A pure regression test validates unique-new-hash semantics. Actual MySQL lock behavior, dialect type inference, transaction/DDL effects, and insertion counts need live verification.

## PostgreSQL — BLOCKED

No test server or credentials were available. No connectivity or ingestion success is claimed.

## Not tested

Concurrent multi-process ingestion against live MySQL/PostgreSQL, invalid live credentials, large numeric boundaries on all three dialects, and all-null-column incremental schema evolution were not executed.
