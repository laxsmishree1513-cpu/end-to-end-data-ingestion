# Defect report

## Resolved findings

| ID | Finding | Impact | Resolution | Verification |
|---|---|---|---|---|
| DEF-01 | Baseline `main.py` converted every age directly with `int()`, so the supplied `twenty` value crashed profiling. | Existing CLI could not complete on its committed sample. | Replaced hard-coded parsing with reusable profiling/validation; invalid numeric values are counted safely and quarantined in the general pipeline. | `test_duplicate_missing_date_and_numeric_quarantine`; actual CLI sample run succeeded. |
| DEF-02 | Existing `data_cleaning.py` read/wrote fixed relative paths and embedded employee-specific validation in module import execution. | Not reusable/testable from another directory; no structured report. | Preserved the employee rules behind `process_employee_csv` and an explicit cleaner profile/CLI arguments; generic API still uses general rules. | `test_existing_employee_cleaning_profile_is_preserved`; actual command produced 4 valid/9 rejected. |
| DEF-03 | Source numeric profile statistics initially attempted to parse every value after majority numeric inference. A non-numeric value in an otherwise numeric column caused a profile exception. | Profiling failed before quarantine could run. | Numeric statistics now include finite parseable values only; row-level validation still reports the invalid value. | Employee CLI completed; malformed numeric quarantine test passed. |
| DEF-04 | Initial implementation had no authentication, metadata store, API, ownership checks, web UI, persistent history, or execution summary. | Official internship phases and requested demo workflow were absent. | Added FastAPI/SQLite metadata, Argon2/JWT cookie auth, CSRF, user-scoped storage/tables, React workflow, persistent reports and SQL scripts. | 17 passing pytest cases and successful Vite production build. |

## Open limitations (not defects hidden by the test run)

- MySQL and PostgreSQL were not available for end-to-end connectivity tests.
- Authentication rate limits are process-local, and stateless JWT logout does not revoke a copied token before expiry.
- Vite's production bundle is larger than its 500 kB advisory threshold.
- The app is a local development MVP; AWS deployment and browser automation were not performed.
