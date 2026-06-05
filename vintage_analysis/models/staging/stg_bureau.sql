-- {{ config(materialized='view') }}

-- SELECT
--     SK_ID_BUREAU as sk_id_bureau,
--     SK_ID_CURR as sk_id_curr
-- FROM {{ source('raw', 'bureau') }}
-- QUALIFY ROW_NUMBER() OVER (PARTITION BY SK_ID_BUREAU ORDER BY SK_ID_CURR) = 1



{{ config(materialized='view') }}

WITH ranked_bureau AS (
    SELECT
        SK_ID_BUREAU as sk_id_bureau,
        SK_ID_CURR as sk_id_curr,
        ROW_NUMBER() OVER (PARTITION BY SK_ID_BUREAU ORDER BY SK_ID_CURR) as rn
    FROM {{ source('raw', 'bureau') }}
)

SELECT
    sk_id_bureau,
    sk_id_curr
FROM ranked_bureau
WHERE rn = 1