-- One row per active institution (filed in June 2026), with everything the
-- scoring, segment and pricing models need.
with q as (
    select * from {{ ref('int_institution_quarter') }}
    where quarter_end = cast('2026-06-30' as date)
),
names as (
    select institution_id, institution_name, city, state, holding_company,
           latitude, longitude, is_credit_card_specialist
    from {{ ref('stg_fdic__institutions') }}
    union all
    select institution_id, institution_name, city, state,
           cast(null as {{ dbt.type_string() }}), cast(null as {{ dbt.type_float() }}),
           cast(null as {{ dbt.type_float() }}), false
    from {{ ref('stg_ncua__institutions') }}
),
tiers as (select * from {{ ref('size_tiers') }})
select
    q.institution_id,
    q.institution_type,
    n.institution_name,
    n.city,
    n.state,
    n.holding_company,
    n.latitude,
    n.longitude,
    coalesce(n.is_credit_card_specialist, false)                     as is_credit_card_specialist,
    -- Reg II status from the Fed list; institutions missing from it fall back to the $10B rule
    coalesce(r.durbin_status,
             case when q.total_assets_usd >= 10000000000 then 'covered' else 'exempt' end) as durbin_status,
    case when r.durbin_status is null then 'asset rule fallback' else 'Fed exemption list' end as durbin_status_source,
    t.size_tier,
    t.tier_order,
    t.reachability,
    q.total_assets_usd,
    q.total_deposits_usd,
    q.total_loans_usd,
    q.card_loans_usd,
    q.unused_card_lines_usd,
    q.transaction_deposits_usd,
    q.deposit_accounts,
    q.checking_accounts,
    q.members,
    q.card_accounts,
    q.card_chargeoff_rate_annualized,
    q.card_share_of_loans,
    q.card_line_utilization,
    coalesce(q.card_loans_usd, 0) > 0                                as has_credit_card_book,
    g.card_loans_cagr_3y,
    g.checking_cagr_3y,
    g.assets_cagr_3y,
    g.card_loans_growth_1y,
    v.est_debit_txns,
    v.est_debit_value_usd,
    v.est_credit_value_usd,
    v.est_credit_txns,
    v.est_debit_value_usd + v.est_credit_value_usd                   as est_card_volume_usd,
    q.total_assets_usd >= {{ assumption('min_institution_assets_usd') }} as in_scoring_universe
from q
left join names n using (institution_id)
left join {{ ref('stg_fed__regii_exemption') }} r using (institution_id)
left join {{ ref('int_institution_growth') }} g using (institution_id)
left join {{ ref('int_card_volume_estimates') }} v using (institution_id)
left join tiers t
    on q.total_assets_usd >= t.min_assets_usd and q.total_assets_usd < t.max_assets_usd
