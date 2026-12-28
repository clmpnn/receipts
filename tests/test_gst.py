"""The tax itself. These tests need no database."""

import pytest

from main import calculate_gst_cents


class TestTheFormula:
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
