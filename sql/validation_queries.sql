-- Run count and status checks in the application metadata database.
SELECT status, COUNT(*) AS executions, SUM(total_records) AS input_records,
       SUM(inserted_records) AS inserted_records, SUM(rejected_records) AS rejected_records
FROM etl_runs
GROUP BY status;

-- Per-run ingestion summary (bind :run_id in a SQL client).
SELECT id, filename, database_type, table_name, total_records, valid_records,
       rejected_records, duplicate_records, inserted_records, execution_time, status
FROM etl_runs
WHERE id = :run_id;

-- Verify metadata ownership relationship and orphan-free run records.
SELECT r.id, r.user_id
FROM etl_runs AS r
LEFT JOIN users AS u ON u.id = r.user_id
WHERE u.id IS NULL;

-- For a generated destination table, replace the identifier with the sanitized
-- user-isolated name displayed in the run report. The bind value is a SQL parameter.
SELECT COUNT(*) AS loaded_rows FROM employee_ingestion_demo;
SELECT COUNT(DISTINCT _etl_hash) AS unique_fingerprints,
       COUNT(*) - COUNT(DISTINCT _etl_hash) AS duplicate_fingerprints
FROM employee_ingestion_demo;
SELECT rejection_reason, COUNT(*) AS rejected_rows
FROM employee_ingestion_demo_rejected
GROUP BY rejection_reason
ORDER BY rejected_rows DESC;
