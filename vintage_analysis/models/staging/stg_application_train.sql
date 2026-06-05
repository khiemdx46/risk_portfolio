{{ config(materialized='view') }}

SELECT
    SK_ID_CURR as sk_id_curr,
    NAME_CONTRACT_TYPE as name_contract_type,
    CODE_GENDER as code_gender
FROM {{ source('raw', 'application_train') }}
