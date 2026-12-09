"""Download FDIC bank financials (quarterly) and institution attributes.

Source: FDIC BankFind Suite API, https://api.fdic.gov/banks (no key needed).
Dollar fields are reported in thousands of dollars.
"""
import time
import pandas as pd
import requests
from config import RAW, QUARTERS, FDIC_API, USER_AGENT

FIN_FIELDS = [
    "CERT", "REPDTE", "ASSET", "DEP", "LNLSGR", "LNCRCD", "UCCRCD",
    "DRCRCD", "CRCRCD", "TRN", "DEPSMB", "DEPLGB", "NUMEMP", "ISERCHG",
]
INST_FIELDS = [
    "CERT", "NAME", "CITY", "STALP", "STNAME", "BKCLASS", "ACTIVE",
    "RSSDHCR", "NAMEHCR", "FED_RSSD", "LATITUDE", "LONGITUDE", "WEBADDR",
    "SPECGRPN", "INSTCRCD",
]
LIMIT = 10000
session = requests.Session()
session.headers["User-Agent"] = USER_AGENT


def get(endpoint, params):
    for attempt in range(5):
        r = session.get(f"{FDIC_API}/{endpoint}", params=params, timeout=120)
        if r.ok:
            return r.json()
        time.sleep(2 ** attempt)
    r.raise_for_status()


def fetch_all(endpoint, filters, fields):
    rows, offset = [], 0
    while True:
        js = get(endpoint, {"filters": filters, "fields": ",".join(fields),
                            "limit": LIMIT, "offset": offset, "format": "json"})
        batch = [d["data"] for d in js["data"]]
        rows += batch
        offset += LIMIT
        if offset >= js["meta"]["total"] or not batch:
            return rows


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    frames = []
    for q in QUARTERS:
        repdte = q.replace("-", "") + ("31" if q.endswith(("03", "12")) else "30")
        rows = fetch_all("financials", f"REPDTE:{repdte}", FIN_FIELDS)
        print(f"FDIC {q}: {len(rows):,} banks")
        frames.append(pd.DataFrame(rows))
    fin = pd.concat(frames, ignore_index=True)[FIN_FIELDS]
    fin.to_csv(RAW / "fdic_financials.csv", index=False)

    # Attributes for every institution that appears in the window
    inst = pd.DataFrame(fetch_all("institutions", "*:*", INST_FIELDS))[INST_FIELDS]
    inst = inst[inst["CERT"].isin(fin["CERT"].unique())]
    inst.to_csv(RAW / "fdic_institutions.csv", index=False)
    print(f"Saved {len(fin):,} bank-quarters and {len(inst):,} institutions")


if __name__ == "__main__":
    main()
