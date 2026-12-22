# ETL Studio

**Intelligent Data Ingestion and Processing Platform**

ETL Studio profiles CSV data, applies documented dataset-agnostic cleanup, quarantines invalid rows, and loads valid records into SQLite, MySQL, or PostgreSQL. A React dashboard provides session-based authentication, per-user run history, previews, reports, and downloads. The original employee dataset and CLI entry points remain available.

## Quick start (Windows PowerShell)

Requirements: Python 3.11+ and Node.js 20.19+ (or 22.12+). From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a private JWT key in `.env` (or run `.start.ps1`, which creates one if `.env` is absent). Then run in separate terminals:

```powershell
python -m uvicorn backend.main:app --reload --port 8000
```

```powershell
cd frontend
npm install
npm run dev -- --host localhost
```

Or use `.start.ps1` at the repository root to open both development servers. Open:

- UI: http://localhost:5173
- API health: http://localhost:8000/api/health
- API docs: http://localhost:8000/docs

Register using a password of at least 15 characters. SQLite is ready by default. MySQL and PostgreSQL require their respective `MYSQL_*` or `POSTGRES_*` values in `.env`. Use one hostname consistently (`localhost`) so the browser sends local cookies.

## CLI

The standalone CLI shares the same profiling, cleaning, reporting, and loading code as the API:

```powershell
python main.py --input employee.csv --database sqlite --table employee_demo
```

Default output files go to the ignored `data/cli-output/` directory. The CLI summary is written to `ingestion_summary.json`; source profiling is written to `source_profile.json`. Use `--output-dir` to select another output directory. The cleaning-only compatibility command remains available:

```powershell
python data_cleaning.py --input employee.csv --output-dir data/cleaned-demo
```

Optional required columns can be set with `ETL_REQUIRED_COLUMNS=employee_id,email` in `.env`. With no declared schema, the application does not invent mandatory columns for arbitrary CSV files.

## Architecture and data handling

The FastAPI service uses Argon2 password hashes, 45-minute signed JWT cookies, CSRF double-submit checks for authenticated POST requests, an eight-attempt per-IP login limit, and user-scoped execution/file paths. Metadata lives in a separate SQLite database. Destination table names have a user namespace. `_etl_hash` is a synthetic primary key over a complete normalized row because a generic CSV has no dependable natural key; exact re-runs skip matching rows. Existing table columns and basic types are checked before inserts and are never silently altered.

The data cleaner trims whitespace, maps common null markers to blank values, normalizes email case, standardizes supported date formats in columns whose names indicate a date/time, validates clearly numeric columns, and canonicalizes case-only variants for low-cardinality text categories. Invalid records are saved to a rejection CSV and destination quarantine table with reasons. Optional missing values are kept blank rather than filled with guessed values. See [cleansing rules](docs/data_cleansing_rules.md).

## Tests and documentation

```powershell
python -m pytest -q
cd frontend
npm ci
npx playwright install chromium
npm run lint
npm run build
npm run test:e2e
```

Python and browser tests use isolated temporary databases and files. Playwright launches separate FastAPI and Vite services on ports 8001 and 5174. On Windows, stop the regular Vite dev server before running `npm ci` so its native binding is not locked. MySQL and PostgreSQL connection tests need live instances and credentials; no successful connectivity is claimed without those. The supervisor's phases, test evidence, database model, actual profile report, public UCI dataset run, and requirements traceability are documented under [`docs/`](docs/project_documentation.md).

## Security and GitHub

`.env`, metadata/destination databases, per-user uploads/results, logs, and frontend build output are ignored. Do not put production credentials or private datasets into the repository. JWT logout clears the browser cookie; a copied stateless JWT remains valid until its 45-minute expiry, so token revocation is not immediate. The app is a local-development MVP, not a hardened public deployment.

To publish after review:

```powershell
git status
git add -A
git commit -m "Build ETL Studio ingestion platform"
git push origin master
```

AWS EC2 deployment is an optional stretch goal and was not included in this local MVP.
