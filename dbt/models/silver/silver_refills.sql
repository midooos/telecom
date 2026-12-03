-- Typage et dédoublonnage des événements de recharge.
WITH ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY _SOURCE_ID
            ORDER BY
                _TS_MS DESC NULLS LAST,
                IFF(_OP = 'd', 1, 0) DESC,
                _LOADED_AT DESC
        ) AS event_rank
    FROM {{ source('telecom_raw', 'RAW_REFILL') }}
)
SELECT
    {{ parse_source_month('MOIS_YEAR') }} AS REFILL_MONTH,
    CONTRAT_CLIENT AS CONTRACT_CLIENT,
    OFFRE_COMMERCIAL AS COMMERCIAL_OFFER,
    TYPE_RECHARGE AS REFILL_TYPE,
    TRY_TO_NUMBER(NBR_RECHARGE) AS REFILL_COUNT,
    TRY_TO_DECIMAL(MONTANT_RECHARGE, 38, 6) AS REFILL_AMOUNT,
    TRY_TO_DECIMAL(MONTANT_BONUS_RECHARGE, 38, 6) AS REFILL_BONUS_AMOUNT,
    _SOURCE_ID AS SOURCE_ID
FROM ranked
WHERE event_rank = 1
  AND COALESCE(_OP, '') <> 'd'
