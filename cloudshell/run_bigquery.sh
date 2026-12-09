#!/usr/bin/env bash
# Build the whole warehouse in YOUR BigQuery project from Google Cloud Shell.
#
#   1. Open https://shell.cloud.google.com (free; nothing is installed on your computer)
#   2. git clone https://github.com/vaishnavshubh/card-issuer-prospecting && cd card-issuer-prospecting
#   3. export GCP_PROJECT_ID=<your-project-id>
#   4. bash cloudshell/run_bigquery.sh
#
# Cloud Shell signs in as you, so no key file is needed. Nothing here writes
# credentials or project settings into the repository.
set -euo pipefail

: "${GCP_PROJECT_ID:?Set GCP_PROJECT_ID first: export GCP_PROJECT_ID=your-project-id}"
LOCATION=US
cd "$(dirname "$0")/.."

echo "==> Project: $GCP_PROJECT_ID"
gcloud config set project "$GCP_PROJECT_ID" >/dev/null
gcloud services enable bigquery.googleapis.com >/dev/null

echo "==> Python environment"
python3 -m venv .venv
source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo "==> Download public data (FDIC, NCUA, Federal Reserve) into data/raw/"
(cd src && python 01_download_fdic.py && python 02_download_ncua.py && python 03_download_fed.py)

echo "==> Load raw files into BigQuery dataset 'raw' (every column as STRING)"
bq --location="$LOCATION" mk -f --dataset "$GCP_PROJECT_ID:raw" >/dev/null 2>&1 || true
for f in data/raw/*.csv; do
  table=$(basename "$f" .csv)
  # schema = every header column as STRING; dbt staging models do the casting
  schema=$(head -1 "$f" | sed 's/^\xEF\xBB\xBF//' | tr -d '\r"' | sed 's/,/:STRING,/g; s/$/:STRING/')
  bq --location="$LOCATION" load --replace --source_format=CSV --skip_leading_rows=1 \
     --allow_quoted_newlines "$GCP_PROJECT_ID:raw.$table" "$f" "$schema" >/dev/null
  echo "    raw.$table loaded"
done

echo "==> dbt build on BigQuery (seeds, models, tests)"
mkdir -p "$HOME/.dbt"
# profile lives in your home folder, outside the repo
cp dbt/profiles.example.yml "$HOME/.dbt/profiles.yml"
(cd dbt && dbt build --target bigquery)

echo
echo "Done. Tables are in BigQuery datasets:"
echo "  ${GCP_PROJECT_ID}.card_prospecting_marts        (connect Looker Studio here)"
echo "  ${GCP_PROJECT_ID}.card_prospecting_staging      (views)"
echo "  ${GCP_PROJECT_ID}.card_prospecting_assumptions  (seed tables: weights, tiers, scenarios)"
