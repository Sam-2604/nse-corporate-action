# NSE Corporate Actions CSV Extractor

A small Python script that pulls corporate-action data (dividends, bonus, splits, buybacks, demergers, delistings, interest payments, AGMs, etc.) from NSE's public corporate-filings API for any date range and writes one CSV per category.

Built for an NBFC LAS (Loan-Against-Securities) desk that needed to scan its collateral basket for upcoming corporate events. Works as a general NSE corporate-actions dump for anyone who wants it.

## What you get

For each run, the script writes:

- One CSV per action category in `ACTIONS` (`Dividend.csv`, `Bonus.csv`, `Buyback.csv`, `Demerger.csv`, etc.)
- `All_Corporate_Actions.csv` - the unfiltered combined feed

Each row contains the symbol, series, face value, subject (NSE's free-form description), ex-date, record date, book-closure dates, no-dealing dates, company name, ISIN, and broadcast date.

See `sample_outputs/` for examples from the Jan–Mar 2026 window.

## Setup

This project depends on `NseUtility.py` - a third-party library by FabTrader that handles the cookie/header handshake needed to call NSE's API. It is not bundled here (see `TECHNICAL.md` for why). You download it directly from the author's blog.

**Step 1 — Clone this repo**
```bash
git clone <this repo>
cd corporate-actions
```

**Step 2 — Install Python dependencies**
```bash
pip install -r requirements.txt
```

**Step 3 — Download NseUtility.py**

Visit the FabTrader blog post and download `NseUtility.py`:
> https://fabtrader.in/blog/a-python-utility-to-fetch-live-data-from-nse-india-website

Place the downloaded file in the project root directory (same folder as `corporate_actions.py`).

Python 3.9+ recommended.

## Run

Defaults (last 90 days, output to `./CSV output`):

```bash
python corporate_actions.py
```

Custom date range:

```bash
python corporate_actions.py --from 01-01-2026 --to 31-03-2026
```

Custom output folder:

```bash
python corporate_actions.py --from 01-01-2026 --to 31-03-2026 --output ./my_data
```

Only the combined feed, no per-category split:

```bash
python corporate_actions.py --combined-only
```

Dates are DD-MM-YYYY. NSE rejects American format.

## Picking categories

Open `corporate_actions.py` and comment out (add `#` at line start) any category in the `ACTIONS` dict you don't want. Uncomment to enable. The defaults cover everything currently published on the NSE feed.

If NSE introduces a new action type in future, run `unique_subjects.py` to dump every distinct `subject` value over the last five years and copy any new keywords into the dict.

## How the categorisation works

NSE puts all action descriptions into a single free-form `subject` column. The script filters that column by case-insensitive substring match - `"Dividend"` matches `"Final Dividend - Rs 5/-"`, `"Interim Dividend"` matches `"Interim Dividend Rs 2.50/-"`, and so on.

**This means broad filters catch narrower ones.** `Dividend.csv` will contain every interim and special dividend too. If you need disjoint sets, deduplicate downstream by `(symbol, exDate, subject)` or use only the narrow CSVs.

## Limitations

- NSE rate-limits its public API. Long historical windows (multi-year) may fail or return partial data. Run in 3-month chunks if you need history.
- The data quality is whatever NSE publishes. Some rows have `"-"` in date columns where dates are not declared yet.
- The script does not deduplicate across the per-category CSVs (see above).
- Not affiliated with NSE. Use within their terms of service.

## Files

```
corporate_actions.py    Main script
unique_subjects.py      Keyword discovery helper
requirements.txt        Python dependencies (NseUtility downloaded separately, see Setup)
requirements-dev.txt    Adds pytest for running the test suite
tests/                  Unit tests (no network required)
versions/               Earlier iterations kept for the development story
sample_outputs/         Reference CSVs from a Jan-Mar 2026 run
TECHNICAL.md            Design decisions
```

## Running tests

```bash
pip install -r requirements-dev.txt
pytest
```

The test suite covers date validation, argument parsing, the `_fetch` wrapper's three-state return contract, and sanity checks on the category dictionary. It does not hit the NSE API and does not require `NseUtility.py` to be installed.

## Attribution

`NseUtility.py` is the work of FabTrader. This project uses it as an external dependency - it is not included in the repo. Download it from the blog post linked in the Setup section. Please review their terms before using for anything beyond personal/educational purposes.

---

<em>Built by Samarth Goradia</em>
