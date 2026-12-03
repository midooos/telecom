-- Regroupe les libellés d'offre observés sans normalisation métier.
WITH offers AS (
    SELECT COMMERCIAL_OFFER AS OFFER_NAME FROM {{ ref('silver_clients') }}
    UNION
    SELECT OFFER FROM {{ ref('silver_data') }}
    UNION
    SELECT OFFER FROM {{ ref('silver_activations') }}
    UNION
    SELECT COMMERCIAL_OFFER FROM {{ ref('silver_refills') }}
    UNION
    SELECT OFFER FROM {{ ref('silver_trafic') }}
)
SELECT
    SHA2(TRIM(OFFER_NAME), 256) AS OFFER_KEY,
    TRIM(OFFER_NAME) AS OFFER_NAME
FROM offers
WHERE NULLIF(TRIM(OFFER_NAME), '') IS NOT NULL
