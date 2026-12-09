"""Write dashboard-ready CSVs (outputs/dashboard/) from the dbt marts.

Looker Studio reads the same tables straight from BigQuery; these CSVs are a
fallback and the source for Tableau Public.
"""
import duckdb
from config import DUCKDB_PATH, OUTPUTS

EXTRACTS = {
    "prospects": "mart_prospect_score",
    "deal_scenarios": "mart_deal_scenarios",
    "scenario_summary": "mart_scenario_summary",
    "segment_summary": "mart_segment_summary",
    "segment_quarter_trend": "mart_segment_quarter_trend",
}
con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
OUT = OUTPUTS / "dashboard"
OUT.mkdir(parents=True, exist_ok=True)
for name, table in EXTRACTS.items():
    df = con.sql(f"select * from main_marts.{table}").df()
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g")
    print(f"{name}: {len(df):,} rows")
