-- 3-year growth (Jun 2023 -> Jun 2026) and 1-year growth for the latest quarter.
{% set latest = "cast('2026-06-30' as date)" %}
with q as (select * from {{ ref('int_institution_quarter') }}),
latest as (select * from q where quarter_end = {{ latest }}),
y1 as (select * from q where quarter_end = cast('2025-06-30' as date)),
y3 as (select * from q where quarter_end = cast('2023-06-30' as date))
select
    l.institution_id,
    case when y3.card_loans_usd > 0 and l.card_loans_usd > 0
         then power(l.card_loans_usd / y3.card_loans_usd, 1.0 / 3) - 1 end           as card_loans_cagr_3y,
    case when y3.transaction_deposits_usd > 0 and l.transaction_deposits_usd > 0
         then power(l.transaction_deposits_usd / y3.transaction_deposits_usd, 1.0 / 3) - 1 end as checking_cagr_3y,
    case when y3.total_assets_usd > 0
         then power(l.total_assets_usd / y3.total_assets_usd, 1.0 / 3) - 1 end      as assets_cagr_3y,
    {{ safe_div('l.card_loans_usd', 'y1.card_loans_usd') }} - 1                      as card_loans_growth_1y
from latest l
left join y1 using (institution_id)
left join y3 using (institution_id)
