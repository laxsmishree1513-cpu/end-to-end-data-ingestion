# Playwright browser test report

Execution date: 2026-12-23, Windows, Chromium.

## Results

Command: `cd frontend; npm run test:e2e`

**3 passed, 0 failed.** Playwright starts FastAPI on port 8001 and Vite on 5174. Metadata, uploaded files, and SQLite destination data are isolated under a newly created system temporary directory. The regular local servers and user databases are not used by the test suite.

1. **Protected route and registration:** opening history without a session redirects to login; registration password inputs expose the 15-character minimum; a new account can sign in; reloading restores the authenticated dashboard.
2. **Browser ETL workflow:** upload and preview a CSV containing a valid record, invalid numeric record, and another valid record; run SQLite ETL; view rejection reason; download cleaned/rejected CSV and JSON report; repeat ingestion and verify existing-row count; delete one history record and verify the remaining run is present. No uncaught page errors occurred.
3. **Responsive login layout:** at 360, 768, 1024, and 1440 pixels, document scroll width did not exceed the viewport.

The first browser run exposed a CORS omission: `DELETE` was not allowed by the API middleware. The middleware now explicitly permits DELETE, and the browser delete flow passes.

## Limits

These tests exercise Chromium only. They do not perform full console/network request auditing, keyboard-only accessibility checks, responsive overflow measurements on every protected page, MySQL/PostgreSQL live ingestion, or Firefox/WebKit testing. Screenshots and traces are configured to be retained on failure under the ignored `frontend/test-results/` directory.
