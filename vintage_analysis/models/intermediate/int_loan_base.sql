{{ config(materialized='view') }}

SELECT
    bb.sk_id_bureau,
    b.sk_id_curr,
    bb.months_balance,
    bb.status_raw
FROM {{ ref('stg_bureau_balance') }} bb
INNER JOIN {{ ref('stg_bureau') }} b 
    ON bb.sk_id_bureau = b.sk_id_bureau
