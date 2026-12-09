"""Download Federal Reserve Regulation II and Payments Study files.

- Reg II small-issuer exemption lists (who is covered by the debit cap):
  https://www.federalreserve.gov/paymentsystems/regii-interchange-fee-standards.htm
- Average debit interchange fee by network (covered vs exempt):
  https://www.federalreserve.gov/paymentsystems/regii-average-interchange-fee.htm
- Federal Reserve Payments Study, national top-line volumes CY2015-2024:
  https://www.federalreserve.gov/paymentsystems/frps_cy2015_24_topline.htm
"""
import io
import re
import pandas as pd
import requests
from config import RAW, FED, USER_AGENT

H = {"User-Agent": USER_AGENT}


def get(url):
    r = requests.get(url, headers=H, timeout=120)
    r.raise_for_status()
    return r


def exemption_lists():
    frames = []
    for name in ["Exempt", "NonExempt"]:
        r = get(f"{FED}/files/RegII_SmallIssuerExemption_{name}.csv")
        frames.append(pd.read_csv(io.BytesIO(r.content), dtype=str, encoding="utf-8-sig"))
    df = pd.concat(frames, ignore_index=True)
    df.columns = [c.strip().lower() for c in df.columns]
    df.to_csv(RAW / "regii_exemption_list.csv", index=False)
    print(f"Reg II list: {len(df):,} issuers")


def avg_interchange():
    """Tidy average debit interchange by network and year (2015 onward).

    The CSV has one 14-column block per year: exempt (5 cols), covered (5),
    all transactions (3). Row labels carry footnote digits, which we strip.
    """
    raw = pd.read_csv(io.BytesIO(get(f"{FED}/files/Avg_IF_by_PCN.csv").content),
                      header=None, dtype=str, encoding="latin-1")
    header = raw.iloc[1]
    starts = [i for i, v in header.items()
              if isinstance(v, str) and re.match(r"^\d{4}$", v.strip())]

    def num(x):
        x = str(x).replace("$", "").replace("%", "").replace(",", "").strip()
        try:
            return float(x)
        except ValueError:
            return None

    rows = []
    for i in range(4, len(raw)):
        label = str(raw.iat[i, 0])
        if label == "nan" or label.startswith(("Note", "Footnotes")) or re.match(r"^\d", label):
            continue
        name = re.sub(r"\d+$", "", label.strip())
        for s in starts:
            year = int(header[s].strip())
            if year < 2015:
                continue
            v = [num(x) for x in raw.iloc[i, s: s + 13].tolist()]
            rows.append({
                "year": year, "network": name,
                "exempt_share_txn_pct": v[0], "exempt_avg_txn_usd": v[2],
                "exempt_avg_fee_usd": v[3], "exempt_fee_pct_of_value": v[4],
                "covered_share_txn_pct": v[5], "covered_avg_txn_usd": v[7],
                "covered_avg_fee_usd": v[8], "covered_fee_pct_of_value": v[9],
                "all_avg_txn_usd": v[10], "all_avg_fee_usd": v[11],
            })
    out = pd.DataFrame(rows).dropna(subset=["all_avg_fee_usd"])
    out.to_csv(RAW / "regii_avg_interchange.csv", index=False)
    print(out[out.year == 2024].to_string(index=False))


def payments_study():
    t = pd.read_html(io.StringIO(get(f"{FED}/frps_cy2015_24_topline.htm").text))[0]
    t.columns = [" ".join(dict.fromkeys(str(x) for x in c)).strip() for c in t.columns]
    t = t.rename(columns={t.columns[0]: "payment_type"})
    # Some labels repeat under different parents ("General purpose" appears under
    # prepaid debit and under credit), so build a unique key from the parent.
    parents = {"Debit cards": "debit", "Prepaid": "debit_prepaid", "Credit cards": "credit",
               "Automated clearinghouse (ACH)": "ach", "Network": "ach_network",
               "On-us": None, "Checks": "checks", "Additional estimates": "other"}
    keys, parent = [], "total"
    for label in t["payment_type"]:
        if label in parents and parents[label] is not None:
            parent = parents[label]
            keys.append(parent)
        elif label in ("Total", "Cards"):
            keys.append(label.lower())
        else:
            keys.append(f"{parent}__{label.lower().replace(' ', '_').replace('(', '').replace(')', '')}")
    t["series_key"] = keys
    rows = []
    for _, r in t.iterrows():
        for year in [2015, 2018, 2021, 2024]:
            def pick(word):
                col = next(c for c in t.columns if c.startswith(str(year)) and word in c)
                return pd.to_numeric(r[col], errors="coerce")
            rows.append({"series_key": r["series_key"], "payment_type": r["payment_type"], "year": year,
                         "number_billions": pick("Number"),
                         "value_trillions_usd": pick("Value"),
                         "avg_value_usd": pick("Average")})
    out = pd.DataFrame(rows)
    out.to_csv(RAW / "frps_topline.csv", index=False)
    print(out[out.year == 2024].to_string(index=False))


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    exemption_lists()
    avg_interchange()
    payments_study()
