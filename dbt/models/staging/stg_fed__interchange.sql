select
    cast(year as {{ dbt.type_int() }})       as year,
    {{ txt('network') }}                     as network,
    {{ num('exempt_avg_fee_usd') }}          as exempt_avg_fee_usd,
    {{ num('exempt_avg_txn_usd') }}          as exempt_avg_txn_usd,
    {{ num('covered_avg_fee_usd') }}         as covered_avg_fee_usd,
    {{ num('covered_avg_txn_usd') }}         as covered_avg_txn_usd,
    {{ num('exempt_share_txn_pct') }} / 100  as exempt_share_of_txns,
    {{ num('all_avg_fee_usd') }}             as all_avg_fee_usd,
    {{ num('all_avg_txn_usd') }}             as all_avg_txn_usd
from {{ source('raw', 'regii_avg_interchange') }}
