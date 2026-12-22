# Data cleansing and normalization rules

The rules below are shared by CLI and web API. They are intentionally conservative for arbitrary CSVs.

1. **Parsing:** accept CSV only, decode UTF-8 with or without BOM, sniff comma/semicolon/tab/pipe delimiters, reject empty content, duplicate/blank headers, extra fields, unsupported encoding, and files over 25 MiB.
2. **Whitespace and null markers:** trim cell edges. Empty strings and case-insensitive `null`, `none`, `n/a`, and `na` become blank. Blank values are preserved; no default is guessed.
3. **Duplicate rows:** remove repeated complete rows after trimming and null normalization. Database fingerprints are computed after field normalization. Repeated destination fingerprints are skipped by a synthetic primary key.
4. **Email:** columns containing `email` are lowercased. Non-empty values must match a conservative `local@domain.tld` shape or the row is quarantined.
5. **Dates/timestamps:** columns containing `date`, `datetime`, or `timestamp` accept ISO date, `YYYY/MM/DD`, `MM/DD/YYYY`, `DD/MM/YYYY`, and the supported ISO-like second-resolution timestamp forms. Accepted values serialize to ISO format. Invalid non-empty values quarantine the row. Ambiguous day/month values follow the listed format order and therefore should be provided in ISO format where ambiguity matters.
6. **Numeric data:** strongly numeric inferred columns and columns named for common measures (`age`, `salary`, `amount`, `price`, `quantity`, `count`, `score`, `total`) are checked. Commas are removed as thousands separators and finite decimals are normalized. Invalid/non-finite values quarantine the row. Identifiers, codes, phone, postal and ZIP fields remain text to preserve leading zeroes.
7. **Categorical text:** low-cardinality values that differ only by case are mapped to the most common original spelling. Other text values are preserved after whitespace trimming.
8. **Mandatory columns:** a dataset-specific contract can be declared with `ETL_REQUIRED_COLUMNS` (comma-separated). Without one, no arbitrary column is assumed mandatory.
9. **Quarantine:** all failed row validations are stored in rejected CSV and a user-isolated rejected destination table with `rejection_reason`. They are not inserted into the clean table.

The engine does not infer a primary key from arbitrary business data, update prior records, or fill missing values. Numeric inference and date interpretation can still need explicit per-dataset contracts for ambiguous source formats.
