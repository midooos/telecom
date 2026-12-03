-- Les durées vides du trafic, notamment les SMS, restent NULL.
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
    FROM {{ source('telecom_raw', 'RAW_TRAFIC') }}
)
SELECT
    {{ parse_source_month('MOIS_YEAR') }} AS TRAFFIC_MONTH,
    CONTRAT_CLIENT AS CONTRACT_CLIENT,
    OFFRE AS OFFER,
    CODE_TYPE_TRAFIC AS TRAFFIC_TYPE_CODE,
    TAXATION,
    RESEAU_APPEL AS CALL_NETWORK,
    DES_DESTINATION_TRAFIC AS TRAFFIC_DESTINATION,
    TRY_TO_NUMBER(NBR_APPEL) AS CALL_COUNT,
    TRY_TO_NUMBER(NULLIF(DUREE_APPEL, '')) AS CALL_DURATION,
    TRY_TO_DECIMAL(COUT_TTC, 38, 6) AS TOTAL_COST,
    _SOURCE_ID AS SOURCE_ID
FROM ranked
WHERE event_rank = 1
  AND COALESCE(_OP, '') <> 'd'
