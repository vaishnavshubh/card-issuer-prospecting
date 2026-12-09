{# Cross-warehouse helpers so the same models run on DuckDB and BigQuery. #}

{% macro num(col) -%}
    {{ dbt.safe_cast(col, dbt.type_float()) }}
{%- endmacro %}

{% macro txt(col) -%}
    nullif(trim({{ dbt.safe_cast(col, dbt.type_string()) }}), '')
{%- endmacro %}

{% macro safe_div(n, d) -%}
    ({{ n }}) / nullif({{ d }}, 0)
{%- endmacro %}

{# Put custom schemas next to the target schema: card_prospecting_marts, etc. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}
    {%- else -%}{{ target.schema }}_{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
