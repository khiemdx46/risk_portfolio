# 📖 Hướng dẫn Chi Tiết - Setup & Chạy Vintage Analysis Project

## ✅ PostgreSQL Configuration

Tôi đã tạo các file config với thông tin của bạn:
- ✓ `scripts/config.yaml` (cho Python import script)
- ✓ `profiles.yml` (cho dbt)
- ✓ `.env` (environment variables)

**Thông tin kết nối:**
```
Host:     localhost
Port:     5432
Database: postgres
User:     postgres
Pass:     khiemdx
```

---

## 🚀 Step-by-Step Hướng dẫn

### ✅ Bước 1: Cài đặt Python Dependencies

Mở Terminal (CMD hoặc PowerShell) và chạy:

```bash
cd d:\Doc\risk_portfolio\vintage_analysis

pip install -r requirements.txt
```

**Output mong đợi:**
```
Successfully installed pandas sqlalchemy psycopg2-binary pyyaml dbt-postgres
```

**Các package được cài:**
- `pandas` - Đọc CSV files
- `sqlalchemy` - Kết nối database
- `psycopg2-binary` - PostgreSQL driver
- `pyyaml` - Đọc config files
- `dbt-postgres` - dbt adapter cho PostgreSQL

---

### ✅ Bước 2: Kiểm tra kết nối PostgreSQL

Chạy lệnh để test connection:

```bash
python -c "from sqlalchemy import create_engine, text; engine = create_engine('postgresql://postgres:khiemdx@localhost:5432/postgres'); conn = engine.connect(); result = conn.execute(text('SELECT version()')); print('✓ Kết nối thành công!'); print(result.fetchone()[0][:50])"
```

**Hoặc chạy script setup:**

```bash
python scripts/setup.py
```

---

### ✅ Bước 3: Download CSV Files từ Kaggle

1. Vào trang: https://www.kaggle.com/c/home-credit-default-risk/data
2. Login vào Kaggle (tạo account nếu chưa có)
3. Download 3 file này:
   - `bureau_balance.csv` (27 MB)
   - `bureau.csv` (3 MB)
   - `application_train.csv` (100 MB)
4. Giải nén và đặt vào thư mục: `data/raw/`

**Kiểm tra:**
```bash
ls data/raw/
# Hoặc trên Windows:
dir data\raw\
```

**Output mong đợi:**
```
data/raw/
├── README.md
├── bureau_balance.csv
├── bureau.csv
└── application_train.csv
```

---

### ✅ Bước 4: Import CSV vào PostgreSQL

**Option 1: Python Script (Recommended)**

```bash
python scripts/load_csv_to_postgres.py --config scripts/config.yaml
```

**Output mong đợi:**
```
INFO - Connecting to PostgreSQL: postgresql://postgres:khiemdx@localhost:5432/postgres
INFO - ✓ Successfully connected to PostgreSQL
INFO - Creating schema 'raw'...
INFO - Schema 'raw' created successfully.
============================================================
INFO - Found 3 CSV file(s)
INFO - Reading CSV file: data/raw/bureau_balance.csv
INFO - Shape: 27299446 rows × 3 columns
✓ Successfully loaded 27299446 rows to raw.bureau_balance
---------
INFO - Reading CSV file: data/raw/bureau.csv
INFO - Shape: 1589604 rows × 2 columns
✓ Successfully loaded 1589604 rows to raw.bureau
---------
INFO - Reading CSV file: data/raw/application_train.csv
INFO - Shape: 307511 rows × 122 columns
✓ Successfully loaded 307511 rows to raw.application_train
============================================================
INFO - Summary: 3 successful, 0 failed
✓ All CSV files loaded successfully!
```

**Option 2: Sử dụng Makefile**

```bash
make load-csv
```

**Option 3: SQL Script (Manual)**

```bash
psql -U postgres -d postgres -f scripts/load_csv_to_postgres.sql
```

---

### ✅ Bước 5: Verify dữ liệu đã load

Chạy trong PostgreSQL:

```sql
-- Connect
psql -U postgres -d postgres

-- Check data
SELECT 'bureau_balance' as table_name, COUNT(*) as row_count 
FROM raw.bureau_balance
UNION ALL
SELECT 'bureau', COUNT(*) FROM raw.bureau
UNION ALL
SELECT 'application_train', COUNT(*) FROM raw.application_train;

-- Output mong đợi:
--    table_name    | row_count
-- -----------------+-----------
--  bureau_balance  | 27299446
--  bureau          | 1589604
--  application_train | 307511
```

---

### ✅ Bước 6: Setup dbt

Chạy dbt debug để verify setup:

```bash
dbt debug
```

**Output mong đợi:**
```
dbt version: 1.5.x
Python version: 3.x.x
psycopg2 version: 2.9.x
Using profiles.yml at: d:\Doc\risk_portfolio\vintage_analysis\profiles.yml

Connection test: [OK connection ok]
```

---

### ✅ Bước 7: Chạy dbt Transformation

**Chạy toàn bộ pipeline:**

```bash
dbt run
```

**Output mong đợi:**
```
Running with dbt=1.5.x
Found 8 models, 1 test, 0 sources, 0 macros

Compiling...
Parsed 8 models, 1 test, 0 sources, 0 macros in 0.45s

Running 1 of 8 | Creating view model staging.stg_bureau_balance ...
Running 2 of 8 | Creating view model staging.stg_bureau ...
Running 3 of 8 | Creating view model staging.stg_application_train ...
Running 4 of 8 | Creating view model intermediate.int_loan_base ...
Running 5 of 8 | Creating view model intermediate.int_loan_with_cohort ...
Running 6 of 8 | Creating view model intermediate.int_bad_flag ...
Running 7 of 8 | Creating table model marts.fct_vintage_mob ...
Running 8 of 8 | Creating table model marts.fct_vintage_cohort_matrix ...

DONE
```

**Hoặc chạy từng layer:**

```bash
# Staging layer
dbt run --select staging

# Intermediate layer
dbt run --select intermediate

# Marts layer
dbt run --select marts
```

---

### ✅ Bước 8: Chạy Tests

```bash
dbt test
```

**Output mong đợi:**
```
Running with dbt=1.5.x
Found 8 models, 1 test, 0 sources, 0 macros

Compiling...
Parsed 8 models, 1 test, 0 sources, 0 macros

Running test assert_rate_between_0_and_1 ...
✓ passed

DONE
```

---

### ✅ Bước 9: Query Kết Quả

Kết nối vào PostgreSQL và query:

```bash
psql -U postgres -d postgres
```

```sql
-- Query bảng vintage analysis matrix
SELECT * FROM marts.fct_vintage_cohort_matrix
LIMIT 10;

-- Output mong đợi:
-- open_month | mob | total_loans | new_bad_count | cumulative_bad_count | cumulative_default_rate
-- -----------+-----+-------------+---------------+----------------------+-----------------------------
--         -60 |   0 |        1234 |             5 |                    5 | 0.0040518...
--         -60 |   1 |        1234 |             8 |                   13 | 0.0105343...
--         -60 |   2 |        1234 |            12 |                   25 | 0.0202589...
```

---

## 📋 Tóm tắt các câu lệnh

### Nhanh nhất (4 commands)
```bash
# 1. Install
pip install -r requirements.txt

# 2. Import CSV
python scripts/load_csv_to_postgres.py --config scripts/config.yaml

# 3. Run dbt
dbt run

# 4. Query result
psql -U postgres -d postgres -c "SELECT * FROM marts.fct_vintage_cohort_matrix LIMIT 5;"
```

### Sử dụng Makefile
```bash
make install          # Install dependencies
make test-postgres    # Test connection
make load-csv         # Import CSV
make dbt-run          # Run dbt
```

---

## 🛠️ Troubleshooting

### Problem: "can't connect to database"
```bash
# Test connection trước
psql -U postgres -h localhost -d postgres
# Enter password: khiemdx

# If success, thì try Python:
python -c "from sqlalchemy import create_engine; engine = create_engine('postgresql://postgres:khiemdx@localhost:5432/postgres'); print(engine.connect())"
```

### Problem: "No CSV files found"
```bash
# Check xem có files ko
dir data\raw\

# CSV files phải có tên:
# - bureau_balance.csv
# - bureau.csv
# - application_train.csv
```

### Problem: "ModuleNotFoundError: No module named 'pandas'"
```bash
# Re-install dependencies
pip install --upgrade -r requirements.txt
```

### Problem: "dbt: command not found"
```bash
# dbt not installed, reinstall:
pip install dbt-postgres
```

### Problem: "CSV import rất chậm"
```bash
# Tăng chunk size
python scripts/load_csv_to_postgres.py --config scripts/config.yaml --chunksize 50000
```

---

## 📊 Expected Output Summary

Sau khi hoàn tất 9 bước trên:

**Raw Data (PostgreSQL schema: raw)**
```
raw.bureau_balance      : 27,299,446 rows
raw.bureau              : 1,589,604 rows
raw.application_train   : 307,511 rows
```

**Transformed Data (PostgreSQL schema: marts)**
```
marts.fct_vintage_cohort_matrix : Output bảng Vintage Analysis
```

**Bảng output chứa:**
- `open_month` : Cohort (tháng mở khoản vay)
- `mob` : Months on Books (tuổi khoản vay)
- `total_loans` : Tổng số khoản vay
- `new_bad_count` : Khoản mới phát sinh xấu
- `cumulative_bad_count` : Tổng khoản xấu lũy kế
- `cumulative_default_rate` : Tỷ lệ nợ xấu lũy kế (0-1)

---

## 🎯 Next Steps

Sau khi query kết quả thành công:

1. **Visualize** → Power BI, Tableau, Looker
2. **Export** → CSV, Excel
3. **Analyze** → Cohort trends, default patterns
4. **Modify** → Adjust dbt models nếu cần

---

## 📞 Support

Nếu có lỗi, check:
1. PostgreSQL đang chạy? → `psql --version`
2. Credentials đúng? → Kiểm tra `scripts/config.yaml`
3. CSV files có trong `data/raw/`?
4. Python dependencies cài đủ? → `pip list | grep pandas`

---

**Bạn đã sẵn sàng! Hãy bắt đầu với Bước 1 😊**
