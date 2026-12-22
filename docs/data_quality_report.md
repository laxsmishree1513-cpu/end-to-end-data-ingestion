# Before-and-after data quality report

> Actual CLI runs of `employee.csv` against local SQLite. Counts come from the generated JSON summary and a SQL count query.

| Measure | First execution | Repeated execution |
|---|---:|---:|
| Input records | 13 | 13 |
| Clean records considered | 11 | 11 |
| Inserted records | 11 | 0 |
| Existing records skipped | 0 | 11 |
| Rejected records | 2 | 2 |
| Exact duplicate rows removed | 0 | 0 |
| Status | success | success |
| Duration | 0.1428s | 0.0792s |

## Measured source and output completeness

- Missing values before: 4.
- Missing values after cleansing: 4.
- Completeness before: 96.92%.
- Completeness after: 96.36%.
- Completeness change: -0.56 percentage points.

Completeness after filtering can be lower if quarantined rows contain fewer missing cells than the source average. No values were imputed.

## Rejection reasons

- Invalid numeric value in age: 1
- Invalid date format in joining_date: 1
