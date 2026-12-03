-- Agrège coûts et volumes mensuels par source métier.
{{ config(materialized='view') }}

SELECT
    MONTH_DATE,
    'DATA' AS DATASET,
    SUM(UNIT_COUNT) AS TOTAL_UNITS,
    SUM(VOLUME) AS TOTAL_VOLUME,
    SUM(TOTAL_COST) AS TOTAL_COST
FROM {{ ref('fct_data_usage') }}
GROUP BY MONTH_DATE
UNION ALL
SELECT
    MONTH_DATE,
    'REFILL',
    SUM(REFILL_COUNT),
    NULL,
    SUM(REFILL_AMOUNT)
FROM {{ ref('fct_refills') }}
GROUP BY MONTH_DATE
UNION ALL
SELECT
    MONTH_DATE,
    'TRAFIC',
    SUM(CALL_COUNT),
    SUM(CALL_DURATION),
    SUM(TOTAL_COST)
FROM {{ ref('fct_traffic') }}
GROUP BY MONTH_DATE
