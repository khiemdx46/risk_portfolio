{{ config(materialized='table') }}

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
    CAST(
        SUM(new_bad_count) OVER (
            PARTITION BY open_month
            ORDER BY mob
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS FLOAT
    ) / NULLIF(total_loans, 0) AS cumulative_default_rate
FROM {{ ref('fct_vintage_mob') }}
ORDER BY open_month, mob
