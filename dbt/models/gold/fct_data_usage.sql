-- Relie les consommations aux dimensions étoile.
SELECT
    data.SOURCE_ID,
    client.CLIENT_KEY,
    offer.OFFER_KEY,
    data.USAGE_MONTH AS MONTH_DATE,
    data.TRAFFIC_TYPE,
    data.TAXATION,
    data.CALL_NETWORK,
    data.UNIT_COUNT,
    data.VOLUME,
    data.TOTAL_COST
FROM {{ ref('silver_data') }} AS data
LEFT JOIN {{ ref('dim_client') }} AS client
    ON data.CONTRACT_CLIENT = client.CONTRACT_CLIENT
LEFT JOIN {{ ref('dim_offre') }} AS offer
    ON TRIM(data.OFFER) = offer.OFFER_NAME
