"""The tax itself. These tests need no database."""

import datetime as dt

import pytest

from main import calculate_gst_cents, gst_rate_on


class TestTheFormulaAt9Percent:
    def test_exact_division(self):
        """1090 x 9 / 109 is exactly 90."""
        assert calculate_gst_cents(1090) == 90

    def test_standard_retail_rounding(self):
        """2500 x 9 / 109 = 206.42, so 206. Taking 9% of 2500 would give 225."""
        assert calculate_gst_cents(2500) == 206

    def test_just_below_half_a_cent_rounds_down(self):
        """6 x 9 / 109 = 0.495"""
        assert calculate_gst_cents(6) == 0

    def test_just_above_half_a_cent_rounds_up(self):
        """7 x 9 / 109 = 0.578"""
        assert calculate_gst_cents(7) == 1

    def test_odd_cents_rounding_boundary_low(self):
        """105 x 9 / 109 = 8.670"""
        assert calculate_gst_cents(105) == 9

    def test_odd_cents_rounding_boundary_high(self):
        """115 x 9 / 109 = 9.495, so the same tax as for 105 cents."""
        assert calculate_gst_cents(115) == 9

    def test_single_cent(self):
        """1 x 9 / 109 = 0.083"""
        assert calculate_gst_cents(1) == 0

    def test_zero_amount(self):
        assert calculate_gst_cents(0) == 0

    def test_large_enterprise_amount(self):
        """$100,000.00 holds $8,256.88."""
        assert calculate_gst_cents(10_000_000) == 825_688

    def test_zero_rated_item_flag(self):
        assert calculate_gst_cents(2500, is_zero_rated=True) == 0
        assert calculate_gst_cents(10_000_000, is_zero_rated=True) == 0

    def test_negative_amount_raises_value_error(self):
        with pytest.raises(ValueError, match="Amount cannot be negative"):
            calculate_gst_cents(-500)


@pytest.mark.parametrize(
    ("day", "rate"),
    [
        # The first and the last day of every rate, from the table by IRAS
        ("1994-04-01", 3),
        ("2002-12-31", 3),
        ("2003-01-01", 4),
        ("2003-12-31", 4),
        ("2004-01-01", 5),
        ("2007-06-30", 5),
        ("2007-07-01", 7),
        ("2022-12-31", 7),
        ("2023-01-01", 8),
        ("2023-12-31", 8),
        ("2024-01-01", 9),
        ("2026-12-28", 9),
    ],
)
def test_the_rate_of_a_day(day, rate):
    assert gst_rate_on(dt.date.fromisoformat(day)) == rate


def test_there_was_no_gst_before_april_1994():
    with pytest.raises(ValueError, match="no GST before April 1, 1994"):
        gst_rate_on(dt.date(1994, 3, 31))


@pytest.mark.parametrize(
    ("rate", "gst"),
    [(3, 73), (4, 96), (5, 119), (7, 164), (8, 185), (9, 206)],
)
def test_the_tax_inside_25_dollars_at_every_rate(rate, gst):
    """At 8%, for example: 2500 x 8 / 108 = 185.19"""
    assert calculate_gst_cents(2500, rate=rate) == gst


def test_exactly_half_a_cent_rounds_up():
    """At 9%, a total in whole cents never holds exactly half a cent of tax. At the 4%
    of 2003 it can: 13 x 4 / 104 = 0.5. Python's own rounding would make that 0.
    """
    assert calculate_gst_cents(13, rate=4) == 1
