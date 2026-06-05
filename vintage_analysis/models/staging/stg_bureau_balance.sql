{{ config(materialized='view') }}

SELECT
    SK_ID_BUREAU as sk_id_bureau,
    MONTHS_BALANCE as months_balance,
    STATUS as status_raw,
    CAST(MONTHS_BALANCE AS INT) as months_balance_int
FROM {{ source('raw', 'bureau_balance') }}
WHERE STATUS != 'X'  -- Loại bỏ các dòng status unknown
