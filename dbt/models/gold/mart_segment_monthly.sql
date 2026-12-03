-- Agrège consommation et coûts par mois et segment source.
{{ config(materialized='view') }}

SELECT
    data.MONTH_DATE,
    client.CUSTOMER_SEGMENT,
    SUM(data.UNIT_COUNT) AS TOTAL_UNITS,
    SUM(data.VOLUME) AS TOTAL_VOLUME,
    SUM(data.TOTAL_COST) AS TOTAL_COST
FROM {{ ref('fct_data_usage') }} AS data
LEFT JOIN {{ ref('dim_client') }} AS client
    ON data.CLIENT_KEY = client.CLIENT_KEY
GROUP BY data.MONTH_DATE, client.CUSTOMER_SEGMENT
