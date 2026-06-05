# DBT Project Specification: Vintage Analysis (Home Credit Default Risk)

## Mục tiêu
Xây dựng pipeline Vintage Analysis bằng dbt, chuyển đổi từ bộ dữ liệu thô **Home Credit Default Risk** (Kaggle) thành bảng Cohort Matrix thể hiện **Cumulative Default Rate theo từng MOB (Months on Books)**.

---

## Nguồn dữ liệu (Sources)

Ba bảng raw đầu vào từ Kaggle dataset, đặt trong schema `raw` (hoặc `public`):

| Tên bảng          | Mô tả                                                                 | Các cột quan trọng                                              |
|-------------------|-----------------------------------------------------------------------|-----------------------------------------------------------------|
| `bureau_balance`  | Lịch sử trạng thái hàng tháng của các khoản vay CIC                 | `SK_ID_BUREAU`, `MONTHS_BALANCE`, `STATUS`                      |
| `bureau`          | Thông tin tĩnh của khoản vay, cầu nối sang khách hàng nội bộ        | `SK_ID_BUREAU`, `SK_ID_CURR`                                    |
| `application_train` | Hồ sơ khách hàng tại thời điểm nộp đơn                            | `SK_ID_CURR`, `NAME_CONTRACT_TYPE`, `CODE_GENDER`, `AMT_INCOME_TOTAL` |

---

## Cấu trúc thư mục dbt project

```
vintage_analysis/
├── dbt_project.yml
├── profiles.yml          # kết nối database (không commit key)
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
│       └── fct_vintage_cohort_matrix.sql
├── tests/
│   └── generic/
│       └── assert_rate_between_0_and_1.sql
└── macros/
    └── generate_cohort_label.sql
```

---

## Mô tả từng model

### 1. Staging layer — `models/staging/`

#### `_sources.yml`
Khai báo 3 bảng raw source. Cấu hình `schema: raw`, `database` theo môi trường.

---

#### `stg_bureau_balance.sql`
**Mục đích:** Làm sạch và chuẩn hóa bảng `bureau_balance`.

**Logic:**
- Select `SK_ID_BUREAU`, `MONTHS_BALANCE`, `STATUS`
- Rename cho rõ nghĩa: `MONTHS_BALANCE` → `months_balance`, `STATUS` → `status_raw`
- Cast kiểu dữ liệu phù hợp
- Loại bỏ các dòng `STATUS = 'X'` (unknown, không xác định được trạng thái)

---

#### `stg_bureau.sql`
**Mục đích:** Chuẩn hóa bảng `bureau`, chỉ lấy các cột cần thiết.

**Logic:**
- Select `SK_ID_BUREAU`, `SK_ID_CURR`
- Deduplicate theo `SK_ID_BUREAU` (lấy 1 dòng duy nhất mỗi khoản vay)

---

#### `stg_application_train.sql`
**Mục đích:** Chuẩn hóa bảng hồ sơ khách hàng.

**Logic:**
- Select `SK_ID_CURR`, `NAME_CONTRACT_TYPE`, `CODE_GENDER`
- Rename cho rõ nghĩa

---

### 2. Intermediate layer — `models/intermediate/`

#### `int_loan_base.sql`
**Mục đích:** Join `stg_bureau_balance` với `stg_bureau` để gắn `SK_ID_CURR` vào từng dòng lịch sử khoản vay.

**Logic:**
```sql
SELECT
    bb.sk_id_bureau,
    b.sk_id_curr,
    bb.months_balance,
    bb.status_raw
FROM stg_bureau_balance bb
INNER JOIN stg_bureau b ON bb.sk_id_bureau = b.sk_id_bureau
```

---

#### `int_loan_with_cohort.sql`
**Mục đích:** Tính `open_month` (tháng mở khoản vay = cohort), `window` (số tháng quan sát), `mob` (Months on Books). Lọc các khoản vay đủ điều kiện phân tích.

**Logic:**
```sql
WITH base AS (
    SELECT
        sk_id_bureau,
        sk_id_curr,
        months_balance,
        status_raw,
        MIN(months_balance) OVER (PARTITION BY sk_id_bureau) AS open_month,
        MAX(months_balance) OVER (PARTITION BY sk_id_bureau) -
            MIN(months_balance) OVER (PARTITION BY sk_id_bureau) AS window
    FROM int_loan_base
)
SELECT
    *,
    months_balance - open_month AS mob   -- Months on Books
FROM base
WHERE window >= 20  -- Chỉ giữ khoản vay có từ 20 tháng quan sát trở lên
```

---

#### `int_bad_flag.sql`
**Mục đích:** Gắn cờ nợ xấu theo ngưỡng **quá hạn trên 60 ngày** (STATUS = '3', '4', '5'). Xác định MOB đầu tiên phát sinh xấu của từng khoản vay để tránh đếm trùng.

**Logic:**
```sql
WITH flagged AS (
    SELECT
        *,
        CASE WHEN status_raw IN ('3', '4', '5') THEN 1 ELSE 0 END AS is_bad
    FROM int_loan_with_cohort
),
first_bad AS (
    SELECT
        sk_id_bureau,
        open_month,
        MIN(mob) AS first_bad_mob   -- MOB đầu tiên phát sinh xấu
    FROM flagged
    WHERE is_bad = 1
    GROUP BY sk_id_bureau, open_month
)
SELECT
    f.*,
    fb.first_bad_mob
FROM flagged f
LEFT JOIN first_bad fb ON f.sk_id_bureau = fb.sk_id_bureau
```

---

### 3. Mart layer — `models/marts/`

#### `fct_vintage_mob.sql`
**Mục đích:** Bảng fact tổng hợp — tính `new_bad_count` (số khoản mới phát sinh xấu tại mỗi MOB) và `total_loans` (tổng khoản vay của mỗi cohort). Đây là bảng trung gian trước khi tính cumulative rate.

**Logic:**
```sql
WITH cohort_size AS (
    -- Mẫu số: tổng khoản vay giải ngân mỗi cohort
    SELECT
        open_month,
        COUNT(DISTINCT sk_id_bureau) AS total_loans
    FROM int_bad_flag
    GROUP BY open_month
),
new_bad AS (
    -- Tử số: đếm khoản vay lần đầu phát sinh xấu tại từng (cohort, mob)
    SELECT
        open_month,
        first_bad_mob AS mob,
        COUNT(DISTINCT sk_id_bureau) AS new_bad_count
    FROM int_bad_flag
    WHERE first_bad_mob IS NOT NULL
    GROUP BY open_month, first_bad_mob
),
-- Tạo khung đầy đủ tất cả tổ hợp (open_month × mob)
mob_spine AS (
    SELECT DISTINCT open_month FROM cohort_size
),
mob_range AS (
    SELECT generate_series(0, 96) AS mob  -- Điều chỉnh theo max MOB của dataset
)
SELECT
    s.open_month,
    r.mob,
    cs.total_loans,
    COALESCE(nb.new_bad_count, 0) AS new_bad_count
FROM mob_spine s
CROSS JOIN mob_range r
LEFT JOIN cohort_size cs ON s.open_month = cs.open_month
LEFT JOIN new_bad nb ON s.open_month = nb.open_month AND r.mob = nb.mob
```

> **Lưu ý cho agent:** `generate_series` là cú pháp PostgreSQL/DuckDB. Nếu dùng BigQuery thì thay bằng `UNNEST(GENERATE_ARRAY(0, 96))`. Nếu dùng Snowflake thì dùng `TABLE(GENERATOR(ROWCOUNT => 97))`.

---

#### `fct_vintage_cohort_matrix.sql`
**Mục đích:** Bảng mart cuối cùng — tính **Cumulative Default Rate** tại mỗi (cohort, mob). Đây là output chính cho dashboard/report Vintage Analysis.

**Logic:**
```sql
SELECT
    open_month,
    mob,
    total_loans,
    new_bad_count,
    -- Cộng dồn số khoản xấu từ MOB 0 đến MOB hiện tại trong cùng cohort
    SUM(new_bad_count) OVER (
        PARTITION BY open_month
        ORDER BY mob
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_bad_count,
    -- Tỷ lệ nợ xấu lũy kế
    SUM(new_bad_count) OVER (
        PARTITION BY open_month
        ORDER BY mob
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )::FLOAT / NULLIF(total_loans, 0) AS cumulative_default_rate
FROM fct_vintage_mob
ORDER BY open_month, mob
```

**Schema output:**

| Cột                      | Kiểu    | Mô tả                                                      |
|--------------------------|---------|------------------------------------------------------------|
| `open_month`             | integer | Cohort (tháng mở khoản vay, dạng số âm trong dataset này) |
| `mob`                    | integer | Months on Books (tuổi khoản vay)                           |
| `total_loans`            | integer | Tổng số khoản vay của cohort                               |
| `new_bad_count`          | integer | Khoản mới phát sinh xấu tại MOB này                        |
| `cumulative_bad_count`   | integer | Tổng khoản xấu lũy kế đến MOB này                          |
| `cumulative_default_rate`| float   | Tỷ lệ nợ xấu lũy kế (0 → 1)                               |

---

## `dbt_project.yml` — cấu hình chính

```yaml
name: 'vintage_analysis'
version: '1.0.0'
config-version: 2

profile: 'vintage_analysis'

model-paths: ["models"]
test-paths: ["tests"]
macro-paths: ["macros"]

models:
  vintage_analysis:
    staging:
      +materialized: view
      +schema: staging
    intermediate:
      +materialized: view
      +schema: intermediate
    marts:
      +materialized: table
      +schema: marts
```

---

## `models/staging/_sources.yml` — khai báo source

```yaml
version: 2

sources:
  - name: raw
    schema: raw
    tables:
      - name: bureau_balance
        columns:
          - name: SK_ID_BUREAU
            tests: [not_null]
          - name: MONTHS_BALANCE
            tests: [not_null]
          - name: STATUS
            tests: [not_null]

      - name: bureau
        columns:
          - name: SK_ID_BUREAU
            tests: [not_null, unique]
          - name: SK_ID_CURR
            tests: [not_null]

      - name: application_train
        columns:
          - name: SK_ID_CURR
            tests: [not_null, unique]
```

---

## Tests

### `tests/generic/assert_rate_between_0_and_1.sql`
```sql
-- Test: cumulative_default_rate phải nằm trong khoảng [0, 1]
SELECT *
FROM {{ ref('fct_vintage_cohort_matrix') }}
WHERE cumulative_default_rate < 0 OR cumulative_default_rate > 1
```

Thêm vào `models/marts/schema.yml`:
```yaml
version: 2

models:
  - name: fct_vintage_cohort_matrix
    columns:
      - name: cumulative_default_rate
        tests:
          - assert_rate_between_0_and_1
      - name: open_month
        tests: [not_null]
      - name: mob
        tests: [not_null]
```

---

## Macros

### `macros/generate_cohort_label.sql`
Macro tiện ích để format `open_month` thành label hiển thị nếu cần:

```sql
{% macro generate_cohort_label(open_month_col) %}
    'Month ' || ABS({{ open_month_col }})::VARCHAR || ' ago'
{% endmacro %}
```

---

## Thứ tự chạy (DAG)

```
sources (raw)
    └── stg_bureau_balance
    └── stg_bureau
    └── stg_application_train
            └── int_loan_base
                    └── int_loan_with_cohort
                            └── int_bad_flag
                                    └── fct_vintage_mob
                                            └── fct_vintage_cohort_matrix
```

Chạy toàn bộ pipeline:
```bash
dbt run
dbt test
```

Chạy từng layer:
```bash
dbt run --select staging
dbt run --select intermediate
dbt run --select marts
```

---

## Lưu ý quan trọng cho agent

1. **Database dialect:** Các hàm `generate_series`, `OVER (ROWS BETWEEN ...)`, `::FLOAT` là cú pháp PostgreSQL/DuckDB. Điều chỉnh theo adapter đang dùng (BigQuery, Snowflake, Redshift).

2. **generate_series thay thế:**
   - BigQuery: `UNNEST(GENERATE_ARRAY(0, 96)) AS mob`
   - Snowflake: dùng bảng numbers hoặc recursive CTE

3. **Ngưỡng nợ xấu:** Hiện tại hardcode `STATUS IN ('3','4','5')` = quá hạn > 60 ngày. Nên refactor thành biến `var` trong `dbt_project.yml` để dễ thay đổi:
   ```yaml
   vars:
     bad_status_threshold: ['3', '4', '5']
   ```
   Sau đó trong model dùng: `status_raw IN ({{ var('bad_status_threshold') | join(', ') }})`

4. **Observation window:** Ngưỡng `window >= 20` đang hardcode trong `int_loan_with_cohort`. Cân nhắc đưa vào `vars`.

5. **Materialization marts:** Hai bảng mart nên để `table` (không phải `view`) vì có window function nặng, tránh recompute khi query.
