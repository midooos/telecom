-- Déduplique chaque activation CDC et conserve les colonnes connues.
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
    FROM {{ source('telecom_raw', 'RAW_ACTIVATION') }}
)
SELECT
    {{ parse_source_month('MOIS_YEAR') }} AS ACTIVATION_MONTH,
    CONTRAT_CLIENT AS CONTRACT_CLIENT,
    OFFRE AS OFFER,
    CODE_USSD_SERVICE AS USSD_SERVICE_CODE,
    USSD_SERVICE,
    USSD_SERVICE_OPTION,
    TRY_TO_NUMBER(NBR_ACTIVATION) AS ACTIVATION_COUNT,
    TRY_TO_DECIMAL(COUT_TTC, 38, 6) AS TOTAL_COST,
    _SOURCE_ID AS SOURCE_ID
FROM ranked
WHERE event_rank = 1
  AND COALESCE(_OP, '') <> 'd'
