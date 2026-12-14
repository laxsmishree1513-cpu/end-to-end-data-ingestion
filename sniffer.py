import csv

with open("employee_semicolon.csv", "r", encoding="utf-8-sig", newline="") as file:

    sample = file.read(1024)

    sniffer = csv.Sniffer()
    dialect = sniffer.sniff(sample)

    print("Detected delimiter:", dialect.delimiter)

    file.seek(0)

    reader = csv.DictReader(file, dialect=dialect)

    for row in reader:
        print(row["name"], row["department"])