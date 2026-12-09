-- One row per credit union per quarter. NCUA reports whole dollars.
with src as (select * from {{ source('raw', 'ncua_quarterly') }})
select
    concat('C-', {{ txt('CU_NUMBER') }})                              as institution_id,
    {{ txt('CU_NUMBER') }}                                            as ncua_charter,
    cast(concat(quarter,
         case when substr(quarter, 6, 2) in ('03', '12') then '-31' else '-30' end) as date) as quarter_end,
    cast(substr(quarter, 6, 2) as {{ dbt.type_int() }}) / 3           as quarter_num,
    {{ num('total_assets') }}                                         as total_assets_usd,
    {{ num('total_shares_deposits') }}                                as total_deposits_usd,
    {{ num('total_loans') }}                                          as total_loans_usd,
    {{ num('credit_card_loans') }}                                    as card_loans_usd,
    {{ num('unused_card_lines') }}                                    as unused_card_lines_usd,
    {{ num('card_chargeoffs_ytd') }}                                  as card_chargeoffs_ytd_usd,
    {{ num('share_drafts') }}                                         as transaction_deposits_usd,
    {{ num('share_draft_accounts') }}                                 as checking_accounts,
    {{ num('members') }}                                              as members,
    {{ num('credit_card_accounts') }}                                 as card_accounts
from src
