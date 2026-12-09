-- One row per segment: size tier x Durbin status x institution type.
select
    size_tier, tier_order, durbin_status, institution_type,
    count(*)                                         as institutions,
    sum(total_assets_usd)                            as total_assets_usd,
    sum(card_loans_usd)                              as card_loans_usd,
    sum(est_card_volume_usd)                         as est_card_volume_usd,
    avg(prospect_score)                              as avg_prospect_score,
    avg(economic_score)                              as avg_economic_score,
    avg(card_loans_cagr_3y)                          as avg_card_loans_cagr_3y,
    avg(checking_cagr_3y)                            as avg_checking_cagr_3y,
    avg(case when has_credit_card_book then 1.0 else 0.0 end) as share_with_card_book,
    sum(case when prospect_rank <= 250 then 1 else 0 end)     as in_top_250
from {{ ref('mart_prospect_score') }}
group by 1, 2, 3, 4
