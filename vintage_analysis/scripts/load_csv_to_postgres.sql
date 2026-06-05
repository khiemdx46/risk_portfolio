#!/usr/bin/env sql
-- PostgreSQL Script - Import CSV files to raw schema
-- Cách sử dụng: psql -U postgres -d vintage_db -f scripts/load_csv_to_postgres.sql

-- 1. Create raw schema if not exists
CREATE SCHEMA IF NOT EXISTS raw;

-- 2. Create tables for raw data

-- Create bureau_balance table
CREATE TABLE IF NOT EXISTS raw.bureau_balance (
    sk_id_bureau INTEGER,
    months_balance INTEGER,
    status VARCHAR(1),
    PRIMARY KEY (sk_id_bureau, months_balance)
);

-- Create bureau table
CREATE TABLE IF NOT EXISTS raw.bureau (
    sk_id_bureau INTEGER PRIMARY KEY,
    sk_id_curr INTEGER NOT NULL
);

-- Create application_train table
CREATE TABLE IF NOT EXISTS raw.application_train (
    sk_id_curr INTEGER PRIMARY KEY,
    name_contract_type VARCHAR(50),
    code_gender VARCHAR(1),
    amt_income_total NUMERIC
);

-- 3. Import CSV files using COPY command
-- Lưu ý: Đường dẫn file phải là absolute path hoặc relative to PostgreSQL data directory

-- COPY raw.bureau_balance FROM '/path/to/bureau_balance.csv' WITH (FORMAT csv, HEADER true, DELIMITER ',');
-- COPY raw.bureau FROM '/path/to/bureau.csv' WITH (FORMAT csv, HEADER true, DELIMITER ',');
-- COPY raw.application_train FROM '/path/to/application_train.csv' WITH (FORMAT csv, HEADER true, DELIMITER ',');

-- 4. Verify data was loaded
SELECT 'bureau_balance' as table_name, COUNT(*) as row_count FROM raw.bureau_balance
UNION ALL
SELECT 'bureau', COUNT(*) FROM raw.bureau
UNION ALL
SELECT 'application_train', COUNT(*) FROM raw.application_train;
