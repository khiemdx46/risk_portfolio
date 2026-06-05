{{ config(materialized='table') }}

WITH cohort_size AS (
    -- Mẫu số: tổng khoản vay giải ngân mỗi cohort
    SELECT
        open_month,
        COUNT(DISTINCT sk_id_bureau) AS total_loans
    FROM {{ ref('int_bad_flag') }}
    GROUP BY open_month
),
new_bad AS (
    -- Tử số: đếm khoản vay lần đầu phát sinh xấu tại từng (cohort, mob)
    SELECT
        open_month,
        first_bad_mob AS mob,
        COUNT(DISTINCT sk_id_bureau) AS new_bad_count
    FROM {{ ref('int_bad_flag') }}
    WHERE first_bad_mob IS NOT NULL
    GROUP BY open_month, first_bad_mob
),
-- Tạo khung đầy đủ tất cả tổ hợp (open_month × mob)
mob_spine AS (
    SELECT DISTINCT open_month FROM cohort_size
),
{% if execute and adapter_type == 'postgres' or adapter_type == 'duckdb' %}
mob_range AS (
    SELECT generate_series(0, {{ var('max_mob', 96) }}) AS mob
)
{% elif adapter_type == 'bigquery' %}
mob_range AS (
    SELECT mob FROM UNNEST(GENERATE_ARRAY(0, {{ var('max_mob', 96) }})) AS mob
)
{% elif adapter_type == 'snowflake' %}
mob_range AS (
    SELECT ROW_NUMBER() OVER (ORDER BY NULL) - 1 AS mob 
    FROM TABLE(GENERATOR(ROWCOUNT => {{ var('max_mob', 96) + 1 }}))
)
{% else %}
-- Fallback for other databases: recursive CTE
mob_range AS (
    WITH RECURSIVE nums AS (
        SELECT 0 AS mob
        UNION ALL
        SELECT mob + 1 FROM nums WHERE mob < {{ var('max_mob', 96) }}
    )
    SELECT mob FROM nums
)
{% endif %}
SELECT
    s.open_month,
    r.mob,
    cs.total_loans,
    COALESCE(nb.new_bad_count, 0) AS new_bad_count
FROM mob_spine s
CROSS JOIN mob_range r
LEFT JOIN cohort_size cs ON s.open_month = cs.open_month
LEFT JOIN new_bad nb ON s.open_month = nb.open_month AND r.mob = nb.mob
