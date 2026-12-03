-- Typage et dédoublonnage des changements CDC par clé technique.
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
    FROM {{ source('telecom_raw', 'RAW_DATA') }}
)
SELECT
    {{ parse_source_month('MOIS_YEAR') }} AS USAGE_MONTH,
    CONTRAT_CLIENT AS CONTRACT_CLIENT,
    OFFRE AS OFFER,
    TYPE_TRAFIC AS TRAFFIC_TYPE,
    TAXATION,
    RESEAU_APPEL AS CALL_NETWORK,
    TRY_TO_NUMBER(NBRE) AS UNIT_COUNT,
    TRY_TO_DECIMAL(VOLUME, 38, 6) AS VOLUME,
    TRY_TO_DECIMAL(COUT_TOTAL, 38, 6) AS TOTAL_COST,
    _SOURCE_ID AS SOURCE_ID
FROM ranked
WHERE event_rank = 1
  AND COALESCE(_OP, '') <> 'd'
