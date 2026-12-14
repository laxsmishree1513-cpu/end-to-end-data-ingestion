
# Dataset Documentation

## 1. Dataset Name
Employee Records Dataset

## 2. Dataset Description
This dataset contains sample employee information.
It is used to understand CSV data ingestion and
identify data quality issues.

## 3. Column Information

| Column Name | Data Type | Description |

| employee_id | Integer | Unique employee ID |
| name | String | Employee name |
| age | Integer | Employee age |
| department | String | Employee department |
| salary | Integer | Employee salary |

## 4. Dataset Details
- Total Records: 6
- Total Columns: 5
- File Format: CSV
- Delimiter: Comma
- Encoding: UTF-8

## 5. Data Quality Observations
- Missing age values were found.
- Negative age values were found.
- Duplicate employee IDs were found.
- Inconsistent department values were found,
  such as HR and hr.

## 6. Conclusion
The dataset was inspected using Python.
Several data quality issues were identified
before proceeding to data cleansing.
