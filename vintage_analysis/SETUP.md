# 📊 Vintage Analysis DBT Project - Setup Complete!

## ✅ Những gì đã được tạo

### 1. **Cấu trúc thư mục dbt project**
```
vintage_analysis/
├── models/                   # dbt transformation models
│   ├── staging/             # Raw data cleaning
│   ├── intermediate/        # Data aggregation & joining
│   └── marts/               # Final output tables
├── tests/                    # Data quality tests
├── macros/                   # Reusable SQL functions
└── dbt_project.yml          # dbt configuration
```

### 2. **Scripts để import CSV → PostgreSQL**
- `scripts/load_csv_to_postgres.py` - Python script (pandas + sqlalchemy)
- `scripts/load_csv_to_postgres.sql` - SQL script (PostgreSQL COPY command)
- `scripts/setup.py` - Interactive setup wizard

### 3. **Configuration & Documentation**
- `README.md` - Tài liệu đầy đủ
- `QUICKSTART.md` - Hướng dẫn nhanh 5 bước
- `requirements.txt` - Python dependencies
- `Makefile` - Common commands
- `.env.example` - Environment variables template
- `.gitignore` - Git exclusions

### 4. **Data Layer**
- `data/raw/` - Thư mục để lưu CSV files từ Kaggle

---

## 🚀 Workflow: CSV → PostgreSQL → dbt → Analytics

### Bước 1️⃣: Chuẩn bị
```bash
# Install dependencies
pip install -r requirements.txt

# (Optional) Interactive setup
python scripts/setup.py
```

### Bước 2️⃣: Cấu hình database
```bash
# Edit config file với PostgreSQL credentials
cp scripts/config.example.yaml scripts/config.yaml
# hoặc
cp .env.example .env
```

### Bước 3️⃣: Download & đặt CSV files
- Tải từ [Kaggle](https://www.kaggle.com/c/home-credit-default-risk/data)
- Giải nén vào `data/raw/`:
  - `bureau_balance.csv`
  - `bureau.csv`
  - `application_train.csv`

### Bước 4️⃣: Import CSV → PostgreSQL (Raw Layer)
```bash
# Option 1: Python script (recommended)
python scripts/load_csv_to_postgres.py --config scripts/config.yaml

# Option 2: Makefile
make load-csv

# Option 3: SQL script (manual)
psql -U postgres -d vintage_db -f scripts/load_csv_to_postgres.sql
```

**Output:**
```
✓ Successfully loaded 27299446 rows to raw.bureau_balance
✓ Successfully loaded 1589604 rows to raw.bureau
✓ Successfully loaded 307511 rows to raw.application_train
```

### Bước 5️⃣: Transform với dbt (Transform Layer)
```bash
# Run all models
dbt run

# Or run by layer
dbt run --select staging
dbt run --select intermediate
dbt run --select marts

# Run tests
dbt test
```

**Result:**
```
raw schema (PostgreSQL)
    ↓
staging schema (views)
    ↓
intermediate schema (views)
    ↓
marts schema (tables)
    └─→ fct_vintage_cohort_matrix ✓
```

### Bước 6️⃣: Query kết quả
```sql
SELECT * FROM marts.fct_vintage_cohort_matrix
WHERE open_month = -60
ORDER BY mob;
```

---

## 📋 Project Structure Chi Tiết

### Models
| Layer | File | Mục đích | Type |
|-------|------|---------|------|
| **Staging** | `stg_bureau_balance` | Clean bureau_balance table | VIEW |
| | `stg_bureau` | Clean bureau table | VIEW |
| | `stg_application_train` | Clean application_train table | VIEW |
| **Intermediate** | `int_loan_base` | Join bureau_balance + bureau | VIEW |
| | `int_loan_with_cohort` | Calculate MOB (Months on Books) | VIEW |
| | `int_bad_flag` | Flag bad loans, identify first bad MOB | VIEW |
| **Marts** | `fct_vintage_mob` | Calculate new bad count per MOB | TABLE |
| | `fct_vintage_cohort_matrix` | Calculate Cumulative Default Rate | TABLE |

### Configuration
| File | Mục đích |
|------|---------|
| `dbt_project.yml` | dbt settings (models, tests, macros) |
| `profiles.yml.template` | dbt database connection template |
| `scripts/config.example.yaml` | Python script config template |
| `requirements.txt` | Python package dependencies |
| `.env.example` | Environment variables template |
| `Makefile` | Common commands shortcuts |

### Data
| Directory | Nội dung |
|-----------|---------|
| `data/raw/` | Raw CSV files from Kaggle |

---

## 🎯 Output & Insights

### Final Table: `marts.fct_vintage_cohort_matrix`

```
open_month | mob | total_loans | new_bad_count | cumulative_bad_count | cumulative_default_rate
-----------|-----|-------------|---------------|----------------------|-------------------------
        -60|   0 |       1234  |             5 |                    5 | 0.0041
        -60|   1 |       1234  |             8 |                   13 | 0.0105
        -60|   2 |       1234  |            12 |                   25 | 0.0203
       -59 |   0 |       5678  |            20 |                   20 | 0.0035
        ... |...  |         ... |           ... |                  ... | ...
```

Bạn có thể sử dụng bảng này để:
- 📈 Visualize cohort trends (Power BI, Tableau, Looker)
- 📊 Analyze vintage analysis patterns
- 🎯 Predict future default rates
- 💼 Generate risk management reports

---

## 🛠️ Useful Commands

```bash
# Setup & Installation
make install          # Install dependencies
make setup            # Interactive setup wizard

# Data Import
make test-postgres    # Test DB connection
make load-csv         # Load CSV to PostgreSQL

# DBT
make dbt-debug        # Check dbt setup
make dbt-run          # Run all models
make dbt-test         # Run tests
make dbt-docs         # Generate documentation

# Maintenance
make clean            # Clean artifacts
```

---

## 📚 Tài liệu tham khảo

- **dbt**: [docs.getdbt.com](https://docs.getdbt.com/)
- **PostgreSQL**: [postgresql.org/docs](https://www.postgresql.org/docs/)
- **SQLAlchemy**: [sqlalchemy.org](https://www.sqlalchemy.org/)
- **Pandas**: [pandas.pydata.org](https://pandas.pydata.org/)
- **Kaggle Dataset**: [Home Credit Default Risk](https://www.kaggle.com/c/home-credit-default-risk)

---

## 🆘 Troubleshooting

| Problem | Solution |
|---------|----------|
| PostgreSQL not found | Install PostgreSQL or use Docker |
| Can't import CSV | Check CSV file path and format |
| dbt compile error | Run `dbt debug` to see detailed errors |
| Slow import | Increase `--chunksize` parameter |
| Schema not created | Run script with admin user |

Xem **QUICKSTART.md** hoặc **README.md** để biết chi tiết hơn.

---

## 📝 Tiếp theo

1. ✅ Repository structure - **DONE**
2. ⏳ Download CSV files từ Kaggle
3. ⏳ Configure PostgreSQL connection
4. ⏳ Run: `python scripts/load_csv_to_postgres.py --config scripts/config.yaml`
5. ⏳ Run: `dbt run` để transform data
6. ⏳ Query results từ `marts.fct_vintage_cohort_matrix`

**Bạn đã sẵn sàng! Hãy bắt đầu với QUICKSTART.md** 🚀
