{#- Reusable cleaning helpers, one rule each (see docs/data_profile.md). -#}

{# RAW keeps every run's rows: keep the latest copy of each primary key. #}
{% macro latest_per_key(pk) -%}
    qualify row_number() over (partition by {{ pk }} order by _loaded_at desc) = 1
{%- endmacro %}

{# TIMESTAMP_LTZ -> UTC TIMESTAMP_NTZ, so every model uses one clock. #}
{% macro to_utc(col) -%}
    convert_timezone('UTC', {{ col }})::timestamp_ntz
{%- endmacro %}

{# Hand-typed sheet timestamps: '2026-10-01 9:05:00', '2026-10-01 09:05', ... #}
{% macro parse_ts(col) -%}
    coalesce(
        try_to_timestamp_ntz(trim({{ col }}), 'YYYY-MM-DD HH24:MI:SS'),
        try_to_timestamp_ntz(trim({{ col }}), 'YYYY-MM-DD HH24:MI'),
        try_to_timestamp_ntz(trim({{ col }}), 'YYYY-MM-DD')
    )
{%- endmacro %}

{# Numbers stored as text: '12.5', ' 15 ' -> 12.50; unparseable -> null (caught by tests). #}
{% macro parse_num(col, scale=2) -%}
    try_to_decimal(trim({{ col }}), 18, {{ scale }})
{%- endmacro %}

{# Phones in 8+ formats, some with extensions: keep digits only, drop 'x1234'. #}
{% macro clean_phone(col) -%}
    nullif(regexp_replace(regexp_replace(lower({{ col }}), 'x.*$', ''), '[^0-9]', ''), '')
{%- endmacro %}

{# IDs typed as '#UPPER-UUID' in sheets -> 'upper-uuid' lower-case, no '#'. #}
{% macro clean_id(col) -%}
    nullif(lower(ltrim(trim({{ col }}), '#')), '')
{%- endmacro %}
