"""
Tests for corporate_actions.py — pure logic only.

These tests do not require NseUtility to be installed and do not hit the
NSE API. They cover date validation, argument parsing, the _fetch wrapper's
three-state return contract, and sanity checks on the ACTIONS dict.

Run with:    pytest
             pytest -v          (verbose)
             pytest -x          (stop on first failure)
"""

import argparse
import os
import sys
from unittest.mock import MagicMock

import pandas as pd
import pytest

# Make the project root importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from corporate_actions import ACTIONS, _fetch, _parse_args, _valid_date


# ---------------------------------------------------------------------------
# _valid_date
# ---------------------------------------------------------------------------

class TestValidDate:
    def test_accepts_standard_date(self):
        assert _valid_date("01-01-2026") == "01-01-2026"

    def test_accepts_end_of_month(self):
        assert _valid_date("31-03-2026") == "31-03-2026"

    def test_accepts_leap_day(self):
        assert _valid_date("29-02-2024") == "29-02-2024"

    def test_rejects_wrong_format(self):
        with pytest.raises(argparse.ArgumentTypeError):
            _valid_date("2026-01-01")

    def test_rejects_us_format(self):
        with pytest.raises(argparse.ArgumentTypeError):
            _valid_date("01/01/2026")

    def test_rejects_impossible_day(self):
        with pytest.raises(argparse.ArgumentTypeError):
            _valid_date("32-01-2026")

    def test_rejects_impossible_month(self):
        with pytest.raises(argparse.ArgumentTypeError):
            _valid_date("01-13-2026")

    def test_rejects_non_leap_feb_29(self):
        with pytest.raises(argparse.ArgumentTypeError):
            _valid_date("29-02-2025")

    def test_rejects_non_date_string(self):
        with pytest.raises(argparse.ArgumentTypeError):
            _valid_date("hello")


# ---------------------------------------------------------------------------
# _parse_args
# ---------------------------------------------------------------------------

class TestParseArgs:
    def test_defaults_present(self):
        args = _parse_args([])
        assert args.from_date is not None
        assert args.to_date is not None
        assert args.combined_only is False

    def test_custom_date_range(self):
        args = _parse_args(["--from", "01-01-2026", "--to", "31-03-2026"])
        assert args.from_date == "01-01-2026"
        assert args.to_date == "31-03-2026"

    def test_combined_only_flag(self):
        args = _parse_args(["--combined-only"])
        assert args.combined_only is True

    def test_custom_output_path(self):
        args = _parse_args(["--output", "/tmp/custom_path"])
        assert args.output == "/tmp/custom_path"

    def test_bad_date_format_exits(self):
        # argparse calls sys.exit on type-validation failure
        with pytest.raises(SystemExit):
            _parse_args(["--from", "not-a-date"])


# ---------------------------------------------------------------------------
# _fetch — three-state return contract
# ---------------------------------------------------------------------------

class TestFetch:
    def test_returns_negative_one_when_api_returns_none(self, tmp_path):
        """NseUtility returns None on internal failure (rate-limit, session expiry)."""
        mock_nse = MagicMock()
        mock_nse.get_corporate_action.return_value = None

        result = _fetch(mock_nse, "Test", "kw", "01-01-2026", "31-03-2026", str(tmp_path))
        assert result == -1
        assert not (tmp_path / "Test.csv").exists()

    def test_returns_zero_when_dataframe_empty(self, tmp_path):
        """Legitimately no actions in the date window."""
        mock_nse = MagicMock()
        mock_nse.get_corporate_action.return_value = pd.DataFrame()

        result = _fetch(mock_nse, "Test", "kw", "01-01-2026", "31-03-2026", str(tmp_path))
        assert result == 0
        assert not (tmp_path / "Test.csv").exists()

    def test_returns_row_count_and_writes_csv(self, tmp_path):
        mock_nse = MagicMock()
        mock_df = pd.DataFrame({
            "symbol": ["RELIANCE", "TCS"],
            "subject": ["Dividend Rs 5/-", "Dividend Rs 10/-"],
        })
        mock_nse.get_corporate_action.return_value = mock_df

        result = _fetch(mock_nse, "Dividend", "Dividend",
                        "01-01-2026", "31-03-2026", str(tmp_path))
        assert result == 2

        written = tmp_path / "Dividend.csv"
        assert written.exists()
        read_back = pd.read_csv(written)
        assert len(read_back) == 2
        assert list(read_back["symbol"]) == ["RELIANCE", "TCS"]

    def test_returns_negative_one_on_unexpected_exception(self, tmp_path):
        """Network error or other exception inside NseUtility's bare except."""
        mock_nse = MagicMock()
        mock_nse.get_corporate_action.side_effect = RuntimeError("connection lost")

        result = _fetch(mock_nse, "Test", "kw", "01-01-2026", "31-03-2026", str(tmp_path))
        assert result == -1

    def test_passes_keyword_through_to_nse_utility(self, tmp_path):
        mock_nse = MagicMock()
        mock_nse.get_corporate_action.return_value = pd.DataFrame()

        _fetch(mock_nse, "Bonus", "Bonus", "01-01-2026", "31-03-2026", str(tmp_path))
        mock_nse.get_corporate_action.assert_called_once_with(
            "01-01-2026", "31-03-2026", "Bonus"
        )


# ---------------------------------------------------------------------------
# ACTIONS dict sanity
# ---------------------------------------------------------------------------

class TestActionsDict:
    def test_not_empty(self):
        assert len(ACTIONS) > 0

    def test_four_core_categories_present(self):
        """These four are what NseUtility's docstring documents — we must cover them."""
        for required in ("Bonus", "Dividend", "Buyback", "Face_Value_Split"):
            assert required in ACTIONS, f"Missing core category: {required}"

    def test_labels_are_filename_safe(self):
        """Labels become filenames — no spaces, slashes, or path separators."""
        for label in ACTIONS.keys():
            assert " " not in label, f"Label '{label}' contains a space"
            assert "/" not in label and "\\" not in label, \
                f"Label '{label}' contains a path separator"

    def test_keywords_are_nonempty_strings(self):
        for label, keyword in ACTIONS.items():
            assert isinstance(keyword, str), f"{label}: keyword is not a string"
            assert keyword.strip(), f"{label}: keyword is empty"
