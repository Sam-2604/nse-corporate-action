"""
Discovery helper: dumps every unique value in the NSE 'subject' column over
a long date range. This is how the category keyword list in
corporate_actions.py was built. Run this once if NSE introduces new
action types; copy the new keywords into the ACTIONS dict.
"""

import os
import sys
from datetime import datetime, timedelta

import pandas as pd  # noqa: F401


def _import_nse_utility():
    try:
        import NseUtility  # type: ignore
        return NseUtility
    except ImportError:
        sys.exit(
            "ERROR: NseUtility.py not found. Download from:\n"
            "https://fabtrader.in/blog/a-python-utility-to-fetch-live-data-from-nse-india-website"
        )

# Default window: last 5 calendar years.
DEFAULT_FROM = (datetime.now() - timedelta(days=5 * 365)).strftime("%d-%m-%Y")
DEFAULT_TO   = datetime.now().strftime("%d-%m-%Y")

OUTPUT_FOLDER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "CSV output"
)


def main(from_date: str = DEFAULT_FROM, to_date: str = DEFAULT_TO) -> None:
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    NseUtility = _import_nse_utility()
    nse = NseUtility.NseUtils()

    all_actions = nse.get_corporate_action(from_date, to_date)
    if all_actions is None or all_actions.empty:
        print("No data returned. NSE may be rate-limiting or the range is empty.")
        return

    subjects = (
        all_actions["subject"]
        .dropna()
        .drop_duplicates()
        .sort_values()
        .to_frame(name="Subject_Keywords")
    )
    out = os.path.join(OUTPUT_FOLDER, "all_subject_keywords.csv")
    subjects.to_csv(out, index=False)
    print(f"Saved {len(subjects)} unique subjects to {out}")


if __name__ == "__main__":
    main()
