-- Application metadata schema (mirrors backend/models.py).
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(320) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL
);
CREATE INDEX ix_users_email ON users(email);

CREATE TABLE etl_runs (
    id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    database_type VARCHAR(20) NOT NULL,
    table_name VARCHAR(64) NOT NULL,
    cleaned_table VARCHAR(64) NOT NULL,
    rejected_table VARCHAR(64) NOT NULL,
    total_records INTEGER NOT NULL DEFAULT 0,
    cleaned_records INTEGER NOT NULL DEFAULT 0,
    valid_records INTEGER NOT NULL DEFAULT 0,
    rejected_records INTEGER NOT NULL DEFAULT 0,
    duplicate_records INTEGER NOT NULL DEFAULT 0,
    inserted_records INTEGER NOT NULL DEFAULT 0,
    execution_time FLOAT NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    error_message TEXT,
    result_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX ix_etl_runs_user_id ON etl_runs(user_id);

-- Representative demonstration destination; arbitrary uploads use dynamic tables.
CREATE TABLE employee_ingestion_demo (
    _etl_hash CHAR(64) PRIMARY KEY,
    employee_id VARCHAR(64),
    name VARCHAR(255),
    age INTEGER,
    department VARCHAR(120),
    salary DECIMAL(14, 2),
    phone_number VARCHAR(32),
    email VARCHAR(320),
    joining_date DATE
);
CREATE INDEX ix_employee_demo_email ON employee_ingestion_demo(email);

CREATE TABLE employee_ingestion_demo_rejected (
    _etl_hash CHAR(64) PRIMARY KEY,
    employee_id VARCHAR(64),
    name VARCHAR(255),
    age VARCHAR(64),
    department VARCHAR(120),
    salary VARCHAR(64),
    phone_number VARCHAR(32),
    email VARCHAR(320),
    joining_date VARCHAR(64),
    rejection_reason TEXT NOT NULL
);
