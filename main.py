import csv

# STEP 1: Read the CSV file
with open("employee.csv", "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    rows = list(reader)

# STEP 2: Initialize counters
missing_age = 0
invalid_age = 0
duplicate_ids = 0
seen_ids = set()

# STEP 3: Check data quality
for row in rows:

    # Check missing and invalid ages
    if row["age"] == "":
        missing_age += 1
    elif int(row["age"]) < 0:
        invalid_age += 1

    # Check duplicate employee IDs
    emp_id = row["employee_id"]

    if emp_id in seen_ids:
        duplicate_ids += 1
    else:
        seen_ids.add(emp_id)

# STEP 4: Check department inconsistencies
departments = set()

for row in rows:
    department = row["department"]
    departments.add(department)

# STEP 5: Display profiling report
report = f"""
SOURCE DATA PROFILING REPORT
============================

Dataset Name: Employee Records Dataset

Total Records: {len(rows)}
Total Columns: {len(reader.fieldnames)}

DATA QUALITY CHECKS
-------------------
Missing Ages: {missing_age}
Invalid Ages: {invalid_age}
Duplicate Employee IDs: {duplicate_ids}

DEPARTMENTS FOUND
-----------------
{departments}
"""

print(report)

# STEP 6: Save profiling report
with open("profiling_report.txt", "w", encoding="utf-8") as file:
    file.write(report)

print("Profiling report saved successfully!")
