"""Reusable CSV profiling, normalization, validation and report generation."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
import pandas as pd

MAX_FILE_BYTES = 25 * 1024 * 1024
NULL_WORDS = {"", "null", "none", "n/a", "na"}
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class ETLError(ValueError):
    """Input or processing error safe to show to a user."""


def _read_csv(path: str | Path) -> tuple[list[str], list[dict[str, str]], str]:
    path = Path(path)
    if path.suffix.lower() != ".csv":
        raise ETLError("Only CSV files are supported.")
    if not path.is_file():
        raise ETLError("CSV file was not found.")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ETLError("CSV exceeds the 25 MB upload limit.")
    if path.stat().st_size == 0:
        raise ETLError("CSV file is empty.")
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            sample = stream.read(8192)
            if not sample.strip():
                raise ETLError("CSV file has no content.")
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                dialect = csv.excel
            stream.seek(0)
            reader = csv.DictReader(stream, dialect=dialect)
            raw_columns = [str(c) for c in (reader.fieldnames or [])]
            columns = [c.strip() for c in raw_columns]
            if not columns or any(not c for c in columns):
                raise ETLError("CSV must contain a header row with non-empty column names.")
            if len(set(columns)) != len(columns):
                raise ETLError("CSV column names must be unique.")
            records: list[dict[str, str]] = []
            for line, row in enumerate(reader, start=2):
                if None in row:
                    raise ETLError(f"Row {line} has more fields than the CSV header.")
                records.append({column: (row.get(raw) or "") for raw, column in zip(raw_columns, columns)})
            return columns, records, dialect.delimiter
    except UnicodeDecodeError as exc:
        raise ETLError("CSV encoding is unsupported; save the file as UTF-8.") from exc
    except csv.Error as exc:
        raise ETLError("CSV content could not be parsed.") from exc


def _missing(value: str) -> bool:
    return value.strip().casefold() in NULL_WORDS


def _kind(values: list[str]) -> str:
    present = [v for v in values if not _missing(v)]
    if not present:
        return "unknown"
    if all(v.casefold() in {"true", "false", "yes", "no"} for v in present):
        return "boolean"
    numeric = []
    for value in present:
        try:
            Decimal(value.replace(",", "")); numeric.append(value)
        except InvalidOperation:
            continue
    if len(numeric) / len(present) >= 0.8:
        return "integer" if all(re.fullmatch(r"[+-]?\d+", v.replace(",", "")) for v in numeric) else "number"
    if sum(_parse_date(v) is not None for v in present) / len(present) >= 0.8:
        return "date/time"
    return "text"


def _parse_date(value: str) -> date | datetime | None:
    candidate = value.strip()
    # Skip expensive strptime attempts for ordinary text. Keep format order
    # deterministic (month-first for ambiguous slash dates, as before).
    if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", candidate):
        formats = ("%Y-%m-%d",)
    elif re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", candidate):
        formats = ("%Y/%m/%d",)
    elif re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", candidate):
        formats = ("%m/%d/%Y", "%d/%m/%Y")
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", candidate):
        formats = ("%Y-%m-%d %H:%M:%S",)
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:?\d{2})?", candidate):
        formats = ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S")
    else:
        return None
    for fmt in formats:
        try:
            return datetime.strptime(candidate, fmt) if "%H" in fmt or "%T" in fmt else datetime.strptime(candidate, fmt).date()
        except ValueError:
            continue
    return None


def profile_records(columns: list[str], records: list[dict[str, str]]) -> dict[str, Any]:
    duplicate_count = len(records) - len({tuple((r.get(c) or "").strip() for c in columns) for r in records})
    column_profiles = []
    quality_issues = []
    for column in columns:
        values = [(r.get(column) or "").strip() for r in records]
        missing = sum(_missing(v) for v in values)
        unique = len({v.casefold() for v in values if not _missing(v)})
        kind = _kind(values)
        item: dict[str, Any] = {
            "name": column, "inferred_type": kind, "missing_count": missing,
            "missing_percent": round(100 * missing / len(values), 2) if values else 0,
            "unique_count": unique,
            "duplicate_value_count": max(0, len(values) - missing - unique),
        }
        if kind in {"integer", "number"}:
            nums = []
            for value in values:
                if _missing(value): continue
                try:
                    number = Decimal(value.replace(",", ""))
                    if number.is_finite(): nums.append(float(number))
                except InvalidOperation:
                    continue
            if nums:
                numeric = pd.Series(nums, dtype="float64")
                item["statistics"] = {"min": float(numeric.min()), "max": float(numeric.max()), "mean": round(float(numeric.mean()), 4)}
        column_profiles.append(item)
        if missing:
            quality_issues.append(f"{column}: {missing} missing value(s)")
        if item["duplicate_value_count"] and re.search(r"id|email|phone", column.casefold()):
            quality_issues.append(f"{column}: {item['duplicate_value_count']} duplicate value(s)")
    if duplicate_count:
        quality_issues.append(f"{duplicate_count} duplicate record(s)")
    return {"total_records": len(records), "total_columns": len(columns), "columns": column_profiles,
            "duplicate_records": duplicate_count, "quality_issues": quality_issues}


def process_csv(path: str | Path, required_columns: list[str] | None = None) -> dict[str, Any]:
    columns, original, delimiter = _read_csv(path)
    missing_columns = [c for c in (required_columns or []) if c not in columns]
    if missing_columns:
        raise ETLError("Missing mandatory columns: " + ", ".join(missing_columns))
    before = profile_records(columns, original)
    cleaned: list[dict[str, str]] = []
    rejected: list[dict[str, str]] = []
    seen: set[str] = set()
    unique_rows: list[dict[str, str]] = []
    removed_duplicates = 0

    # Exact normalized duplicate detection is dataset agnostic.
    for source in original:
        row = {c: (source.get(c) or "").strip() for c in columns}
        row = {c: ("" if _missing(v) else v) for c, v in row.items()}
        fingerprint = hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if fingerprint in seen:
            removed_duplicates += 1
            continue
        seen.add(fingerprint)
        unique_rows.append(row)

    identifier_columns = {c for c in columns if re.search(r"phone|postal|zipcode|(^|_)(zip|code|id)($|_)", c.casefold())}
    numeric_columns = {c for c in columns if c not in identifier_columns and _kind([r[c] for r in unique_rows]) in {"integer", "number"}}
    numeric_columns.update(c for c in columns if c not in identifier_columns and re.search(r"age|salary|amount|price|quantity|count|score|numeric|number|total", c.casefold()))
    date_columns = {c for c in columns if re.search(r"date|timestamp|datetime", c.casefold())}
    email_columns = {c for c in columns if "email" in c.casefold()}
    categories: dict[str, dict[str, str]] = {}
    for col in columns:
        values = [r[col] for r in unique_rows if r[col]]
        if values and _kind(values) == "text" and len({v.casefold() for v in values}) <= max(12, len(values) // 3):
            counts = Counter(values)
            # Use the most frequent original spelling within each case-insensitive category.
            by_key: dict[str, Counter[str]] = {}
            for value in values:
                by_key.setdefault(value.casefold(), Counter())[value] += 1
            categories[col] = {key: counter.most_common(1)[0][0] for key, counter in by_key.items()}

    for row in unique_rows:
        reasons: list[str] = []
        for col in columns:
            value = row[col]
            if value and col in numeric_columns:
                try:
                    number = Decimal(value.replace(",", ""))
                    if not number.is_finite(): raise InvalidOperation
                    row[col] = format(number.normalize(), "f")
                except InvalidOperation:
                    reasons.append(f"Invalid numeric value in {col}")
            if value and col in date_columns:
                parsed = _parse_date(value)
                if parsed is None:
                    reasons.append(f"Invalid date format in {col}")
                else:
                    row[col] = parsed.isoformat()
            if value and col in email_columns:
                row[col] = value.casefold()
                if not EMAIL_RE.fullmatch(row[col]): reasons.append(f"Invalid email in {col}")
            elif value and col in categories:
                row[col] = categories[col].get(value.casefold(), value)
        if reasons:
            rejected.append({**row, "rejection_reason": "; ".join(reasons)})
        else:
            cleaned.append(row)

    after = profile_records(columns, cleaned)
    return {"columns": columns, "records": original, "cleaned": cleaned, "rejected": rejected,
            "delimiter": delimiter, "profile": before, "after_profile": after,
            "duplicate_records": removed_duplicates,
            "missing_before": sum(c["missing_count"] for c in before["columns"]),
            "missing_after": sum(c["missing_count"] for c in after["columns"]),
            "report": {"input_filename": Path(path).name, "total_records": len(original),
                       "records_loaded": 0, "rejected_records": len(rejected),
                       "duplicates_removed": removed_duplicates, "existing_records_skipped": 0,
                       "selected_database": None, "execution_status": "profiled",
                       "execution_duration": 0.0, "rejection_reasons": dict(Counter(
                           reason for row in rejected for reason in row["rejection_reason"].split("; ")
                       ))}}


def process_employee_csv(path: str | Path) -> dict[str, Any]:
    """Compatibility profile for the repository's existing employee cleaner.

    This is deliberately opt-in through data_cleaning.py; arbitrary API uploads
    continue to use the dataset-agnostic rules in process_csv().
    """
    columns, original, delimiter = _read_csv(path)
    required = ["employee_id", "name", "department", "phone_number", "email", "designation", "joining_date"]
    missing = [c for c in required if c not in columns]
    if missing: raise ETLError("Employee profile requires columns: " + ", ".join(missing))
    before = profile_records(columns, original)
    cleaned: list[dict[str, str]] = []; rejected: list[dict[str, str]] = []
    seen_ids: set[str] = set(); seen_phones: set[str] = set(); seen_emails: set[str] = set()
    duplicate_ids = duplicate_phones = duplicate_emails = 0
    for source in original:
        row = {c: (source.get(c) or "").strip() for c in columns}
        row = {c: ("" if _missing(v) else v) for c, v in row.items()}
        row["email"] = row["email"].casefold()
        reasons: list[str] = []
        employee_id = row["employee_id"]
        if employee_id in seen_ids:
            duplicate_ids += 1; reasons.append("Duplicate employee ID")
        else: seen_ids.add(employee_id)
        for column in required:
            if not row[column]: reasons.append(f"Missing {column}")
        if row.get("age"):
            try:
                age = int(row["age"])
                if age < 0: reasons.append("Negative age")
                else: row["age"] = str(age)
            except ValueError: reasons.append("Invalid age")
        if row.get("salary"):
            try:
                amount = Decimal(row["salary"])
                if not amount.is_finite(): reasons.append("Invalid salary")
                elif amount < 0: reasons.append("Negative salary")
                else: row["salary"] = format(amount.normalize(), "f")
            except InvalidOperation: reasons.append("Invalid salary")
        phone = row["phone_number"]
        phone_valid = phone.isdigit() and len(phone) == 10
        if phone and not phone_valid: reasons.append("Invalid phone number")
        if phone_valid:
            if phone in seen_phones: duplicate_phones += 1; reasons.append("Duplicate phone number")
            else: seen_phones.add(phone)
        email = row["email"]
        if email and not EMAIL_RE.fullmatch(email): reasons.append("Invalid email")
        elif email:
            if email in seen_emails: duplicate_emails += 1; reasons.append("Duplicate email")
            else: seen_emails.add(email)
        if row["joining_date"]:
            try: row["joining_date"] = datetime.strptime(row["joining_date"], "%Y-%m-%d").date().isoformat()
            except ValueError: reasons.append("Invalid joining date")
        row["name"] = row["name"].title(); row["department"] = row["department"].upper(); row["designation"] = row["designation"].title()
        if reasons: rejected.append({**row, "rejection_reason": "; ".join(reasons)})
        else: cleaned.append(row)
    after = profile_records(columns, cleaned)
    reason_counts = Counter(reason for row in rejected for reason in row["rejection_reason"].split("; "))
    return {"columns": columns, "records": original, "cleaned": cleaned, "rejected": rejected, "delimiter": delimiter,
            "profile": before, "after_profile": after, "duplicate_records": duplicate_ids + duplicate_phones + duplicate_emails,
            "duplicate_ids": duplicate_ids, "duplicate_phones": duplicate_phones, "duplicate_emails": duplicate_emails,
            "missing_before": sum(c["missing_count"] for c in before["columns"]),
            "missing_after": sum(c["missing_count"] for c in after["columns"]),
            "report": {"input_filename": Path(path).name, "total_records": len(original), "records_loaded": 0,
                       "rejected_records": len(rejected), "duplicates_removed": 0, "existing_records_skipped": 0,
                       "selected_database": None, "execution_status": "profiled", "execution_duration": 0.0,
                       "rejection_reasons": dict(reason_counts)}}


def write_csv(path: str | Path, columns: list[str], rows: list[dict[str, Any]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    output_columns = columns + (["rejection_reason"] if rows and "rejection_reason" in rows[0] else [])
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=output_columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: str | Path, report: dict[str, Any]) -> None:
    Path(path).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
