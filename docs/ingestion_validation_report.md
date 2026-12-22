# Data ingestion validation report

> Actual local SQLite CLI evidence from 2026-12-22. MySQL/PostgreSQL were not configured.

| Check | Observed result | Evidence |
|---|---|---|
| Source rows parsed | 13 | CLI JSON report |
| First run records inserted | 11 | CLI JSON report |
| Destination table rows | 11 | SQL COUNT(*) on employee_demo_release |
| Quarantined rows | 2 | Rejected CSV row count |
| Repeated run inserted | 0 | Second CLI report |
| Repeated run existing rows skipped | 11 | Second CLI report |
| Repeated schema validation | passed | Loader compared destination names and types |

## Verification query

```sql
SELECT COUNT(*) AS loaded_rows FROM employee_demo_release;
```

The first CLI execution inserted 11 valid records. The second inserted zero and skipped all 11 matching row fingerprints. Two invalid rows were quarantined with rejection reasons. The web service also persists rejected rows to its user-scoped rejected destination table.
