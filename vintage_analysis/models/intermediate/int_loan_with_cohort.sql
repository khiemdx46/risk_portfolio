{{ config(materialized='view') }}

WITH base AS (
    SELECT
        sk_id_bureau,
        sk_id_curr,
        months_balance,
        status_raw,
        MIN(months_balance) OVER (PARTITION BY sk_id_bureau) AS open_month,
        MAX(months_balance) OVER (PARTITION BY sk_id_bureau) -
            MIN(months_balance) OVER (PARTITION BY sk_id_bureau) AS window_
    FROM {{ ref('int_loan_base') }}
)
SELECT
    *,
    months_balance - open_month AS mob   -- Months on Books
FROM base
WHERE window_ >= {{ var('observation_window_threshold', 20) }}  -- Chỉ giữ khoản vay có từ 20 tháng quan sát trở lên
