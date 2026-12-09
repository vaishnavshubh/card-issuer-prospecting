"""Load the raw CSVs into a local DuckDB warehouse (schema `raw`), all as text.

This mirrors cloudshell/load_bigquery.sh, which loads the same files into a
BigQuery dataset named `raw` with every column as STRING. dbt staging models
do the type casting, so both warehouses see identical inputs.
"""
import duckdb
from config import RAW, DUCKDB_PATH

TABLES = ["fdic_financials", "fdic_institutions", "ncua_quarterly",
          "ncua_institutions", "regii_exemption_list", "regii_avg_interchange",
          "frps_topline"]

con = duckdb.connect(str(DUCKDB_PATH))
con.execute("create schema if not exists raw")
for t in TABLES:
    path = (RAW / f"{t}.csv").as_posix()
    con.execute(f"create or replace table raw.{t} as "
                f"select * from read_csv('{path}', all_varchar=true, header=true)")
    n = con.execute(f"select count(*) from raw.{t}").fetchone()[0]
    print(f"raw.{t}: {n:,} rows")
con.close()
