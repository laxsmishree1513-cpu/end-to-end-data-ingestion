"""Command-line entry point for profiling, cleansing and database ingestion."""
from __future__ import annotations
import argparse, json, logging, time
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

from database import destination_url, load_rows, safe_identifier
from etl_core import ETLError, process_csv, write_csv, write_report

def main() -> int:
    parser = argparse.ArgumentParser(description="Profile, cleanse and load a CSV file.")
    parser.add_argument("--input", default="employee.csv", help="Input CSV path (default: employee.csv)")
    parser.add_argument("--database", choices=("sqlite", "mysql", "postgresql"), default="sqlite")
    parser.add_argument("--table", help="Destination table name (default: input filename)")
    parser.add_argument("--output-dir", default="data/cli-output")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    start = time.perf_counter()
    output = Path(args.output_dir); output.mkdir(parents=True, exist_ok=True)
    result = {"columns": [], "records": [], "cleaned": [], "rejected": [], "duplicate_records": 0, "profile": {}}
    loaded = {"inserted_records": 0, "existing_records_skipped": 0, "table_name": args.table or ""}
    stages = {"extraction": "not_started", "profiling": "not_started", "validation": "not_started",
              "schema_validation": "not_started", "database_loading": "not_started"}
    try:
        required = [x.strip() for x in os.getenv("ETL_REQUIRED_COLUMNS", "").split(",") if x.strip()]
        stages["extraction"] = "in_progress"
        result = process_csv(args.input, required_columns=required)
        stages.update(extraction="passed", profiling="passed",
                      validation="passed_with_rejections" if result["rejected"] else "passed")
        write_csv(output / "cleaned.csv", result["columns"], result["cleaned"])
        write_csv(output / "rejected.csv", result["columns"], result["rejected"])
        table = safe_identifier(args.table or Path(args.input).stem)
        url = destination_url(args.database)
        stages["schema_validation"] = "in_progress"
        stages["database_loading"] = "in_progress"
        def schema_validated() -> None:
            stages["schema_validation"] = "passed"
        loaded = load_rows(url, table, result["columns"], result["cleaned"], on_schema_validated=schema_validated)
        stages["database_loading"] = "passed"
        status, error = "success", None
    except (ETLError, ValueError) as exc:
        status, error = "failed", str(exc)
        if stages["extraction"] == "in_progress": stages["extraction"] = "failed"
        if stages["schema_validation"] == "in_progress": stages["schema_validation"] = "failed"
        if stages["database_loading"] == "in_progress": stages["database_loading"] = "failed" if stages["schema_validation"] == "passed" else "not_started"
    except Exception as exc:
        logging.exception("CLI ingestion failed")
        status, error = "failed", "Database connection or ingestion failed; see logs for details."
        if stages["extraction"] == "in_progress": stages["extraction"] = "failed"
        if stages["schema_validation"] == "in_progress": stages["schema_validation"] = "failed"
        if stages["database_loading"] == "in_progress": stages["database_loading"] = "failed" if stages["schema_validation"] == "passed" else "not_started"
    duration = round(time.perf_counter() - start, 4)
    report = {"input_filename": Path(args.input).name, "total_records": len(result["records"]),
              "records_loaded": loaded["inserted_records"], "rejected_records": len(result["rejected"]),
              "duplicates_removed": result["duplicate_records"], "existing_records_skipped": loaded["existing_records_skipped"],
              "selected_database": args.database, "execution_status": status, "execution_duration": duration,
              "rejection_reasons": result.get("report", {}).get("rejection_reasons", {}), "table_name": loaded["table_name"],
              "stages": stages, "error": error}
    input_cells = len(result["records"]) * len(result.get("columns", []))
    output_cells = len(result["cleaned"]) * len(result.get("columns", []))
    missing_before = result.get("missing_before", 0); missing_after = result.get("missing_after", 0)
    before = round(100 * (input_cells - missing_before) / input_cells, 2) if input_cells else 0
    after = round(100 * (output_cells - missing_after) / output_cells, 2) if output_cells else 0
    report["data_quality_metrics"] = {"missing_values_before": missing_before, "missing_values_after": missing_after,
                                      "completeness_before_percent": before, "completeness_after_percent": after,
                                      "completeness_improvement_percentage_points": round(after - before, 2)}
    write_report(output / "ingestion_summary.json", report)
    if result.get("columns"):
        write_report(output / "source_profile.json", result["profile"])
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if status == "success" else 1

if __name__ == "__main__":
    raise SystemExit(main())
