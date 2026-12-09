# Dashboard spec (Looker Studio)

**Audience:** a payments network's partnerships lead and their sales team.
**Data source:** BigQuery dataset `card_prospecting_marts` (or the CSVs in `outputs/dashboard/` as a fallback).
**Story order:** where is the opportunity → who exactly → what will it take → how will we know it is working.

## Page 1. Prospect pipeline
*Question: which institutions should we call first?*
- Source: `mart_prospect_score`
- Scorecards: Prospects scored (`COUNT(institution_id)`), Top-250 estimated volume (`SUM(est_card_volume_usd)` filtered to `prospect_rank <= 250`), Median assets of top 250.
- Geo chart (US states): `state`, metric `COUNT` of institutions with `prospect_rank <= 250`.
- Table (sorted by `prospect_rank`): rank, name, type, state, size tier, Durbin status, assets, est. card volume, card-loan CAGR, checking CAGR, score. Heatmap on score.
- Filters: size tier, Durbin status, institution type, state, score range slider.

## Page 2. Segment comparison
*Question: which segment deserves the first sales motion?*
- Source: `mart_segment_summary`
- Bar chart: `avg_prospect_score` and `avg_economic_score` by `size_tier` (sort by `tier_order`), breakdown by `durbin_status`.
- Bar chart: `est_card_volume_usd` by size tier (shows concentration in large tiers).
- Table: institutions, share with card book, average card-loan CAGR, in_top_250.
- Trend (source `mart_segment_quarter_trend`): `SUM(card_loans_usd)` by `quarter_end`, breakdown by size tier; add a calculated field `card_loans_index = card_loans_usd / card_loans_usd at 2019-12-31` (or show raw values).

## Page 3. Pricing scenario explorer
*Question: what deal terms work for both sides, and how does the Durbin ruling change that?*
- Source: `mart_scenario_summary`
- Controls: drop-downs for `regulatory_scenario` and `deal_offer`; filter `tier_order` between 2 and 4 by default.
- Scorecards: deals that work (`SUM(deals_that_work)`), share that work (`SUM(deals_that_work) / SUM(institutions)`), network margin from working deals (`SUM(network_margin_from_working_deals_usd)`), incentive as % of issuer interchange (`SUM(network_incentive_usd) / SUM(issuer_interchange_usd)`).
- Clustered bar: share that work by `durbin_status`, one bar per `regulatory_scenario`.
- Drill table (source `mart_deal_scenarios`): institution, scenario, issuer interchange, incentive, uplift, migration cost, issuer net gain, network margin, `deal_works_for_both`.
- Label on page: "All fees, incentives and costs are assumptions from dbt/seeds; card volumes are estimates."

## Page 4. Program health (for issuers already signed)
*Question: is a signed issuer's program working?* Designed KPIs (network-internal data, not public):

| KPI | Formula | Watch for |
|---|---|---|
| Active card rate | cards with ≥1 purchase in 90 days / cards issued | below 60% after month 6 |
| Spend per active card | purchase value / active cards (monthly) | flat or falling vs pre-migration |
| Volume retention | post-migration monthly volume / pre-migration baseline | below 95% at month 3 |
| Authorization approval rate | approved / attempted authorizations | below issuer's prior network |
| Fraud loss rate (bps) | fraud losses / purchase value × 10,000 | above network average |
| Incentive payback | cumulative network margin / incentives paid | below 1.0 at deal midpoint |

Public proxies already in the data for credit unions: card accounts (Acct 993), card loans per account, card-line utilization and charge-off rate (`fct_institution_quarter`).

## Calculated fields (Looker Studio)
- `Share that work` = `SUM(deals_that_work) / SUM(institutions)`
- `Volume ($B)` = `SUM(est_card_volume_usd) / 1e9`
- `Top 250 flag` = `CASE WHEN prospect_rank <= 250 THEN "Top 250" ELSE "Other" END`
