{{ config(materialized='view') }}

WITH flagged AS (
    SELECT
        *,
        CASE WHEN status_raw IN ('{{ var('bad_status_threshold', ['3', '4', '5']) | join("', '") }}') THEN 1 ELSE 0 END AS is_bad
    FROM {{ ref('int_loan_with_cohort') }}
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
LEFT JOIN first_bad fb 
    ON f.sk_id_bureau = fb.sk_id_bureau
    AND f.open_month = fb.open_month
