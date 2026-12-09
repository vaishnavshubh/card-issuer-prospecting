-- Transparent prospect score (0-100). Each component is a percentile rank
-- (0-1) within the scoring universe; weights come from the score_weights seed.
with base as (
    select * from {{ ref('dim_institution') }} where in_scoring_universe
),
w as (
    select
        max(case when component = 'scale' then weight end)          as w_scale,
        max(case when component = 'growth' then weight end)         as w_growth,
        max(case when component = 'reachability' then weight end)   as w_reach,
        max(case when component = 'engagement' then weight end)     as w_engage,
        max(case when component = 'credit_quality' then weight end) as w_quality
    from {{ ref('score_weights') }}
),
ranked as (
    select
        b.*,
        percent_rank() over (order by est_card_volume_usd)                   as pr_scale,
        percent_rank() over (order by coalesce(checking_cagr_3y, -1))        as pr_checking_growth,
        case when card_loans_cagr_3y is not null
             then percent_rank() over (partition by card_loans_cagr_3y is not null
                                       order by card_loans_cagr_3y) end      as pr_card_growth,
        percent_rank() over (order by coalesce(card_share_of_loans, 0))      as pr_engagement,
        case when has_credit_card_book and card_chargeoff_rate_annualized is not null
             then 1 - percent_rank() over (partition by has_credit_card_book and card_chargeoff_rate_annualized is not null
                                           order by card_chargeoff_rate_annualized) end as pr_quality
    from base b
),
scored as (
    select
        r.*,
        r.pr_scale                                                          as score_scale,
        -- institutions with no card book are scored on checking growth only
        coalesce((r.pr_card_growth + r.pr_checking_growth) / 2, r.pr_checking_growth) as score_growth,
        r.reachability                                                      as score_reachability,
        r.pr_engagement                                                     as score_engagement,
        coalesce(r.pr_quality, 0.5)                                         as score_quality,
        w.*
    from ranked r cross join w
)
select
    institution_id, institution_name, institution_type, city, state, size_tier, tier_order,
    durbin_status, total_assets_usd, card_loans_usd, transaction_deposits_usd,
    est_debit_value_usd, est_credit_value_usd, est_card_volume_usd,
    card_loans_cagr_3y, checking_cagr_3y, card_share_of_loans, card_chargeoff_rate_annualized,
    has_credit_card_book, latitude, longitude,
    score_scale, score_growth, score_reachability, score_engagement, score_quality,
    100 * (w_scale * score_scale + w_growth * score_growth + w_reach * score_reachability
           + w_engage * score_engagement + w_quality * score_quality)          as prospect_score,
    -- same score without the size-based reachability term, used to test H1 fairly
    100 * (w_scale * score_scale + w_growth * score_growth + w_engage * score_engagement
           + w_quality * score_quality) / (1 - w_reach)                         as economic_score,
    rank() over (order by w_scale * score_scale + w_growth * score_growth + w_reach * score_reachability
                 + w_engage * score_engagement + w_quality * score_quality desc) as prospect_rank
from scored
