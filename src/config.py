"""Shared settings for the pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
DUCKDB_PATH = ROOT / "data" / "warehouse.duckdb"

# Quarter-ends in the study window: Dec 2019 (pre-COVID) to Jun 2026
# (latest quarter published by both FDIC and NCUA as of Dec 2026).
def quarter_ends(start=(2019, 12), end=(2026, 6)):
    y, m = start
    out = []
    while (y, m) <= end:
        out.append(f"{y}-{m:02d}")
        m += 3
        if m > 12:
            y, m = y + 1, 3
    return out

QUARTERS = quarter_ends()

FDIC_API = "https://api.fdic.gov/banks"
NCUA_ZIP = "https://ncua.gov/files/publications/analysis/call-report-data-{q}.zip"
FED = "https://www.federalreserve.gov/paymentsystems"
USER_AGENT = "card-issuer-prospecting research script"
