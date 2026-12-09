# Data dictionary: outputs/dashboard/

The same tables live in BigQuery dataset `card_prospecting_marts`. Dollar amounts are US dollars. "est_" fields are ESTIMATES; scenario fields depend on labeled assumptions in `dbt/seeds/`.

## prospects.csv (mart_prospect_score): one row per scored institution (assets ≥ $100M)
| Column | Meaning |
|---|---|
| institution_id | `B-<FDIC cert>` or `C-<NCUA charter>` |
| institution_name, institution_type, city, state | Identity (type = Bank or Credit union) |
| size_tier, tier_order | Asset band (June 2026) and its sort order |
| durbin_status | covered / exempt under Regulation II (Fed 2026 list) |
| total_assets_usd, card_loans_usd, transaction_deposits_usd | June 2026 balances |
| est_debit_value_usd, est_credit_value_usd, est_card_volume_usd | Estimated annual purchase volume |
| card_loans_cagr_3y, checking_cagr_3y | Annual growth, June 2023 to June 2026 |
| card_share_of_loans | Card loans / total loans |
| card_chargeoff_rate_annualized | Card charge-offs (YTD, annualized) / card loans |
| has_credit_card_book | Card loans > 0 |
| latitude, longitude | Bank head office (banks only) |
| score_scale … score_quality | Component scores, 0-1 |
| prospect_score | Weighted score, 0-100 |
| economic_score | Score without the reachability term, rescaled to 0-100 |
| prospect_rank | 1 = best prospect |

## deal_scenarios.csv (mart_deal_scenarios): one row per prospect per scenario (9 scenarios)
| Column | Meaning |
|---|---|
| scenario_id, regulatory_scenario, deal_offer | A/B/C = cap stays / cut / struck down; 1/2/3 = Lean / Standard / Aggressive |
| debit_fee_per_txn_usd | Interchange per debit transaction in the scenario |
| debit_fee_uplift_per_txn_usd | Extra interchange offered (exempt issuers only) |
| est_debit_txns, est_cards | Estimated yearly debit transactions and cards to reissue |
| issuer_debit_interchange_usd, issuer_credit_interchange_usd, issuer_interchange_usd | Issuer's yearly interchange revenue |
| network_incentive_usd | Yearly incentive paid by the network |
| issuer_interchange_uplift_usd | Yearly extra interchange from the uplift |
| issuer_migration_cost_per_year_usd | One-time switching cost spread over the deal term |
| network_fee_revenue_usd, network_cost_usd | Network's yearly fees and processing cost |
| issuer_net_gain_usd | incentive + uplift − migration cost per year |
| network_margin_usd | fee revenue − cost − incentive |
| issuer_revenue_lift_pct | issuer_net_gain / issuer_interchange |
| deal_works_for_both | lift ≥ 3% hurdle and network margin > 0 |

## scenario_summary.csv (mart_scenario_summary): scenario × size tier × Durbin status
Counts, sums of the dollar fields above, `deals_that_work`, `network_margin_from_working_deals_usd`, and weighted ratios `incentive_pct_of_interchange` and `issuer_revenue_lift_pct`.

## segment_summary.csv (mart_segment_summary): size tier × Durbin status × institution type
Institutions, total assets, card loans, estimated volume, average scores and growth, share with a card book, count in the top 250.

## segment_quarter_trend.csv (mart_segment_quarter_trend): quarter × segment, Dec 2019 to Jun 2026
Institutions, total assets, card loans, unused card lines, checking balances. Segment membership is fixed at June 2026.
