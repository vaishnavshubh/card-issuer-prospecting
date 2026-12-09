-- Scenario results rolled up by segment, for the pricing scenario explorer.
select
    scenario_id, regulatory_scenario, deal_offer, size_tier, tier_order, durbin_status,
    count(*)                                                     as institutions,
    sum(case when deal_works_for_both then 1 else 0 end)         as deals_that_work,
    sum(issuer_interchange_usd)                                  as issuer_interchange_usd,
    sum(network_incentive_usd)                                   as network_incentive_usd,
    sum(network_margin_usd)                                      as network_margin_usd,
    sum(case when deal_works_for_both then network_margin_usd else 0 end) as network_margin_from_working_deals_usd,
    -- weighted ratios (sum over sum): a simple average is dominated by tiny issuers
    sum(network_incentive_usd) / nullif(sum(issuer_interchange_usd), 0)  as incentive_pct_of_interchange,
    sum(issuer_net_gain_usd) / nullif(sum(issuer_interchange_usd), 0)    as issuer_revenue_lift_pct,
    sum(issuer_net_gain_usd)                                     as issuer_net_gain_usd,
    sum(issuer_interchange_uplift_usd)                           as issuer_interchange_uplift_usd
from {{ ref('mart_deal_scenarios') }}
group by 1, 2, 3, 4, 5, 6
