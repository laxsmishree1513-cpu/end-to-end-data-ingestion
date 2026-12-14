
import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation

# STEP 1: Read the employee CSV file
with open("employee.csv", "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    rows = list(reader)
    fieldnames = reader.fieldnames


# STEP 2: Prepare storage
cleaned_rows = []
rejected_rows = []

seen_ids = set()
seen_phones = set()
seen_emails = set()


# STEP 3: Clean and validate each record
for row in rows:

    # Remove unnecessary spaces
    for column in row:
        row[column] = row[column].strip()

    emp_id = row["employee_id"]
    phone = row["phone_number"]

    # Standardize email to lowercase
    row["email"] = row["email"].lower()
    email = row["email"]

    reasons = []

    # 1. Check duplicate employee ID
    if emp_id in seen_ids:
        reasons.append("Duplicate employee ID")
    else:
        seen_ids.add(emp_id)

    # 2. Check mandatory fields
    required_fields = [
        "employee_id", "name", "department",
        "phone_number", "email", "designation",
        "joining_date"
    ]

    for column in required_fields:
        if row[column] == "":
            reasons.append("Missing " + column)

    # 3. Validate age (optional)
    if row["age"] != "":
        try:
            if int(row["age"]) < 0:
                reasons.append("Negative age")
        except ValueError:
            reasons.append("Invalid age")

    # 4. Validate salary (optional)
    if row["salary"] != "":
        try:
            salary_value = Decimal(row["salary"])

            if not salary_value.is_finite():
                reasons.append("Invalid salary")
            elif salary_value < 0:
                reasons.append("Negative salary")

        except InvalidOperation:
            reasons.append("Invalid salary")

    # 5. Validate phone number and check duplicates
    phone_valid = phone.isdigit() and len(phone) == 10

    if phone != "" and not phone_valid:
        reasons.append("Invalid phone number")

    if phone_valid:
        if phone in seen_phones:
            reasons.append("Duplicate phone number")
        else:
            seen_phones.add(phone)

    # 6. Validate email and check duplicates
    email_parts = email.split("@")

    email_valid = (
        email.count("@") == 1
        and " " not in email
        and email_parts[0] != ""
        and "." in email_parts[1]
        and not email_parts[1].startswith(".")
        and not email_parts[1].endswith(".")
    ) if email.count("@") == 1 else False

    if email != "" and not email_valid:
        reasons.append("Invalid email")

    if email_valid:
        if email in seen_emails:
            reasons.append("Duplicate email")
        else:
            seen_emails.add(email)

    # 7. Validate joining date
    if row["joining_date"] != "":
        try:
            datetime.strptime(row["joining_date"], "%Y-%m-%d")
        except ValueError:
            reasons.append("Invalid joining date")

    # 8. Standardize text fields
    row["name"] = row["name"].title()
    row["department"] = row["department"].upper()
    row["designation"] = row["designation"].title()

    # 9. Accept or reject the record
    if reasons:
        row["rejection_reason"] = "; ".join(reasons)
        rejected_rows.append(row)
    else:
        cleaned_rows.append(row)


# STEP 4: Save cleaned records
with open("cleaned_employees.csv", "w", encoding="utf-8", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(cleaned_rows)


# STEP 5: Save rejected records
with open("rejected_employees.csv", "w", encoding="utf-8", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames + ["rejection_reason"]
    )
    writer.writeheader()
    writer.writerows(rejected_rows)


# STEP 6: Display results
print("\nDATA CLEANING COMPLETED")
print("-----------------------")

print("Original records:", len(rows))
print("Cleaned records:", len(cleaned_rows))
print("Rejected records:", len(rejected_rows))


# Display cleaned records in table format
print("\nCLEANED EMPLOYEES")
print("-" * 115)

print(" | ".join(fieldnames))
print("-" * 115)

for row in cleaned_rows:
    print(" | ".join(row[column] for column in fieldnames))

print("-" * 115)


# Display rejected records
print("\nREJECTED EMPLOYEES")
print("-" * 60)

for row in rejected_rows:
    print(
        row["employee_id"],
        "|",
        row["name"],
        "|",
        row["rejection_reason"]
    )

print("-" * 60)
