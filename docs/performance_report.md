# Performance validation

## Stress run

Executed in the local Windows/Python 3.12.10 environment on 2026-12-22 using the real profiling, cleaning, CSV writer, SQLAlchemy SQLite loader, and SQL row-count verification functions. The temporary input and database were created outside the repository and are not committed.

| Records | CSV bytes | End-to-end core duration | Python traced peak | Rejected | Duplicates removed | Reported inserts | SQL count | Result |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 100,000 | 4,627,923 | 122.968 s | 121,265,646 bytes (115.7 MiB) | 0 | 0 | 100,000 | 100,000 | Passed |

The dataset is deterministic: `record_id`, 20 repeating `category` values, decimal `amount`, and unique email values. Python `tracemalloc` measures Python-managed allocations and excludes some native allocations. Duration covers CSV extraction/profile/transformation, writing cleaned and rejected CSVs, table preparation/insertion, and report writing; it does not include HTTP upload, server startup, or browser rendering. No independent process RSS sampling was captured. The result establishes correctness at 100k rows, while the 123-second duration and roughly 116 MiB traced peak leave room for a streaming or chunked-processing follow-up.

## Limits and service status

- Upload limit is 25 MiB. Automated tests exercise a 5,000-row accepted file and reject a file above the byte limit.
- A near-limit successful upload was not run end-to-end.
- Live MySQL and PostgreSQL performance and compatibility were not tested because no server/credentials were available.
- The production JavaScript bundle is 663.56 kB minified (198.11 kB gzip), above Vite's 500 kB advisory threshold.
