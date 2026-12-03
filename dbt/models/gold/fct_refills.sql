-- Relie les recharges aux dimensions étoile.
SELECT
    refill.SOURCE_ID,
    client.CLIENT_KEY,
    offer.OFFER_KEY,
    refill.REFILL_MONTH AS MONTH_DATE,
    refill.REFILL_TYPE,
    refill.REFILL_COUNT,
    refill.REFILL_AMOUNT,
    refill.REFILL_BONUS_AMOUNT
FROM {{ ref('silver_refills') }} AS refill
LEFT JOIN {{ ref('dim_client') }} AS client
    ON refill.CONTRACT_CLIENT = client.CONTRACT_CLIENT
LEFT JOIN {{ ref('dim_offre') }} AS offer
    ON TRIM(refill.COMMERCIAL_OFFER) = offer.OFFER_NAME
