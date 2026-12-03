-- Conserve le dernier état client et l'activation la plus récente.
WITH parc_events AS (
    SELECT
        CONTRAT_CLIENT,
        OFFRE_COMMERCIAL,
        DESC_SEGMENT_CLIENT,
        DATE_ACTIVATION,
        STATUT,
        _OP,
        _TS_MS,
        _LOADED_AT,
        ROW_NUMBER() OVER (
            PARTITION BY CONTRAT_CLIENT
            ORDER BY
                _TS_MS DESC NULLS LAST,
                IFF(_OP = 'd', 1, 0) DESC,
                _LOADED_AT DESC
        ) AS event_rank
    FROM {{ source('telecom_raw', 'RAW_PARC') }}
),
parc AS (
    SELECT
        CONTRAT_CLIENT,
        OFFRE_COMMERCIAL,
        DESC_SEGMENT_CLIENT,
        {{ parse_source_timestamp('DATE_ACTIVATION') }} AS DATE_ACTIVATION,
        STATUT
    FROM parc_events
    WHERE event_rank = 1
      AND COALESCE(_OP, '') <> 'd'
),
activation_events AS (
    SELECT
        CONTRAT_CLIENT,
        MOIS_YEAR,
        OFFRE,
        CODE_USSD_SERVICE,
        USSD_SERVICE,
        USSD_SERVICE_OPTION,
        TRY_TO_NUMBER(NBR_ACTIVATION) AS NBR_ACTIVATION,
        TRY_TO_DECIMAL(COUT_TTC, 38, 6) AS COUT_TTC,
        _SOURCE_ID,
        _OP,
        _TS_MS,
        _LOADED_AT,
        ROW_NUMBER() OVER (
            PARTITION BY _SOURCE_ID
            ORDER BY
                _TS_MS DESC NULLS LAST,
                IFF(_OP = 'd', 1, 0) DESC,
                _LOADED_AT DESC
        ) AS event_rank
    FROM {{ source('telecom_raw', 'RAW_ACTIVATION') }}
),
activation_current AS (
    SELECT *
    FROM activation_events
    WHERE event_rank = 1
      AND COALESCE(_OP, '') <> 'd'
),
activation_latest AS (
    SELECT
        CONTRAT_CLIENT,
        {{ parse_source_month('MOIS_YEAR') }} AS LAST_ACTIVATION_MONTH,
        OFFRE AS LAST_ACTIVATION_OFFER,
        CODE_USSD_SERVICE AS LAST_USSD_SERVICE_CODE,
        USSD_SERVICE AS LAST_USSD_SERVICE,
        USSD_SERVICE_OPTION AS LAST_USSD_OPTION,
        NBR_ACTIVATION AS LAST_ACTIVATION_COUNT,
        COUT_TTC AS LAST_ACTIVATION_COST
    FROM activation_current
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY CONTRAT_CLIENT
        ORDER BY _TS_MS DESC NULLS LAST, _LOADED_AT DESC
    ) = 1
)
SELECT
    parc.CONTRAT_CLIENT AS CONTRACT_CLIENT,
    parc.OFFRE_COMMERCIAL AS COMMERCIAL_OFFER,
    parc.DESC_SEGMENT_CLIENT AS CUSTOMER_SEGMENT,
    parc.DATE_ACTIVATION AS ACTIVATION_TIMESTAMP,
    parc.STATUT AS STATUS,
    activation_latest.LAST_ACTIVATION_MONTH,
    activation_latest.LAST_ACTIVATION_OFFER,
    activation_latest.LAST_USSD_SERVICE_CODE,
    activation_latest.LAST_USSD_SERVICE,
    activation_latest.LAST_USSD_OPTION,
    activation_latest.LAST_ACTIVATION_COUNT,
    activation_latest.LAST_ACTIVATION_COST
FROM parc
LEFT JOIN activation_latest
    ON parc.CONTRAT_CLIENT = activation_latest.CONTRAT_CLIENT
