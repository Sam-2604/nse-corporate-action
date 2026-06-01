"""
==========================================================================
  NSE Corporate Actions CSV Extractor
==========================================================================

WHAT IT DOES
  Fetches corporate actions (dividends, bonus, splits, buybacks, demergers,
  delistings, etc.) from the NSE corporate filings API for a given date
  range and saves each category to a separate CSV.

HOW TO RUN
  Simple   :  python corporate_actions.py
              (defaults: last 90 days, ./CSV output)

  Custom   :  python corporate_actions.py --from 01-01-2026 --to 31-03-2026
              python corporate_actions.py --from 01-01-2026 --to 31-03-2026 --output ./my_data
              python corporate_actions.py --combined-only

  Or edit the DEFAULT_* values below if you prefer not to type flags.

CATEGORY OVERLAP (read once)
  NSE puts everything into one free-form 'subject' column. We split it by
  substring match, so the broad filter "Dividend" also matches "Interim
  Dividend" and "Special Dividend". The narrow filters produce subsets.
  If you need disjoint sets, deduplicate downstream by (symbol, exDate,
  subject).
==========================================================================
"""

import argparse
import os
import sys
from datetime import datetime, timedelta

import pandas as pd  # noqa: F401  (kept; NseUtility returns DataFrames)


def _import_nse_utility():
    """Lazy import so `--help` and unit tests work without the dependency."""
    try:
        import NseUtility  # type: ignore
        return NseUtility
    except ImportError:
        sys.exit(
            "ERROR: NseUtility.py not found.\n"
            "  This project depends on a third-party library by FabTrader.\n"
            "  Download NseUtility.py from:\n"
            "  https://fabtrader.in/blog/a-python-utility-to-fetch-live-data-from-nse-india-website\n"
            "  Then place it in this directory alongside corporate_actions.py."
        )


# ======================= DEFAULTS ========================================
# Leave as None to use a rolling 90-day window ending today.
DEFAULT_FROM_DATE = None      # e.g. "01-01-2026"
DEFAULT_TO_DATE   = None      # e.g. "31-03-2026"
DEFAULT_OUTPUT    = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "CSV output"
)
# ========================================================================


# Action categories. Comment out (add '#') any line you don't need.
# Key = output filename (without .csv). Value = substring matched against
# the NSE 'subject' column (case-insensitive).
ACTIONS = {
    # --- DIVIDENDS ---
    "Dividend":               "Dividend",
    "Interim_Dividend":       "Interim Dividend",
    "Special_Dividend":       "Special Dividend",

    # --- SHARE STRUCTURE ---
    "Bonus":                  "Bonus",
    "Face_Value_Split":       "Split",
    "Rights":                 "Rights",
    "Consolidation":          "Consolidation",

    # --- CORPORATE RESTRUCTURING ---
    "Buyback":                "Buy Back",
    "Demerger":               "Demerger",
    "Amalgamation":           "Amalgamation",
    "Scheme_of_Arrangement":  "Scheme",
    "Capital_Reduction":      "Capital Reduction",
    "Delisting":              "Delisting",

    # --- DEBT / FIXED INCOME ---
    "Distribution":           "Distribution",
    "Interest_Payment":       "Interest Payment",
    "Redemption":             "Redemption",

    # --- MEETINGS ---
    "AGM":                    "Annual General Meeting",
    "EGM":                    "Extra",
}


def _valid_date(s: str) -> str:
    try:
        datetime.strptime(s, "%d-%m-%Y")
        return s
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"Date '{s}' is not in DD-MM-YYYY format (e.g. 01-04-2026)"
        )


def _parse_args(argv=None) -> argparse.Namespace:
    today = datetime.now()
    default_from = DEFAULT_FROM_DATE or (today - timedelta(days=90)).strftime("%d-%m-%Y")
    default_to   = DEFAULT_TO_DATE   or today.strftime("%d-%m-%Y")

    p = argparse.ArgumentParser(
        description="Extract NSE corporate actions and save to CSV.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--from", dest="from_date", type=_valid_date, default=default_from,
                   help=f"Start date DD-MM-YYYY (default: {default_from})")
    p.add_argument("--to", dest="to_date", type=_valid_date, default=default_to,
                   help=f"End date DD-MM-YYYY (default: {default_to})")
    p.add_argument("--output", dest="output", default=DEFAULT_OUTPUT,
                   help=f"Output folder (default: {DEFAULT_OUTPUT})")
    p.add_argument("--combined-only", action="store_true",
                   help="Skip per-category CSVs; only write All_Corporate_Actions.csv")
    return p.parse_args(argv)


def _fetch(nse, label: str, keyword, from_date: str,
           to_date: str, output: str) -> int:
    """Fetch one category and save. Returns rows saved, or -1 on failure."""
    try:
        df = nse.get_corporate_action(from_date, to_date, keyword)
    except Exception as e:
        print(f"  ERROR  {label}: unexpected exception: {e}")
        return -1

    # NseUtility swallows internal errors and returns None.
    if df is None:
        print(f"  ERROR  {label}: NSE request failed "
              f"(rate-limit, session expiry, or bad date range)")
        return -1

    if df.empty:
        print(f"  Empty  {label}: no data in window")
        return 0

    path = os.path.join(output, f"{label}.csv")
    df.to_csv(path, index=False)
    print(f"  Saved  {label}: {len(df)} rows")
    return len(df)


def main() -> None:
    args = _parse_args()

    d_from = datetime.strptime(args.from_date, "%d-%m-%Y")
    d_to   = datetime.strptime(args.to_date,   "%d-%m-%Y")
    if d_from > d_to:
        sys.exit(f"ERROR: from-date ({args.from_date}) is after "
                 f"to-date ({args.to_date}).")

    os.makedirs(args.output, exist_ok=True)

    NseUtility = _import_nse_utility()
    print("Connecting to NSE...")
    nse = NseUtility.NseUtils()
    print("Connected.\n")

    print("=" * 60)
    print(f"  Date Range : {args.from_date} -> {args.to_date}")
    print(f"  Output     : {args.output}")
    print("=" * 60)

    files_written = 0

    if not args.combined_only:
        for label, keyword in ACTIONS.items():
            if _fetch(nse, label, keyword, args.from_date, args.to_date, args.output) > 0:
                files_written += 1

    print("\nFetching all actions combined (unfiltered)...")
    if _fetch(nse, "All_Corporate_Actions", None, args.from_date, args.to_date, args.output) > 0:
        files_written += 1

    print("\n" + "=" * 60)
    print(f"  Done. {files_written} CSV file(s) written to {args.output}")
    print("=" * 60)


if __name__ == "__main__":
    main()
