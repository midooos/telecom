-- Couvre les clients PARC et les contrats observés dans les faits.
WITH contracts AS (
    SELECT CONTRACT_CLIENT FROM {{ ref('silver_clients') }}
    UNION
    SELECT CONTRACT_CLIENT FROM {{ ref('silver_data') }}
    UNION
    SELECT CONTRACT_CLIENT FROM {{ ref('silver_activations') }}
    UNION
    SELECT CONTRACT_CLIENT FROM {{ ref('silver_refills') }}
    UNION
    SELECT CONTRACT_CLIENT FROM {{ ref('silver_trafic') }}
)
SELECT
    SHA2(contracts.CONTRACT_CLIENT, 256) AS CLIENT_KEY,
    contracts.CONTRACT_CLIENT,
    clients.COMMERCIAL_OFFER,
    clients.CUSTOMER_SEGMENT,
    clients.ACTIVATION_TIMESTAMP,
    clients.STATUS,
    clients.LAST_ACTIVATION_MONTH,
    clients.LAST_ACTIVATION_OFFER,
    clients.LAST_USSD_SERVICE_CODE,
    clients.LAST_USSD_SERVICE,
    clients.LAST_USSD_OPTION,
    clients.LAST_ACTIVATION_COUNT,
    clients.LAST_ACTIVATION_COST
FROM contracts
LEFT JOIN {{ ref('silver_clients') }} AS clients
    ON contracts.CONTRACT_CLIENT = clients.CONTRACT_CLIENT
