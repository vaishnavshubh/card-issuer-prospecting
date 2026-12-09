# Methodology

## 1. Question and hypotheses

A payments network wants US banks and credit unions to issue cards on its rails. Which institutions are the best prospects, and what deal terms work for both sides?

- **H1:** Mid-size issuers ($1B to $10B in assets) with growing card books are the most attractive segment: large enough to matter, small enough to switch.
- **H2:** Durbin-exempt issuers (under $10B including affiliates) respond to network offers differently from covered issuers, which changes the best pitch.
- **H3:** A small share of prospects holds most of the reachable card volume.

## 2. Data and the unified schema

Banks (FDIC) and credit unions (NCUA) are aligned into one row per institution per quarter (`int_institution_quarter`), December 2019 to June 2026:

| Unified field | Banks (FDIC) | Credit unions (NCUA) |
|---|---|---|
| total_assets_usd | `ASSET` × 1,000 | Acct 010 |
| total_deposits_usd | `DEP` × 1,000 | Acct 018 |
| total_loans_usd | `LNLSGR` × 1,000 | Acct 025B |
| card_loans_usd | `LNCRCD` × 1,000 | Acct 396 |
| unused_card_lines_usd | `UCCRCD` × 1,000 | Acct 812 |
| card_chargeoffs_ytd_usd | `DRCRCD` × 1,000 | Acct 680 |
| transaction_deposits_usd (checking) | `TRN` × 1,000 | Acct 902 (share drafts) |
| account counts | `DEPSMB` + `DEPLGB` (all deposit accounts) | Acct 452 (checking), 083 (members), 993 (card accounts) |

Durbin status comes from the Federal Reserve's 2026 Regulation II exemption list, joined on FDIC certificate and NCUA charter numbers. The 41 active institutions missing from the list fall back to the $10B asset rule and are flagged (`durbin_status_source`).

The active universe is the 8,613 institutions that filed for June 2026 (4,314 banks, 4,299 credit unions). The scoring universe keeps the 5,550 with at least $100M in assets.

## 3. Card volume estimates (labeled ESTIMATES)

Institution-level card transaction volume is not public. National 2024 volumes from the Federal Reserve Payments Study are shared out by balance-sheet share as of June 2026:

- Debit: 99.3B non-prepaid debit transactions × institution's share of all checking balances; value = transactions × $43.71 average ticket.
- Credit: $6.17T general-purpose credit value × institution's share of all credit card loans.

Known biases: checking balances at commercial, custody and fintech-sponsor banks include business and program money, so their debit volume is overstated; card loans understate volume for transactor-heavy portfolios.

## 4. Prospect score

Five components, each a percentile rank (0 to 1) within the scoring universe, weighted by `dbt/seeds/score_weights.csv`:

| Component | Weight | Definition |
|---|---|---|
| Scale | 0.30 | Estimated debit + credit card volume |
| Growth | 0.25 | Average of the percentile ranks of 3-year card-loan CAGR and 3-year checking CAGR (checking only if no card book) |
| Reachability | 0.20 | Size-tier value from `size_tiers.csv`: 1.0 for $1B-$10B down to 0.05 above $250B (assumption) |
| Engagement | 0.15 | Card loans as a share of total loans |
| Credit quality | 0.10 | 1 minus the percentile rank of the annualized card charge-off rate (0.5 if no card book) |

`prospect_score = 100 × Σ weight × component`. An `economic_score` drops reachability and rescales, so H1 can be tested without the size assumption doing the work.

**Sensitivity:** 1,000 random weight vectors drawn from a Dirichlet centred on the chosen weights (concentration 20). Median overlap of the top 100 with the base top 100 = 73% (10th percentile 50%); median Spearman rank correlation = 0.97. Dropping one component at a time shows engagement matters most (top-100 overlap falls to 28% without it). Full table: `outputs/tables/weight_sensitivity_drop_one.csv`.

**Clustering check:** k-means (k = 6) on log assets, log volume, card share and both growth rates. Adjusted Rand index against the rules-based size tiers = 0.39: clusters largely follow size, with separate clusters for fast-growing and card-heavy institutions. Crosstab: `outputs/tables/cluster_vs_size_tier.csv`.

## 5. Deal economics

For each prospect and each of 9 scenarios (3 regulatory outcomes × 3 deal offers), per year:

- Issuer debit interchange = est. debit transactions × fee per transaction (covered or exempt, from the scenario)
- Issuer credit interchange = est. credit value × 2.0% (assumption)
- Network incentive = debit value × incentive rate + credit value × incentive rate
- Interchange uplift (exempt issuers only) = debit transactions × uplift per transaction
- Issuer migration cost per year = ($250k fixed + $4 per card reissued) / 5-year deal
- Network fee revenue = debit value × 0.13% + credit value × 0.14%; network cost = volume × 0.04%
- **Issuer net gain** = incentive + uplift − migration cost per year
- **Network margin** = fee revenue − cost − incentive
- **Deal works for both** = issuer net gain ≥ 3% of the issuer's card interchange revenue (switching hurdle) and network margin > 0

| Regulatory scenario | Covered debit fee | Basis |
|---|---|---|
| Cap stays (21¢ + 5bp) | 23¢ | Fed 2024 average, all networks (a dbt test checks this against the Fed file) |
| Cap cut to 14.4¢ + 4bp | 17.4¢ | Fed October 2023 proposal: 14.4¢ + 4bp × $43.71 + 1.3¢ fraud adjustment |
| Cap struck down | 37¢ | ASSUMPTION: halfway back to the exempt average |

Exempt fee = 51¢ (Fed 2024 average). Deal offers: Lean (2bp incentive, no uplift), Standard (4bp, +1¢ exempt interchange), Aggressive (6bp, +2¢).

Every assumption lives in `dbt/seeds/model_assumptions.csv` and `pricing_scenarios.csv`; change a value and rerun `dbt build`.

## 6. Results against the hypotheses

- **H1: partly supported.** $1B-$10B institutions hold 241 of the top 250 prospects and grew card loans 3.1% a year (median) against 1.2% for institutions under $1B. On pure economics (no reachability term) larger institutions still score higher (median 70.9 vs 64.1), so the "sweet spot" depends on the judgment that the largest issuers are hard to move.
- **H2: supported.** With the Standard offer, deals work for 51% of covered issuers ($250M-$50B) if the cap stays, 56% if it is cut and 40% if it is struck down. For exempt issuers the share is 12% under every regulatory outcome; it reaches 46% only with the +2¢ interchange uplift. Covered issuers buy incentives; exempt issuers buy interchange.
- **H3: supported.** Among the 5,495 institutions under $50B, the top 10% hold 72% and the top 20% hold 83% of estimated card volume; 915 institutions cover 80%.

## 7. Limitations

- Card volumes are estimates; network terms are assumptions. The model ranks and compares; it does not forecast a real contract.
- The Durbin list reflects December 2025 assets; status can change yearly.
- Several top-ranked banks are sponsor banks for fintech card programs, where the fintech partner often chooses the network. They are real prospects but need a partner-led pitch.
