-- Test: cumulative_default_rate phải nằm trong khoảng [0, 1]
SELECT *
FROM {{ ref('fct_vintage_cohort_matrix') }}
WHERE cumulative_default_rate < 0 OR cumulative_default_rate > 1
