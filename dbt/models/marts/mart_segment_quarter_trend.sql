-- Quarterly trend by segment (segment = June 2026 size tier, so membership is fixed over time).
select
    quarter_end, size_tier, durbin_status, institution_type,
    count(*)                         as institutions,
    sum(total_assets_usd)            as total_assets_usd,
    sum(card_loans_usd)              as card_loans_usd,
    sum(unused_card_lines_usd)       as unused_card_lines_usd,
    sum(transaction_deposits_usd)    as transaction_deposits_usd
from {{ ref('fct_institution_quarter') }}
where size_tier is not null
group by 1, 2, 3, 4
