# Data sources

All sources are public and free. Downloaded 9 December 2026 by the scripts in `src/`.

| Source | URL | What we use | Terms |
|---|---|---|---|
| FDIC BankFind Suite API: financials | https://api.fdic.gov/banks/financials | Quarterly bank financials Dec 2019 to Jun 2026: `ASSET`, `DEP`, `LNLSGR`, `LNCRCD` (credit card loans), `UCCRCD` (unused card lines), `DRCRCD` (card charge-offs, YTD), `TRN` (transaction deposits), `DEPSMB`/`DEPLGB` (deposit account counts). Thousands of dollars. | US government public data |
| FDIC BankFind Suite API: institutions | https://api.fdic.gov/banks/institutions | Name, city, state, holding company, latitude/longitude | US government public data |
| NCUA 5300 call report quarterly files | https://ncua.gov/analysis/credit-union-corporate-call-report-data/quarterly-data | Accounts 010 (assets), 018 (shares and deposits), 025B (loans), 083 (members), 902 (share drafts), 396 (credit card loans), 452 (share draft accounts), 812 (unused card lines), 993 (card accounts), 680 (card charge-offs, YTD). Whole dollars. Latest file: June 2026. | US government public data |
| Federal Reserve Reg II small-issuer exemption lists | https://www.federalreserve.gov/paymentsystems/regii-interchange-fee-standards.htm | Exempt / not exempt status by issuer, with FDIC and NCUA IDs. Revised 27 May 2026, assets as of 31 Dec 2025. | US government public data |
| Federal Reserve average debit interchange fee by network | https://www.federalreserve.gov/paymentsystems/regii-average-interchange-fee.htm | Average fee per transaction for covered and exempt issuers, 2015 to 2024 | US government public data |
| Federal Reserve Payments Study, top-line volumes CY2015-2024 | https://www.federalreserve.gov/paymentsystems/frps_cy2015_24_topline.htm | National debit and credit card transactions and values, 2024 | US government public data |

Context (not loaded as data): Reg II litigation status and the Fed's October 2023 proposal to lower the cap to 14.4 cents plus 4 basis points (not finalized as of December 2026) set the three regulatory scenarios.
