-- Deal economics per prospect under 9 scenarios (3 regulatory x 3 deal offers).
-- All rates and costs are labeled assumptions from seeds; card volumes are estimates.
with p as (select * from {{ ref('mart_prospect_score') }}),
d as (
    select institution_id, checking_accounts, deposit_accounts, card_accounts
    from {{ ref('dim_institution') }}
),
s as (select * from {{ ref('pricing_scenarios') }}),
calc as (
    select
        p.institution_id, p.institution_name, p.institution_type, p.state, p.size_tier,
        p.tier_order, p.durbin_status, p.prospect_score, p.prospect_rank,
        s.scenario_id, s.regulatory_scenario, s.deal_offer,
        p.est_debit_value_usd, p.est_credit_value_usd,
        p.est_debit_value_usd / {{ assumption('debit_avg_ticket_usd') }}           as est_debit_txns,
        case when p.durbin_status = 'covered' then s.covered_debit_fee_usd
             else s.exempt_debit_fee_usd end                                        as debit_fee_per_txn_usd,
        s.incentive_rate_debit, s.incentive_rate_credit,
        -- exempt issuers can be offered a higher network-set interchange rate; covered issuers cannot
        case when p.durbin_status = 'exempt' then s.exempt_fee_uplift_usd else 0 end as debit_fee_uplift_per_txn_usd,
        -- cards to reissue: CU card accounts plus debit cards per checking account
        -- (banks: deposit accounts as the closest public count)
        coalesce(d.card_accounts, 0)
          + coalesce(d.checking_accounts, d.deposit_accounts, 0) * {{ assumption('cards_per_checking_account') }} as est_cards
    from p
    join d using (institution_id)
    cross join s
),
econ as (
    select
        c.*,
        c.est_debit_txns * c.debit_fee_per_txn_usd                                 as issuer_debit_interchange_usd,
        c.est_credit_value_usd * {{ assumption('credit_interchange_rate') }}       as issuer_credit_interchange_usd,
        c.est_debit_value_usd * c.incentive_rate_debit
          + c.est_credit_value_usd * c.incentive_rate_credit                       as network_incentive_usd,
        c.est_debit_txns * c.debit_fee_uplift_per_txn_usd                          as issuer_interchange_uplift_usd,
        c.est_debit_value_usd * {{ assumption('network_fee_rate_debit') }}
          + c.est_credit_value_usd * {{ assumption('network_fee_rate_credit') }}   as network_fee_revenue_usd,
        (c.est_debit_value_usd + c.est_credit_value_usd) * {{ assumption('network_cost_rate') }} as network_cost_usd,
        ({{ assumption('migration_cost_fixed_usd') }}
          + c.est_cards * {{ assumption('migration_cost_per_card_usd') }})
          / {{ assumption('deal_years') }}                                         as issuer_migration_cost_per_year_usd
    from calc c
),
final as (
    select
        e.*,
        issuer_debit_interchange_usd + issuer_credit_interchange_usd               as issuer_interchange_usd,
        network_incentive_usd + issuer_interchange_uplift_usd
          - issuer_migration_cost_per_year_usd                                     as issuer_net_gain_usd,
        network_fee_revenue_usd - network_cost_usd - network_incentive_usd        as network_margin_usd
    from econ e
)
select
    f.*,
    {{ safe_div('issuer_net_gain_usd', 'issuer_interchange_usd') }}               as issuer_revenue_lift_pct,
    {{ safe_div('network_incentive_usd', 'issuer_interchange_usd') }}             as incentive_pct_of_interchange,
    coalesce({{ safe_div('issuer_net_gain_usd', 'issuer_interchange_usd') }}, 0) >= {{ assumption('switching_hurdle_pct') }}
      and network_margin_usd > 0                                                  as deal_works_for_both
from final f
