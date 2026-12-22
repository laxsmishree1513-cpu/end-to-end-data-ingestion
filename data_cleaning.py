"""Backward-compatible cleansing CLI backed by the reusable ETL module."""
import argparse
from pathlib import Path
from etl_core import process_csv, process_employee_csv, write_csv, write_report

def main() -> int:
    parser = argparse.ArgumentParser(description="Clean and quarantine CSV records.")
    parser.add_argument("--input", default="employee.csv")
    parser.add_argument("--output-dir", default=".")
    parser.add_argument("--profile", choices=("employee", "generic"), default="employee", help="Keep legacy employee validation or use general CSV rules.")
    args = parser.parse_args()
    result = process_employee_csv(args.input) if args.profile == "employee" else process_csv(args.input)
    out = Path(args.output_dir); out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "cleaned_employees.csv", result["columns"], result["cleaned"])
    write_csv(out / "rejected_employees.csv", result["columns"], result["rejected"])
    write_report(out / "data_quality_report.json", {"before": result["profile"], "after": result["after_profile"], "duplicates_removed": result["duplicate_records"], "rejected": len(result["rejected"]), "valid": len(result["cleaned"])})
    print(f"Total: {len(result['records'])} | Valid: {len(result['cleaned'])} | Rejected: {len(result['rejected'])} | Duplicate key violations: {result['duplicate_records']}")
    return 0

if __name__ == "__main__": raise SystemExit(main())
