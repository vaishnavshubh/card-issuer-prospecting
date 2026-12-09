{# Read one numeric assumption from the model_assumptions seed. #}
{% macro assumption(name) -%}
    (select cast(value as {{ dbt.type_float() }}) from {{ ref('model_assumptions') }} where assumption = '{{ name }}')
{%- endmacro %}
