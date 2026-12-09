-- Banks and credit unions in one schema: one row per institution per quarter.
with banks as (
    select institution_id, 'Bank' as institution_type, quarter_end, quarter_num,
           total_assets_usd, total_deposits_usd, total_loans_usd, card_loans_usd,
           unused_card_lines_usd, card_chargeoffs_ytd_usd, transaction_deposits_usd,
           deposit_accounts,
           cast(null as {{ dbt.type_float() }}) as checking_accounts,
           cast(null as {{ dbt.type_float() }}) as members,
           cast(null as {{ dbt.type_float() }}) as card_accounts
    from {{ ref('stg_fdic__financials') }}
),
credit_unions as (
    select institution_id, 'Credit union' as institution_type, quarter_end, quarter_num,
           total_assets_usd, total_deposits_usd, total_loans_usd, card_loans_usd,
           unused_card_lines_usd, card_chargeoffs_ytd_usd, transaction_deposits_usd,
           cast(null as {{ dbt.type_float() }}) as deposit_accounts,
           checking_accounts, members, card_accounts
    from {{ ref('stg_ncua__quarterly') }}
)
select
    *,
    -- year-to-date charge-offs scaled to a full year
    {{ safe_div('card_chargeoffs_ytd_usd * 4 / quarter_num', 'card_loans_usd') }} as card_chargeoff_rate_annualized,
    {{ safe_div('card_loans_usd', 'total_loans_usd') }}                            as card_share_of_loans,
    {{ safe_div('card_loans_usd', 'card_loans_usd + unused_card_lines_usd') }}     as card_line_utilization
from (select * from banks union all select * from credit_unions) u
