from __future__ import annotations
import json, logging, time
import os
from pathlib import Path
from uuid import uuid4
from database import DATA_DIR, destination_url, isolated_table, load_tables
from etl_core import ETLError, process_csv, write_csv, write_report
from .database import SessionLocal
from .models import EtlRun

logger = logging.getLogger("etl_studio")

def execute_pipeline(
    user_id: int,
    filename: str,
    content: bytes,
    database_type: str,
    custom_table: str | None = None,
    connection_url: str | None = None
) -> dict:
    run_id = str(uuid4())
    safe_filename = Path(filename).name[:200] or "upload.csv"
    base = (DATA_DIR / "users" / str(user_id) / run_id).resolve()
    base.mkdir(parents=True, exist_ok=False)
    source = base / "input.csv"
    source.write_bytes(content)
    start = time.perf_counter()
    result = None
    stages = {"extraction": "not_started", "profiling": "not_started", "validation": "not_started",
              "schema_validation": "not_started", "database_loading": "not_started"}
    table = isolated_table(user_id, custom_table or Path(safe_filename).stem)
    status, error, insert_result, rejected_insert = "failed", None, {"inserted_records": 0, "existing_records_skipped": 0}, {"inserted_records": 0}
    try:
        required = [x.strip() for x in os.getenv("ETL_REQUIRED_COLUMNS", "").split(",") if x.strip()]
        stages["extraction"] = "in_progress"
        result = process_csv(source, required_columns=required)
        stages.update(extraction="passed", profiling="passed",
                      validation="passed_with_rejections" if result["rejected"] else "passed")
        cleaned_path, rejected_path = base / "cleaned.csv", base / "rejected.csv"
        write_csv(cleaned_path, result["columns"], result["cleaned"])
        write_csv(rejected_path, result["columns"], result["rejected"])
        url = connection_url or destination_url(database_type)
        rejected_table = isolated_table(user_id, f"{custom_table or Path(safe_filename).stem}_rejected")
        tables = {table: (result["columns"], result["cleaned"])}
        if result["rejected"]:
            rejected_columns = result["columns"] + ["rejection_reason"]
            tables[rejected_table] = (rejected_columns, result["rejected"])
        stages["schema_validation"] = "in_progress"
        stages["database_loading"] = "in_progress"
        def schema_validated() -> None:
            stages["schema_validation"] = "passed"
        loaded_tables = load_tables(url, tables, on_schema_validated=schema_validated)
        insert_result = loaded_tables[table]
        rejected_insert = loaded_tables.get(rejected_table, {"inserted_records": 0})
        stages["database_loading"] = "passed"
        status = "success"
    except (ETLError, ValueError) as exc:
        error = str(exc)
        if stages["extraction"] == "in_progress":
            stages["extraction"] = "failed"
        if stages["schema_validation"] == "in_progress":
            stages["schema_validation"] = "failed"
        if stages["database_loading"] == "in_progress":
            stages["database_loading"] = "failed" if stages["schema_validation"] == "passed" else "not_started"
    except Exception as exc:
        # Keep diagnostics in logs; API consumers get a sanitized message.
        logger.error("ETL run %s failed for user %s on %s: %s", run_id, user_id, database_type, type(exc).__name__)
        error = "Database connection or ingestion failed. Check server logs and database configuration."
        if stages["extraction"] == "in_progress": stages["extraction"] = "failed"
        if stages["schema_validation"] == "in_progress": stages["schema_validation"] = "failed"
        if stages["database_loading"] == "in_progress":
            stages["database_loading"] = "failed" if stages["schema_validation"] == "passed" else "not_started"
    duration = round(time.perf_counter() - start, 4)
    if result is None:
        result = {"columns": [], "records": [], "cleaned": [], "rejected": [], "profile": {}, "after_profile": {}, "duplicate_records": 0, "missing_before": 0, "missing_after": 0}
    loaded = int(insert_result.get("inserted_records", 0))
    skipped = int(insert_result.get("existing_records_skipped", 0))
    input_cells = len(result["records"]) * len(result.get("columns", []))
    output_cells = len(result["cleaned"]) * len(result.get("columns", []))
    completeness_before = round(100 * (input_cells - result["missing_before"]) / input_cells, 2) if input_cells else 0
    completeness_after = round(100 * (output_cells - result["missing_after"]) / output_cells, 2) if output_cells else 0
    report = {"execution_id": run_id, "input_filename": safe_filename, "total_records": len(result["records"]),
              "records_loaded": loaded, "rejected_records": len(result["rejected"]),
              "duplicates_removed": result["duplicate_records"], "existing_records_skipped": skipped,
              "selected_database": database_type, "execution_status": status,
              "execution_duration": duration, "rejection_reasons": result.get("report", {}).get("rejection_reasons", {}),
              "cleaned_records": len(result["cleaned"]), "valid_records": len(result["cleaned"]),
              "inserted_records": loaded, "table_name": table, "cleaned_table": table,
              "rejected_table": isolated_table(user_id, f"{custom_table or Path(safe_filename).stem}_rejected"),
              "schema_validation": stages["schema_validation"], "stages": stages,
              "missing_values_before": result["missing_before"], "missing_values_after": result["missing_after"],
              "quality_improvement": round(completeness_after - completeness_before, 2),
              "data_quality_metrics": {"completeness_before_percent": completeness_before,
                                       "completeness_after_percent": completeness_after,
                                       "completeness_improvement_percentage_points": round(completeness_after - completeness_before, 2),
                                       "accepted_record_percent": round(100 * len(result["cleaned"]) / len(result["records"]), 2) if result["records"] else 0},
              "error": error}
    if status == "success" and loaded == 0 and skipped == 0 and not result["cleaned"]:
        report["execution_status"] = "success"
    serialized = {**report, "profile": result.get("profile", {}), "after_profile": result.get("after_profile", {}),
                  "cleaned_preview": result.get("cleaned", [])[:100], "rejected_preview": result.get("rejected", [])[:100]}
    write_report(base / "report.json", serialized)
    session = SessionLocal()
    try:
        row = EtlRun(id=run_id, user_id=user_id, filename=safe_filename, database_type=database_type,
                     table_name=table, cleaned_table=table, rejected_table=report["rejected_table"],
                     total_records=report["total_records"], cleaned_records=report["cleaned_records"],
                     valid_records=report["valid_records"], rejected_records=report["rejected_records"],
                     duplicate_records=report["duplicates_removed"], inserted_records=loaded,
                     execution_time=duration, status=report["execution_status"], error_message=error,
                     result_json=json.dumps(serialized, ensure_ascii=False))
        session.add(row); session.commit()
    except Exception:
        session.rollback(); logger.exception("Could not persist history for run %s", run_id)
        raise
    finally: session.close()
    logger.info("ETL run=%s user=%s db=%s status=%s input=%d inserted=%d rejected=%d duplicates=%d duration=%.4f",
                run_id, user_id, database_type, status, report["total_records"], loaded, report["rejected_records"], report["duplicates_removed"], duration)
    return serialized
