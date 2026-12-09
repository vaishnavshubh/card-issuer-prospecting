"""Download NCUA 5300 call report files and keep the card-related accounts.

Source: https://ncua.gov/analysis/credit-union-corporate-call-report-data/quarterly-data
Dollar fields are reported in whole dollars.
"""
import io
import zipfile
import pandas as pd
import requests
from config import RAW, QUARTERS, NCUA_ZIP, USER_AGENT

# account -> (file, our column name)
ACCOUNTS = {
    "ACCT_010": ("FS220.txt", "total_assets"),
    "ACCT_018": ("FS220.txt", "total_shares_deposits"),
    "ACCT_025B": ("FS220.txt", "total_loans"),
    "ACCT_083": ("FS220.txt", "members"),
    "ACCT_902": ("FS220.txt", "share_drafts"),           # checking balances
    "ACCT_396": ("FS220A.txt", "credit_card_loans"),
    "ACCT_452": ("FS220A.txt", "share_draft_accounts"),  # checking accounts
    "ACCT_812": ("FS220B.txt", "unused_card_lines"),
    "ACCT_993": ("FS220B.txt", "credit_card_accounts"),
    "ACCT_680": ("FS220B.txt", "card_chargeoffs_ytd"),
}
FOICU_COLS = ["CU_NUMBER", "CU_NAME", "CITY", "STATE", "RSSD", "CU_TYPE"]


def read_txt(zf, name):
    member = next(n for n in zf.namelist() if n.lower().endswith(name.lower()))
    df = pd.read_csv(io.BytesIO(zf.read(member)), dtype=str, encoding="latin-1",
                     low_memory=False)
    df.columns = [c.upper() for c in df.columns]
    return df


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    frames, names = [], []
    for q in QUARTERS:
        r = requests.get(NCUA_ZIP.format(q=q), timeout=300,
                         headers={"User-Agent": "card-issuer-prospecting research script"})
        r.raise_for_status()
        zf = zipfile.ZipFile(io.BytesIO(r.content))
        base = read_txt(zf, "FOICU.txt")[FOICU_COLS]
        out = base[["CU_NUMBER"]].copy()
        for f in sorted({f for f, _ in ACCOUNTS.values()}):
            df = read_txt(zf, f)
            keep = [a for a, (ff, _) in ACCOUNTS.items() if ff == f]
            out = out.merge(df[["CU_NUMBER"] + keep], on="CU_NUMBER", how="left")
        out = out.rename(columns={a: c for a, (_, c) in ACCOUNTS.items()})
        out.insert(1, "quarter", q)
        frames.append(out)
        base.insert(1, "quarter", q)
        names.append(base)
        print(f"NCUA {q}: {len(out):,} credit unions")
    pd.concat(frames).to_csv(RAW / "ncua_quarterly.csv", index=False)
    # latest name/location per credit union
    pd.concat(names).drop_duplicates("CU_NUMBER", keep="last") \
        .to_csv(RAW / "ncua_institutions.csv", index=False)


if __name__ == "__main__":
    main()
