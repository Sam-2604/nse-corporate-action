# Sample Outputs

CSVs from a run with `--from 01-01-2026 --to 31-03-2026`. Included as a reference for what the script produces without requiring you to hit the NSE API.

| File | Rows | Notes |
|---|---|---|
| `All_Corporate_Actions.csv` | ~ | Unfiltered combined feed |
| `Dividend.csv` | ~ | Broad filter — includes Interim and Special dividends (see README "Category overlap") |
| `Interim_Dividend.csv` | ~ | Subset of Dividend |
| `Special_Dividend.csv` | ~ | Subset of Dividend |
| `Bonus.csv` | ~ | Bonus issues |
| `Face_Value_Split.csv` | ~ | Stock splits / sub-divisions |
| `Rights.csv` | ~ | Rights issues |
| `Buyback.csv` | ~ | Share buybacks |
| `Demerger.csv` | ~ | Corporate demergers |
| `Distribution.csv` | ~ | InvIT/REIT/debt distributions |
| `Interest_Payment.csv` | ~ | Bond/NCD coupons |

Columns in each file: `symbol, series, ind, faceVal, subject, exDate, recDate, bcStartDate, bcEndDate, ndStartDate, comp, isin, ndEndDate, caBroadcastDate`. `"-"` in date columns means the date is not yet declared.
