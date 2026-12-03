-- Construit la dimension des mois observés dans les faits.
WITH months AS (
    SELECT USAGE_MONTH AS MONTH_DATE FROM {{ ref('silver_data') }}
    UNION
    SELECT ACTIVATION_MONTH FROM {{ ref('silver_activations') }}
    UNION
    SELECT REFILL_MONTH FROM {{ ref('silver_refills') }}
    UNION
    SELECT TRAFFIC_MONTH FROM {{ ref('silver_trafic') }}
)
SELECT
    MONTH_DATE,
    YEAR(MONTH_DATE) AS YEAR_NUMBER,
    MONTH(MONTH_DATE) AS MONTH_NUMBER,
    MONTHNAME(MONTH_DATE) AS MONTH_NAME,
    QUARTER(MONTH_DATE) AS QUARTER_NUMBER
FROM months
WHERE MONTH_DATE IS NOT NULL
