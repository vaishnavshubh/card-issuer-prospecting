# Which Banks and Credit Unions Should a Card Network Sign?

**📄 Case study: https://vaishnavshubh.github.io/card-issuer-prospecting/** · **📊 [Live dashboard (Data Studio)](https://datastudio.google.com/reporting/3641876d-a56b-4fb7-b1eb-3eab1520eca4)**

A prospecting and deal-pricing tool for a payments network. It ranks 5,550 US banks and credit unions by how attractive they are as card issuers, then tests 9 deal scenarios for each one to show which offer works under which regulatory future. A partnerships team can use it to decide **who to call first and what to offer them**.

Built entirely on **real public data** from the FDIC, the NCUA and the Federal Reserve, December 2019 to June 2026.

**Shubh Vaishnav** · [LinkedIn](https://www.linkedin.com/in/shubh-vaishnav/) · [Portfolio](https://vaishnavshubh.github.io/) · shubh.vaishnav.sv@gmail.com

---

## Results at a glance

| | Result |
|---|---|
| **Where to start** | Mid-size institutions ($1B to $10B in assets) hold **241 of the top 250** prospects and grew card loans **3.1% a year**, against 1.2% for institutions under $1B |
| **How focused the list can be** | The top **20%** of reachable prospects hold **83%** of estimated card volume. About **900 names cover 80%** of the opportunity |
| **What to offer** | A standard offer works for **51%** of debit-cap-covered issuers but only **12%** of exempt issuers. Covered issuers respond to cash incentives; exempt issuers need a better interchange rate |
| **How robust the ranking is** | Across 1,000 random re-weightings of the score, the top 100 stays **73%** the same (median rank correlation **0.97**) |

## The problem in one paragraph

A card network earns fees on every purchase made with cards on its rails, so it wants more banks and credit unions to issue its cards. There are about 8,600 of them in the US, and a sales team can only pursue a few hundred. Two things make the choice hard. Institution-level card volume isn't public. And the Durbin Amendment caps debit interchange for issuers with $10B or more in assets, so large and small issuers earn very different amounts per swipe and want different deals. I combined bank and credit union call reports with Federal Reserve payments data, estimated each institution's card volume, scored every prospect, and priced each deal under three possible futures for the debit cap.

## Who this README is for

- **Business and non-technical readers:** the [case study](https://vaishnavshubh.github.io/card-issuer-prospecting/) tells the story in two minutes, the [dashboard](https://datastudio.google.com/reporting/3641876d-a56b-4fb7-b1eb-3eab1520eca4) lets you explore it, and the [pitch one-pager](docs/pitch-one-pager.md) shows what I would hand the network's partnerships lead.
- **Technical reviewers:** start with the [methodology](docs/methodology.md) (every formula and assumption), then the [code guide](#code-guide) below.

## Tech stack

| Layer | Tools |
|---|---|
| Data sources | FDIC BankFind API, NCUA 5300 call reports, Federal Reserve (Regulation II lists, average interchange, Payments Study) |
| Ingestion | **Python** (requests, pandas): scripted, re-runnable downloads |
| Warehouse | **BigQuery** (free tier) in the cloud, **DuckDB** on a laptop; the same code runs on both |
| Transformation | **dbt Core** + **SQL**: staging → intermediate → marts, assumptions stored as seeds, 15 data tests |
| Analysis | **Python** (pandas, scikit-learn, SciPy): hypothesis tests, Monte Carlo weight sensitivity, k-means check |
| Dashboard | **Data Studio** (formerly Looker Studio), reading the BigQuery marts directly |
| Automation | GitHub Actions builds and publishes the case study on every push; one-command cloud build in Google Cloud Shell |

## Approach

1. **Frame the business question:** who should the network pursue, and on what terms? Three testable hypotheses on segment, Durbin status and concentration
2. **Source the data:** bank and credit union call reports, Durbin exemption lists, national card volumes and average interchange fees, all public
3. **Unify banks and credit unions:** different regulators, field names and units (thousands vs whole dollars) mapped into one quarterly table of 8,613 active institutions
4. **Estimate what isn't public:** card volume per institution, allocated from national Fed totals by each institution's share of checking balances (debit) and card loans (credit), clearly labeled as estimates
5. **Score prospects:** five percentile-ranked components (scale 30%, growth 25%, reachability 20%, card engagement 15%, credit quality 10%) with weights kept in an editable file
6. **Price the deals:** 3 regulatory outcomes (cap stays, cap cut, cap struck down) × 3 offers (Lean, Standard, Aggressive). A deal "works" only if the issuer gains at least 3% of its card revenue after switching costs **and** the network still earns a margin
7. **Stress-test:** 1,000 random weightings, drop-one-component tests, and a k-means clustering cross-check against the size tiers
8. **Deliver:** a 4-page dashboard (prospects, segments, deal economics, program health), a case study site and a pitch one-pager

<p align="center">
  <img src="outputs/figures/volume_concentration.png" width="48%" alt="Cumulative share of card volume by prospect rank">
  <img src="outputs/figures/h2_deal_viability.png" width="48%" alt="Share of deals that work by Durbin status and scenario">
</p>

## Key findings

- **The $1B to $10B segment is the sweet spot.** These institutions are big enough to matter, grow their card books fastest, and are small enough to switch networks. On pure economics (without the reachability judgment) larger banks still score higher, so the sweet spot depends partly on how hard the largest issuers are to move. I report that openly.
- **Volume is highly concentrated.** The top 10% of institutions under $50B hold 72% of their estimated card volume, so a short, focused list beats a broad campaign.
- **One pitch doesn't fit all.** With the Standard offer, deals work for 51% of covered issuers if the cap stays, 56% if it is cut and 40% if it is struck down. For exempt issuers it is 12% in every case, rising to 46% only with a +2¢ interchange uplift.
- **Card engagement matters most to the ranking.** Removing it changes the top 100 the most (only 28% overlap), more than any other component.

## Caveats

- Network fees, incentives and contract terms are not public. The pricing model uses clearly labeled assumptions in [`dbt/seeds/`](dbt/seeds/), and changing a value and rerunning `dbt build` updates everything.
- Card volume per institution is an **estimate** from balance-sheet data, not transaction data. Commercial, custody and fintech sponsor banks hold checking balances that aren't consumer debit, so their debit volume is overstated.
- Several top-ranked banks sponsor fintech card programs, where the fintech partner often chooses the network. They need a partner-led pitch.

---

## Code guide

The pipeline runs top to bottom. Each file has a header explaining what it does and why.

### Python pipeline: [`src/`](src/)
| File | What it does |
|---|---|
| [`config.py`](src/config.py) | Shared settings: date window, paths, field lists (no secrets) |
| [`01_download_fdic.py`](src/01_download_fdic.py) | Downloads quarterly bank financials and attributes from the FDIC API |
| [`02_download_ncua.py`](src/02_download_ncua.py) | Downloads NCUA 5300 call report files and keeps the card-related accounts |
| [`03_download_fed.py`](src/03_download_fed.py) | Downloads the Regulation II exemption lists, average interchange by network and the Payments Study |
| [`04_load_duckdb.py`](src/04_load_duckdb.py) | Loads the raw files into a local DuckDB warehouse, all as text |
| [`05_analysis.py`](src/05_analysis.py) | Hypothesis tests, weight sensitivity, clustering check and figures; writes `outputs/results.json` |
| [`06_extracts.py`](src/06_extracts.py) | Writes dashboard-ready CSVs from the marts |

### SQL / dbt: [`dbt/`](dbt/)
| File | What it does |
|---|---|
| [`dbt_project.yml`](dbt/dbt_project.yml) · [`profiles.example.yml`](dbt/profiles.example.yml) | Project config and a template for local (DuckDB) and BigQuery targets |
| [`staging/`](dbt/models/staging/) | One cleaned, typed model per source: FDIC financials and institutions, NCUA quarterly and institutions, Fed exemption list, interchange and Payments Study |
| [`int_institution_quarter.sql`](dbt/models/intermediate/int_institution_quarter.sql) | Banks and credit unions in one schema: one row per institution per quarter |
| [`int_institution_growth.sql`](dbt/models/intermediate/int_institution_growth.sql) | 3-year growth of card loans and checking balances |
| [`int_card_volume_estimates.sql`](dbt/models/intermediate/int_card_volume_estimates.sql) | Estimated debit and credit card volume per institution |
| [`mart_prospect_score.sql`](dbt/models/marts/mart_prospect_score.sql) | The prospect score, rank, size tier and Durbin status for 5,550 institutions |
| [`mart_deal_scenarios.sql`](dbt/models/marts/mart_deal_scenarios.sql) | Issuer gain and network margin for every prospect × 9 scenarios |
| [`mart_scenario_summary.sql`](dbt/models/marts/mart_scenario_summary.sql) · [`mart_segment_summary.sql`](dbt/models/marts/mart_segment_summary.sql) · [`mart_segment_quarter_trend.sql`](dbt/models/marts/mart_segment_quarter_trend.sql) | Summaries and trends for the dashboard |
| [`dim_institution.sql`](dbt/models/marts/dim_institution.sql) · [`fct_institution_quarter.sql`](dbt/models/marts/fct_institution_quarter.sql) | Institution dimension and quarterly fact table |
| [`seeds/`](dbt/seeds/) | Score weights, size tiers, pricing scenarios and every model assumption, each labeled with its source |
| [`tests/`](dbt/tests/) | Custom tests: weights sum to one; the covered debit fee matches the Fed's 2024 average |

### Cloud build, outputs and site
| File | What it does |
|---|---|
| [`cloudshell/run_bigquery.sh`](cloudshell/run_bigquery.sh) | One-command build in Google Cloud Shell: download, load to BigQuery, `dbt build` |
| [`outputs/`](outputs/) | Results JSON, tables, figures and dashboard CSVs |
| [`docs/`](docs/) | [Methodology](docs/methodology.md), [dashboard spec](docs/dashboard-spec.md), [pitch one-pager](docs/pitch-one-pager.md) |
| [`data/SOURCES.md`](data/SOURCES.md) | Source URLs and download dates (raw data is downloaded, never committed) |
| [`.github/workflows/pages.yml`](.github/workflows/pages.yml) · [`site/build_page.py`](site/build_page.py) | Builds the case study from `outputs/results.json` and publishes it to GitHub Pages |

## Run it

**On a laptop (DuckDB, about 22 MB of data):**
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp dbt/profiles.example.yml ~/.dbt/profiles.yml
cd src && python 01_download_fdic.py && python 02_download_ncua.py && python 03_download_fed.py && python 04_load_duckdb.py
cd ../dbt && dbt build
cd ../src && python 05_analysis.py && python 06_extracts.py
```

**On BigQuery (Google Cloud Shell, no key file needed):**
```bash
git clone https://github.com/vaishnavshubh/card-issuer-prospecting && cd card-issuer-prospecting
export GCP_PROJECT_ID=<your-project-id>
bash cloudshell/run_bigquery.sh
```
A full build stays well inside BigQuery's free tier, and the dbt profile caps any single query at 1 GB billed.
