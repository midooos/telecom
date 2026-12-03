-- Agrège les montants observés par mois et libellé d'offre.
{{ config(materialized='view') }}

SELECT
    usage.MONTH_DATE,
    offer.OFFER_NAME,
    'DATA' AS DATASET,
    SUM(usage.TOTAL_COST) AS TOTAL_COST
FROM {{ ref('fct_data_usage') }} AS usage
LEFT JOIN {{ ref('dim_offre') }} AS offer
    ON usage.OFFER_KEY = offer.OFFER_KEY
GROUP BY usage.MONTH_DATE, offer.OFFER_NAME
UNION ALL
SELECT
    refill.MONTH_DATE,
    offer.OFFER_NAME,
    'REFILL',
    SUM(refill.REFILL_AMOUNT)
FROM {{ ref('fct_refills') }} AS refill
LEFT JOIN {{ ref('dim_offre') }} AS offer
    ON refill.OFFER_KEY = offer.OFFER_KEY
GROUP BY refill.MONTH_DATE, offer.OFFER_NAME
UNION ALL
SELECT
    traffic.MONTH_DATE,
    offer.OFFER_NAME,
    'TRAFIC',
    SUM(traffic.TOTAL_COST)
FROM {{ ref('fct_traffic') }} AS traffic
LEFT JOIN {{ ref('dim_offre') }} AS offer
    ON traffic.OFFER_KEY = offer.OFFER_KEY
GROUP BY traffic.MONTH_DATE, offer.OFFER_NAME
