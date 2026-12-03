-- Relie le trafic aux dimensions étoile et garde les durées manquantes.
SELECT
    traffic.SOURCE_ID,
    client.CLIENT_KEY,
    offer.OFFER_KEY,
    traffic.TRAFFIC_MONTH AS MONTH_DATE,
    traffic.TRAFFIC_TYPE_CODE,
    traffic.TAXATION,
    traffic.CALL_NETWORK,
    traffic.TRAFFIC_DESTINATION,
    traffic.CALL_COUNT,
    traffic.CALL_DURATION,
    traffic.TOTAL_COST
FROM {{ ref('silver_trafic') }} AS traffic
LEFT JOIN {{ ref('dim_client') }} AS client
    ON traffic.CONTRACT_CLIENT = client.CONTRACT_CLIENT
LEFT JOIN {{ ref('dim_offre') }} AS offer
    ON TRIM(traffic.OFFER) = offer.OFFER_NAME
