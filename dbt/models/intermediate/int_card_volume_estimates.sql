-- Estimated annual card volume per institution (ESTIMATES, not reported data).
-- National 2024 volumes from the Fed Payments Study are shared out by each
-- institution's share of checking balances (debit) and card loans (credit)
-- as of June 2026.
with a as (
    select assumption as key_name, cast(value as {{ dbt.type_float() }}) as value
    from {{ ref('model_assumptions') }}
),
p as (
    select
        max(case when key_name = 'national_debit_txns' then value end)        as national_debit_txns,
        max(case when key_name = 'debit_avg_ticket_usd' then value end)       as debit_ticket,
        max(case when key_name = 'national_credit_value_usd' then value end)  as national_credit_value,
        max(case when key_name = 'credit_avg_ticket_usd' then value end)      as credit_ticket
    from a
),
latest as (
    select * from {{ ref('int_institution_quarter') }}
    where quarter_end = cast('2026-06-30' as date)
),
totals as (
    select sum(coalesce(transaction_deposits_usd, 0)) as all_checking,
           sum(coalesce(card_loans_usd, 0))           as all_card_loans
    from latest
)
select
    l.institution_id,
    coalesce(l.transaction_deposits_usd, 0) / t.all_checking * p.national_debit_txns                 as est_debit_txns,
    coalesce(l.transaction_deposits_usd, 0) / t.all_checking * p.national_debit_txns * p.debit_ticket as est_debit_value_usd,
    coalesce(l.card_loans_usd, 0) / t.all_card_loans * p.national_credit_value                         as est_credit_value_usd,
    coalesce(l.card_loans_usd, 0) / t.all_card_loans * p.national_credit_value / p.credit_ticket       as est_credit_txns
from latest l cross join totals t cross join p
