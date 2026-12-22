import csv
from pathlib import Path
import pytest
from etl_core import ETLError, process_csv, process_employee_csv

def write(path: Path, text: str):
    path.write_text(text, encoding="utf-8-sig")
    return path

def test_valid_csv_profile_and_cleanse(tmp_path):
    path = write(tmp_path / "people.csv", "id,email,amount,joining_date,department\n001, ALICE@EXAMPLE.COM ,1,2024/01/04, hr \n002,bob@example.com,2,2024-02-05,HR\n")
    out = process_csv(path)
    assert out["profile"]["total_records"] == 2
    assert out["cleaned"][0]["id"] == "001"
    assert out["cleaned"][0]["email"] == "alice@example.com"
    assert out["cleaned"][0]["joining_date"] == "2024-01-04"
    assert out["cleaned"][0]["department"].casefold() == "hr"
    assert out["cleaned"][1]["department"] == out["cleaned"][0]["department"]

def test_empty_csv_and_missing_required_columns(tmp_path):
    empty = tmp_path / "empty.csv"; empty.write_bytes(b"")
    with pytest.raises(ETLError, match="empty"):
        process_csv(empty)
    path = write(tmp_path / "missing.csv", "name,amount\nAlice,2\n")
    with pytest.raises(ETLError, match="employee_id"):
        process_csv(path, required_columns=["employee_id"])

def test_duplicate_missing_date_and_numeric_quarantine(tmp_path):
    path = write(tmp_path / "quality.csv", "id,email,amount,joining_date\n1,a@example.com,10,2024-01-01\n1,a@example.com,10,2024-01-01\n2,b@example.com,nope,31/31/2024\n3,,20,2024-02-01\n")
    result = process_csv(path)
    assert result["duplicate_records"] == 1
    assert len(result["rejected"]) == 1
    assert "Invalid numeric value in amount" in result["rejected"][0]["rejection_reason"]
    assert "Invalid date format in joining_date" in result["rejected"][0]["rejection_reason"]
    assert result["missing_before"] == 1
    assert result["missing_after"] == 1  # optional values are retained, not guessed

def test_delimiter_and_bom(tmp_path):
    path = write(tmp_path / "semi.csv", "name;department\nAda;IT\nLin;hr\n")
    result = process_csv(path)
    assert result["delimiter"] == ";"
    assert result["columns"] == ["name", "department"]

@pytest.mark.parametrize("delimiter", ["\t", "|"])
def test_tab_pipe_delimiters_and_trimmed_headers(tmp_path, delimiter):
    path = write(tmp_path / "delimited.csv", f" name {delimiter}amount\n Ada {delimiter}2\n")
    result = process_csv(path)
    assert result["delimiter"] == delimiter
    assert result["columns"] == ["name", "amount"]
    assert result["cleaned"][0] == {"name": "Ada", "amount": "2"}

def test_unicode_quoted_multiline_and_normalized_duplicate_rows(tmp_path):
    path = write(tmp_path / "unicode.csv", 'name,note\n"Zoë","line one, with comma\nand line two"\n" Ada ",hello\nAda,hello\n')
    result = process_csv(path)
    assert result["cleaned"][0]["name"] == "Zoë"
    assert result["cleaned"][0]["note"].replace("\r\n", "\n") == "line one, with comma\nand line two"
    assert result["duplicate_records"] == 1

def test_malformed_csv_extra_field_is_rejected(tmp_path):
    path = write(tmp_path / "malformed.csv", "id,value\n1,ok,extra\n")
    with pytest.raises(ETLError, match="more fields"):
        process_csv(path)

def test_ambiguous_slash_date_is_month_first_and_iso_date_is_supported(tmp_path):
    path = write(tmp_path / "dates.csv", "event_date\n03/04/2024\n2024-12-31\n")
    result = process_csv(path)
    assert [row["event_date"] for row in result["cleaned"]] == ["2024-03-04", "2024-12-31"]

def test_invalid_format_and_large_file_limit(tmp_path):
    txt = tmp_path / "wrong.txt"; txt.write_text("a,b\n1,2", encoding="utf-8")
    with pytest.raises(ETLError, match="Only CSV"):
        process_csv(txt)
    huge = tmp_path / "huge.csv"; huge.write_bytes(b"x" * (25 * 1024 * 1024 + 1))
    with pytest.raises(ETLError, match="25 MB"):
        process_csv(huge)

def test_large_csv_within_limit(tmp_path):
    path = tmp_path / "large.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f); writer.writerow(["record_id", "amount"])
        writer.writerows((i, i * 2) for i in range(5000))
    result = process_csv(path)
    assert result["profile"]["total_records"] == 5000
    assert len(result["cleaned"]) == 5000

def test_existing_employee_cleaning_profile_is_preserved():
    result = process_employee_csv(Path(__file__).resolve().parents[1] / "employee.csv")
    assert len(result["records"]) == 13
    assert len(result["cleaned"]) == 4
    assert len(result["rejected"]) == 9
    assert any("Duplicate phone number" in row["rejection_reason"] for row in result["rejected"])
