# API validation report

The FastAPI `TestClient` suite passed local health-related/authenticated API integration paths for registration, login, `/me` behavior through session tests, logout, dashboard/history/results/download, database test, preview validation, and ETL run. It verifies cookie/CSRF behavior and ownership enforcement.

The integrated user flow covered register/login, SQLite pipeline run, actual structured results, repeat execution (0 newly inserted and existing rows skipped), profile report download, processed CSV download, history persistence during the test client session, and cross-user denial. A schema-mismatch run returned a failed execution report while retaining input/profile/valid counts and stage status.

Execution deletion is tested with CSRF denial, cross-user 404, owner deletion (204), removal of the run's private artifact directory, absence from history/results, and confirmation that already-loaded destination rows remain.

The live health URL returned HTTP 200. The route-level database-unavailable check used MySQL port 1 and returned a sanitized unavailable status. Playwright verified the browser CORS/auth/upload/run/download/delete path on temporary services. Actual external DB connections and concurrent HTTP load were not run. The API run endpoint records ETL failure in the result body with HTTP 201 because it successfully created a history resource; clients must inspect `execution_status`.
