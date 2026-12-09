select
    {{ txt('series_key') }}                          as series_key,
    {{ txt('payment_type') }}                        as payment_type,
    cast(year as {{ dbt.type_int() }})               as year,
    {{ num('number_billions') }} * 1e9               as transactions,
    {{ num('value_trillions_usd') }} * 1e12          as value_usd,
    {{ num('avg_value_usd') }}                       as avg_ticket_usd
from {{ source('raw', 'frps_topline') }}
