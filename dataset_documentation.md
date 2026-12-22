# Demo dataset documentation

The repository contains small synthetic employee samples for demonstrating CSV handling. They are not production or personal data.

## `employee.csv` — detailed employee sample

- 13 data rows, 10 columns, comma-delimited UTF-8 CSV.
- Columns: `employee_id`, `name`, `age`, `department`, `salary`, `phone_number`, `email`, `address`, `designation`, `joining_date`.
- Includes missing optional values, negative or non-numeric values, a duplicate employee ID, repeated phone values, a missing name/department, and an invalid date.
- The generic ETL profile and `main.py` use this file by default. The legacy employee cleaner additionally applies explicit employee-specific rules and preserves its existing result (4 clean, 9 rejected).

## `employees.csv` — compact employee sample

- 6 data rows, 5 columns: employee ID, name, age, department, salary.
- Includes a missing age, a negative age, repeated employee ID, and a case-only department inconsistency (`HR` / `hr`).

## `employee_semicolon.csv` — delimiter sample

- Small semicolon-delimited file used by `sniffer.py` to demonstrate delimiter detection.

See [actual detailed source profile](docs/data_profiling_report.md) for the 13-row sample. Dataset-specific business rules are opt-in and documented in [data cleansing rules](docs/data_cleansing_rules.md).
