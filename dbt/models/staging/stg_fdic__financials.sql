-- One row per bank per quarter. FDIC reports dollars in thousands: convert to dollars.
with src as (select * from {{ source('raw', 'fdic_financials') }})
select
    concat('B-', {{ txt('CERT') }})                                   as institution_id,
    {{ txt('CERT') }}                                                 as fdic_cert,
    cast(concat(substr(REPDTE, 1, 4), '-', substr(REPDTE, 5, 2), '-', substr(REPDTE, 7, 2)) as date) as quarter_end,
    cast(substr(REPDTE, 5, 2) as {{ dbt.type_int() }}) / 3            as quarter_num,
    {{ num('ASSET') }}  * 1000                                        as total_assets_usd,
    {{ num('DEP') }}    * 1000                                        as total_deposits_usd,
    {{ num('LNLSGR') }} * 1000                                        as total_loans_usd,
    {{ num('LNCRCD') }} * 1000                                        as card_loans_usd,
    {{ num('UCCRCD') }} * 1000                                        as unused_card_lines_usd,
    {{ num('DRCRCD') }} * 1000                                        as card_chargeoffs_ytd_usd,
    {{ num('TRN') }}    * 1000                                        as transaction_deposits_usd,
    {{ num('DEPSMB') }} + coalesce({{ num('DEPLGB') }}, 0)            as deposit_accounts,
    {{ num('NUMEMP') }}                                               as employees
from src
