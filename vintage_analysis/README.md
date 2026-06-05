# DBT Project: Vintage Analysis (Home Credit Default Risk)

Xây dựng pipeline Vintage Analysis bằng dbt, chuyển đổi từ bộ dữ liệu thô **Home Credit Default Risk** (Kaggle) thành bảng Cohort Matrix thể hiện **Cumulative Default Rate theo từng MOB (Months on Books)**.

## Cấu trúc Project

```
vintage_analysis/
├── dbt_project.yml              # Cấu hình chính dbt
├── profiles.yml                 # Cấu hình kết nối database (không commit key)
├── requirements.txt             # Python dependencies
├── README.md
├── data/
│   └── raw/                     # Raw CSV files từ Kaggle
│       ├── README.md
│       ├── bureau_balance.csv
│       ├── bureau.csv
│       └── application_train.csv
├── scripts/
│   ├── load_csv_to_postgres.py  # Script import CSV → PostgreSQL
│   └── config.example.yaml      # Config template
├── models/
│   ├── staging/
│   │   ├── _sources.yml
│   │   ├── stg_bureau_balance.sql
│   │   ├── stg_bureau.sql
│   │   └── stg_application_train.sql
│   ├── intermediate/
│   │   ├── int_loan_base.sql
│   │   ├── int_loan_with_cohort.sql
│   │   └── int_bad_flag.sql
│   └── marts/
│       ├── fct_vintage_mob.sql
│       ├── fct_vintage_cohort_matrix.sql
│       └── schema.yml
├── tests/
│   └── generic/
│       └── assert_rate_between_0_and_1.sql
└── macros/
    └── generate_cohort_label.sql
```

## Yêu cầu đầu vào

Ba bảng raw đầu vào từ Kaggle dataset, sẽ được import vào schema `raw`:

1. **bureau_balance.csv** - Lịch sử trạng thái hàng tháng của các khoản vay CIC
2. **bureau.csv** - Thông tin tĩnh của khoản vay, cầu nối sang khách hàng nội bộ
3. **application_train.csv** - Hồ sơ khách hàng tại thời điểm nộp đơn

## Workflow tổng thể

```
CSV Files (data/raw/)
    ↓
    [load_csv_to_postgres.py]
    ↓
PostgreSQL (schema: raw)
    ↓
    [dbt run - Transform]
    ↓
Staging Layer (schema: staging - views)
    ↓
Intermediate Layer (schema: intermediate - views)
    ↓
Marts Layer (schema: marts - tables)
    ↓
fct_vintage_cohort_matrix (Output)
```

## Cách chạy - Step by Step

### 1️⃣ Chuẩn bị môi trường

```bash
# Install Python dependencies
pip install -r requirements.txt

# Setup PostgreSQL (nếu chưa có)
# Tạo database mới, ví dụ: vintage_db
```

### 2️⃣ Cấu hình database connection

```bash
# Copy template config
cp scripts/config.example.yaml scripts/config.yaml

# Sửa scripts/config.yaml với thông tin PostgreSQL của bạn
# postgres_url: "postgresql://user:password@localhost:5432/vintage_db"
```

Hoặc tạo `profiles.yml` cho dbt:
```bash
cp profiles.yml.template profiles.yml
# Sửa profiles.yml với thông tin PostgreSQL
```

### 3️⃣ Download CSV data từ Kaggle

Download 3 file CSV từ [Home Credit Default Risk Dataset](https://www.kaggle.com/c/home-credit-default-risk/data) và đặt vào `data/raw/`:
- bureau_balance.csv
- bureau.csv
- application_train.csv

### 4️⃣ Import CSV vào PostgreSQL

```bash
# Sử dụng config file
python scripts/load_csv_to_postgres.py --config scripts/config.yaml

# Hoặc sử dụng command line arguments
python scripts/load_csv_to_postgres.py \
    --postgres-url "postgresql://user:password@localhost:5432/vintage_db" \
    --csv-dir "data/raw" \
    --schema "raw"
```

Output:
```
INFO - Connected to PostgreSQL
INFO - Creating schema 'raw'...
INFO - Reading CSV file: data/raw/bureau_balance.csv
INFO - Loading data to table 'raw.bureau_balance'...
✓ Successfully loaded 27299446 rows to raw.bureau_balance
...
✓ All CSV files loaded successfully!
```

### 5️⃣ Chạy dbt pipeline

```bash
# Chạy toàn bộ transformation
dbt run

# Chạy test
dbt test

# Chạy từng layer
dbt run --select staging
dbt run --select intermediate
dbt run --select marts
```

### 6️⃣ Query kết quả

```sql
SELECT * FROM marts.fct_vintage_cohort_matrix
WHERE open_month = -60  -- Cohort specific
ORDER BY mob;
```

## Thứ tự xử lý (DAG)

```
sources (raw)
    ├── stg_bureau_balance
    ├── stg_bureau
    └── stg_application_train
            └── int_loan_base
                    └── int_loan_with_cohort
                            └── int_bad_flag
                                    └── fct_vintage_mob
                                            └── fct_vintage_cohort_matrix
```

## Cấu hình biến

Trong `dbt_project.yml`, bạn có thể tùy chỉnh các biến sau:

```yaml
vars:
  bad_status_threshold: ['3', '4', '5']        # Ngưỡng xác định nợ xấu
  observation_window_threshold: 20             # Số tháng tối thiểu quan sát
  max_mob: 96                                   # Số tháng tối đa hiển thị
```

## Lưu ý quan trọng

1. **Database dialect:** Các hàm `generate_series`, `OVER (ROWS BETWEEN ...)`, `::FLOAT` là cú pháp PostgreSQL/DuckDB. Điều chỉnh theo adapter đang dùng.

2. **generate_series thay thế:**
   - BigQuery: `UNNEST(GENERATE_ARRAY(0, 96)) AS mob`
   - Snowflake: dùng bảng numbers hoặc recursive CTE
   - MySQL: dùng recursive CTE

3. **Materialization:** Hai bảng mart (fct_vintage_mob, fct_vintage_cohort_matrix) được lưu dạng `table` (không phải `view`) vì có window function nặng, tránh recompute lúc query.

## Kết quả Output

Bảng chính: `fct_vintage_cohort_matrix`

| Cột                      | Kiểu    | Mô tả                                    |
|--------------------------|---------|------------------------------------------|
| `open_month`             | integer | Cohort (tháng mở khoản vay)             |
| `mob`                    | integer | Months on Books (tuổi khoản vay)        |
| `total_loans`            | integer | Tổng số khoản vay của cohort            |
| `new_bad_count`          | integer | Khoản mới phát sinh xấu tại MOB này     |
| `cumulative_bad_count`   | integer | Tổng khoản xấu lũy kế đến MOB này      |
| `cumulative_default_rate`| float   | Tỷ lệ nợ xấu lũy kế (0 → 1)            |

## Troubleshooting

### Lỗi: "can't connect to database"
- Kiểm tra PostgreSQL đang chạy
- Kiểm tra `postgres_url` có đúng không
- Thử connect bằng psql: `psql postgresql://user:password@localhost:5432/vintage_db`

### Lỗi: "Schema 'raw' does not exist"
- Script sẽ tự tạo schema nếu chưa tồn tại
- Nếu lỗi vẫn xảy ra, kiểm tra quyền user PostgreSQL

### Lỗi: "No CSV files found"
- Kiểm tra CSV files có trong `data/raw/` không
- Kiểm tra tên file có đúng không (phân biệt chữ hoa/thường trên Linux)

### CSV quá lớn, chạy chậm?
- Tăng `--chunksize` trong script: `--chunksize 50000`
- Kiểm tra tài nguyên máy (CPU, RAM, Disk)

## Tham khảo thêm

- [dbt Documentation](https://docs.getdbt.com/)
- [PostgreSQL COPY](https://www.postgresql.org/docs/current/sql-copy.html)
- [Kaggle Home Credit Default Risk](https://www.kaggle.com/c/home-credit-default-risk)
