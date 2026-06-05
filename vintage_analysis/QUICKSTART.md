# Quick Start Guide

## 🚀 Khởi động nhanh (5 bước)

### Bước 1: Chuẩn bị môi trường
```bash
# Install dependencies
pip install -r requirements.txt

# Hoặc chạy setup script (interactive)
python scripts/setup.py
```

### Bước 2: Cấu hình PostgreSQL
```bash
# Copy config template
cp scripts/config.example.yaml scripts/config.yaml

# Edit config.yaml với thông tin database của bạn
# postgres_url: "postgresql://postgres:password@localhost:5432/vintage_db"
```

### Bước 3: Download CSV files
- Vào [Kaggle Home Credit Dataset](https://www.kaggle.com/c/home-credit-default-risk/data)
- Download: `bureau_balance.csv`, `bureau.csv`, `application_train.csv`
- Giải nén và đặt vào thư mục `data/raw/`

### Bước 4: Import CSV vào PostgreSQL
```bash
python scripts/load_csv_to_postgres.py --config scripts/config.yaml
```

Output sẽ như:
```
INFO - Connected to PostgreSQL
INFO - Creating schema 'raw'...
INFO - Reading CSV file: data/raw/bureau_balance.csv
✓ Successfully loaded 27299446 rows to raw.bureau_balance
✓ All CSV files loaded successfully!
```

### Bước 5: Chạy dbt pipeline
```bash
# Chạy toàn bộ transformation
dbt run

# Test data quality
dbt test

# Xem kết quả
dbt docs generate
dbt docs serve  # (optional) Open in browser at localhost:8000
```

### 🎉 Query kết quả
```sql
-- Connect to PostgreSQL
psql postgresql://postgres:password@localhost:5432/vintage_db

-- Query vintage analysis matrix
SELECT * FROM marts.fct_vintage_cohort_matrix
LIMIT 10;
```

---

## 📋 Workflow chi tiết

```
┌─────────────────────────────────┐
│   CSV Files (data/raw/)         │
│  • bureau_balance.csv           │
│  • bureau.csv                   │
│  • application_train.csv        │
└────────────┬────────────────────┘
             │
             ▼
┌─────────────────────────────────┐
│  load_csv_to_postgres.py        │  <── Python Script
│  (pandas + sqlalchemy)          │
└────────────┬────────────────────┘
             │
             ▼
┌─────────────────────────────────┐
│  PostgreSQL raw schema          │  <── Raw Data Layer
│  • raw.bureau_balance           │
│  • raw.bureau                   │
│  • raw.application_train        │
└────────────┬────────────────────┘
             │
             ▼ dbt run
┌─────────────────────────────────┐
│  staging schema (views)         │  <── dbt Transform Layer 1
│  • stg_bureau_balance           │
│  • stg_bureau                   │
│  • stg_application_train        │
└────────────┬────────────────────┘
             │
             ▼ dbt run
┌─────────────────────────────────┐
│  intermediate schema (views)    │  <── dbt Transform Layer 2
│  • int_loan_base                │
│  • int_loan_with_cohort         │
│  • int_bad_flag                 │
└────────────┬────────────────────┘
             │
             ▼ dbt run
┌─────────────────────────────────┐
│  marts schema (tables)          │  <── dbt Transform Layer 3
│  • fct_vintage_mob              │
│  • fct_vintage_cohort_matrix ◄──┼─── Final Output
└─────────────────────────────────┘
```

---

## 🛠️ Troubleshooting

### PostgreSQL không connect?
```bash
# Test connection
psql postgresql://postgres:password@localhost:5432/vintage_db

# Hoặc từ Python
python -c "from sqlalchemy import create_engine; engine = create_engine('postgresql://...'); print(engine.connect())"
```

### CSV files quá lớn?
```bash
# Tăng chunksize
python scripts/load_csv_to_postgres.py \
    --config scripts/config.yaml \
    --chunksize 50000
```

### dbt compile error?
```bash
# Debug dbt
dbt debug

# Check model dependencies
dbt dag

# Run only staging layer
dbt run --select staging
```

### Check raw data đã load?
```sql
SELECT 'bureau_balance' as table_name, COUNT(*) as row_count 
FROM raw.bureau_balance
UNION ALL
SELECT 'bureau', COUNT(*) FROM raw.bureau
UNION ALL
SELECT 'application_train', COUNT(*) FROM raw.application_train;
```

---

## 📊 Kết quả cuối cùng

Bảng `marts.fct_vintage_cohort_matrix` chứa:

```sql
SELECT * FROM marts.fct_vintage_cohort_matrix LIMIT 5;

 open_month | mob | total_loans | new_bad_count | cumulative_bad_count | cumulative_default_rate
────────────┼─────┼─────────────┼───────────────┼──────────────────────┼────────────────────────
        -60 |   0 |        1234 |             5 |                    5 |                  0.0041
        -60 |   1 |        1234 |             8 |                   13 |                  0.0105
        -60 |   2 |        1234 |            12 |                   25 |                  0.0203
        -60 |   3 |        1234 |            10 |                   35 |                  0.0283
        -60 |   4 |        1234 |             6 |                   41 |                  0.0332
```

Từ đây bạn có thể:
- Visualize cohort analysis bằng Power BI, Tableau, hoặc Looker
- Export vào CSV/Excel cho báo cáo
- Build dashboard theo thời gian

---

## 📚 Tài liệu tham khảo

- [dbt Documentation](https://docs.getdbt.com/)
- [PostgreSQL COPY](https://www.postgresql.org/docs/current/sql-copy.html)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Kaggle Home Credit Dataset](https://www.kaggle.com/c/home-credit-default-risk)
