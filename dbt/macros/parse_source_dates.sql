{% macro parse_source_month(value) -%}
COALESCE(
    TRY_TO_DATE('01/' || NULLIF({{ value }}::VARCHAR, ''), 'DD/MM/YYYY'),
    TRY_TO_DATE(NULLIF({{ value }}::VARCHAR, ''), 'YYYY-MM-DD'),
    TRY_TO_TIMESTAMP_NTZ(NULLIF({{ value }}::VARCHAR, ''))::DATE,
    DATEADD(
        DAY,
        TRY_TO_NUMBER(NULLIF({{ value }}::VARCHAR, '')),
        '1970-01-01'::DATE
    )
)
{%- endmacro %}

{% macro parse_source_timestamp(value) -%}
CASE
    WHEN ABS(TRY_TO_NUMBER(NULLIF({{ value }}::VARCHAR, ''))) >= 100000000000000
        THEN TO_TIMESTAMP_NTZ(TRY_TO_NUMBER({{ value }}::VARCHAR), 6)
    WHEN ABS(TRY_TO_NUMBER(NULLIF({{ value }}::VARCHAR, ''))) >= 100000000000
        THEN TO_TIMESTAMP_NTZ(TRY_TO_NUMBER({{ value }}::VARCHAR), 3)
    ELSE COALESCE(
        TRY_TO_TIMESTAMP_NTZ({{ value }}::VARCHAR, 'DD/MM/YYYY HH24:MI:SS'),
        TRY_TO_TIMESTAMP_NTZ({{ value }}::VARCHAR, 'DD/MM/YYYY'),
        TRY_TO_TIMESTAMP_NTZ({{ value }}::VARCHAR)
    )
END
{%- endmacro %}
