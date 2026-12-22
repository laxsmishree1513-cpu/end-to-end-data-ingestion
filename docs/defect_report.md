# Defect report

## Resolved findings

| ID | Finding | Impact | Resolution | Verification |
|---|---|---|---|---|
| DEF-01 | Baseline `main.py` converted every age directly with `int()`, so the supplied `twenty` value crashed profiling. | Existing CLI could not complete on its committed sample. | Replaced hard-coded parsing with reusable profiling/validation; invalid numeric values are counted safely and quarantined in the general pipeline. | `test_duplicate_missing_date_and_numeric_quarantine`; actual CLI sample run succeeded. |
| DEF-02 | Existing `data_cleaning.py` read/wrote fixed relative paths and embedded employee-specific validation in module import execution. | Not reusable/testable from another directory; no structured report. | Preserved the employee rules behind `process_employee_csv` and an explicit cleaner profile/CLI arguments; generic API still uses general rules. | `test_existing_employee_cleaning_profile_is_preserved`; actual command produced 4 valid/9 rejected. |
| DEF-03 | Source numeric profile statistics initially attempted to parse every value after majority numeric inference. A non-numeric value in an otherwise numeric column caused a profile exception. | Profiling failed before quarantine could run. | Numeric statistics now include finite parseable values only; row-level validation still reports the invalid value. | Employee CLI completed; malformed numeric quarantine test passed. |
| DEF-04 | Initial implementation had no authentication, metadata store, API, ownership checks, web UI, persistent history, or execution summary. | Official internship phases and requested demo workflow were absent. | Added FastAPI/SQLite metadata, Argon2/JWT cookie auth, CSRF, user-scoped storage/tables, React workflow, persistent reports and SQL scripts. | 25 passing pytest cases and successful Vite production build. |

## Findings fixed in this validation pass

| ID | Severity | Finding and root cause | Resolution | Regression evidence | Retest |
|---|---|---|---|---|---|
| DEF-05 | P1 | MySQL affected-row semantics made `inserted_records` potentially incorrect. | Count distinct destination-missing hashes under per-table MySQL advisory locks; do not use MySQL `rowcount`. | `test_new_hash_count_does_not_depend_on_mysql_affected_rowcount`; live MySQL remains blocked. | Passed locally; live dialect blocked |
| DEF-06 | P1 | API failure reporting collapsed schema status and CLI exception handling discarded already computed records/profile. | Added stage statuses and retained ETL result through failed load reporting in API and CLI. | `test_failed_schema_load_keeps_profile_and_validation_statistics`. | Passed |
| DEF-07 | P1 | Password minimum was 8 despite the agreed 15-character project requirement. | Aligned registration browser validation, API schema, tests and README to 15. | API boundary test rejects 14 and accepts 15; frontend lint/build. | Passed |
| DEF-08 | P2 | Repository had no automated CI workflow. | Added GitHub Actions for pytest, frontend lint and build. | Same commands pass locally; GitHub has not run this workflow yet. | Local checks passed |
| DEF-09 | P2 | Non-date text ran through multiple `strptime` formats during profiling; inferred type work was repeated per destination row. | Added date-shape prefiltering, cached destination integer inference, and `TEXT` destination columns for non-integers. | 25 passing tests and 100,000-row ingestion in `docs/performance_report.md`. | Passed locally |
| DEF-10 | P1 | Table preparation created missing tables before validating all existing destination schemas. | Validate existing schemas first, then prepare missing tables. | `test_schema_preflight_does_not_create_other_tables_before_mismatch`. | Passed |

## Existing limitations

- MySQL and PostgreSQL were not available for end-to-end connectivity tests.
- Authentication rate limits are process-local, and stateless JWT logout does not revoke a copied token before expiry.
- Vite's production bundle is larger than its 500 kB advisory threshold.
- The app is a local development MVP; AWS deployment and browser automation were not performed.
