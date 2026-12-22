# Requirements traceability

Status is based on source inspection and actual test/run evidence. AWS is the supervisor's stretch goal.

| Official requirement | Status | Implementation | Verification evidence |
|---|---|---|---|
| Phase 1: read CSV, delimiter/encoding support, source understanding and profile | Complete | `etl_core.py`, `sniffer.py`, `docs/data_profiling_report.md` | `test_delimiter_and_bom`; actual profile report from 13-row `employee.csv` |
| Profile counts, schema/types, missing %, unique values, duplicates, numeric stats, issues | Complete | `etl_core.profile_records` | `test_valid_csv_profile_and_cleanse`; generated source profile report |
| Phase 2: null/whitespace handling, duplicate rows, dates, text/category, numeric and email rules | Complete with conservative rules | `etl_core.process_csv`; `docs/data_cleansing_rules.md` | core tests for clean/date/numeric/duplicate/null; `test_existing_employee_cleaning_profile_is_preserved` |
| Invalid record quarantine and rejection reasons | Complete | `etl_core.py`, `backend/etl_service.py`, `data_cleaning.py` | API pipeline test returns numeric/date reasons; actual rejected CSV count is 2 |
| Before/after data-quality comparison | Complete | API/CLI summaries and Results page | `docs/data_quality_report.md` has actual first and repeated run values |
| Phase 3 SQL design, PK/FK/index, SQL creation and validation scripts | Complete | `backend/models.py`, `database.py`, `sql/`, `docs/database_schema.md` | SQLAlchemy metadata initialized during API tests; schema mismatch and rollback tests |
| MySQL/PostgreSQL SQL connectivity | Implemented; external connectivity unverified | `database.py`, drivers in `requirements.txt`, connection API | MySQL local unavailable path tested; live MySQL/PostgreSQL services were not configured |
| Safe load, transactions, duplicate/re-run handling and schema validation | Complete for SQLite; drivers share dialect loader | `database.py` | repeated API/CLI tests, schema mismatch test, constraint rollback test; actual CLI second run skipped all 11 |
| Phase 4 integrated executable CLI, configuration, logs and summaries | Complete | `main.py`, `data_cleaning.py`, `backend/`, `.env.example` | CLI first/repeat run reports; pytest API-to-ETL flow |
| Data ingestion summary after execution and downloadable | Complete | CLI JSON, API results/download route, frontend Results | actual CLI summary; API report download test |
| Auth registration/login/logout/session, Argon2/JWT cookies/CSRF/rate limiting | Complete for local MVP | `backend/security.py`, `backend/main.py`, frontend AuthContext | registration/login/cookie/logout, invalid token, CSRF and protected API tests |
| User ownership and private files/history/table namespaces | Complete | `backend/etl_service.py`, `backend/main.py`, `database.py` | cross-user result and download denial test |
| React dashboard, actual statistics, upload/preview/run/history/results/download/connections | Complete for tested SQLite flows | `frontend/src/App.jsx`, `frontend/src/index.css`, `frontend/e2e/` | Playwright browser flow covers registration, session, preview/run, downloads, repeat, deletion, and responsive login widths |
| Phase 5 official cases, pytest evidence and defect report | Complete for local SQLite scope | `tests/`, `frontend/e2e/`, `docs/test_plan.md`, `docs/test_cases.xlsx`, `docs/test_results.md`, `docs/defect_report.md` | 26 passing pytest tests, 3 passing Playwright tests; workbook marks live MySQL/PostgreSQL blocked |
| Phase 6 installation, architecture, schema, cleansing, results and GitHub hygiene | Complete | README, `docs/`, `.gitignore`, `.env.example` | Git status reviewed; ignored secrets/data not staged |
| GitHub repository publish | Existing history published; validation changes pending | `origin` points at requested repository | Current validation changes are local and have not been pushed; user approval is required before publishing. |
| Public released dataset end-to-end validation | Complete for SQLite CLI | `main.py`, `database.py`, `docs/public_dataset_validation.md` | UCI Iris actual first/repeat runs and SQL count; 147 loaded unique rows from 150 source instances |
| AWS EC2 deployment | Not implemented (stretch goal) | — | No AWS resources or deployment evidence |
