# Card Issuer Prospecting: which banks and credit unions should a payments network sign?

**Business question.** A payments network (or card platform) wants more US banks and credit unions to issue cards on its rails. Which of the roughly 8,600 institutions are the best prospects, and what deal terms make economic sense for both sides?

**Answer in one paragraph.** Mid-size institutions with $1B to $10B in assets are the place to start: they hold 241 of the top 250 prospects, grow their card books more than twice as fast as smaller institutions, and are small enough to switch networks. Prospects are highly concentrated: the top 20% of reachable institutions hold about 83% of their estimated card volume, so a focused list of about 900 names covers 80% of the opportunity. The pitch must differ by Durbin status. Debit-cap-covered issuers respond to cash incentives (and more so if the Fed cuts the cap), while Durbin-exempt issuers barely move for incentives alone and need a better interchange rate. Every pricing input is a labeled, adjustable assumption.

- **Case study:** https://vaishnavshubh.github.io/card-issuer-prospecting/
- **Dashboard:** [Live Data Studio dashboard](https://datastudio.google.com/reporting/3641876d-a56b-4fb7-b1eb-3eab1520eca4) on the BigQuery marts
- **Methodology:** [docs/methodology.md](docs/methodology.md) · **Dashboard spec:** [docs/dashboard-spec.md](docs/dashboard-spec.md) · **Pitch one-pager:** [docs/pitch-one-pager.md](docs/pitch-one-pager.md)

## Stack

| Layer | Tool | Why |
|---|---|---|
| Ingest | Python (`src/01-03`) | Scripted downloads from FDIC, NCUA and the Federal Reserve; raw data never committed |
| Warehouse | BigQuery (free tier) and DuckDB (local test) | Same dbt models run on both |
| Transform | dbt Core | Staging, intermediate and mart models; seeds hold every weight and assumption; 15 data tests |
| Analysis | Python (`src/05`) | Hypothesis tests, weight sensitivity (1,000 random weightings), k-means check |
| Dashboard | Looker Studio | Reads the BigQuery marts directly |
| Publish | GitHub Actions + Pages | Case study rebuilt from committed results |

## Data (all public)

FDIC BankFind Suite API (bank financials), NCUA 5300 call reports (credit unions), Federal Reserve Regulation II exemption list and average debit interchange by network, and the Federal Reserve Payments Study. Window: December 2019 to June 2026. Details, URLs and download dates in [data/SOURCES.md](data/SOURCES.md).

## How to run

**Locally (DuckDB):**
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
The data is about 22 MB, so a full build stays well inside BigQuery's free tier. The dbt profile caps any single query at 1 GB billed.

## Repo layout

```
src/            download, load, analysis and extract scripts (numbered)
dbt/            dbt project: models/{staging,intermediate,marts}, seeds/, tests/
cloudshell/     one-command BigQuery build
outputs/        dashboard CSVs, figures, tables, results.json
docs/           methodology, dashboard spec, pitch one-pager
site/           case-study page builder (GitHub Pages)
company-notes/  company-specific angles
```

## Caveats

- Network fees, incentives and contract terms are not public. The pricing model uses labeled assumptions in `dbt/seeds/`.
- Card volume per institution is **estimated** from balance-sheet data (checking balances for debit, card loans for credit), not transaction data.
- Banks report checking balances that include business accounts, so debit volume is overstated for commercial and custody banks.
