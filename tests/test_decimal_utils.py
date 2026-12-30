# pylint: disable=missing-function-docstring
"""Tests for the decimal_utils module."""

from decimal import Decimal, getcontext

import pytest

from gsy_framework.decimal_utils import DECIMAL_PRECISION, decimal_precision_context, to_decimal


class TestDecimalUtils:
    """Test the Decimal helpers."""

    @staticmethod
    @pytest.mark.parametrize(
        "value, expected",
        [
            (0.1, Decimal("0.1")),
            (3, Decimal("3")),
            ("0.25", Decimal("0.25")),
            (1e-8, Decimal("0.00000001")),
        ],
    )
    def test_to_decimal_keeps_the_decimal_representation(value, expected):
        assert to_decimal(value) == expected

    @staticmethod
    def test_to_decimal_does_not_alter_decimals():
        value = Decimal("0.123456789012345678")
        assert to_decimal(value) is value

    @staticmethod
    def test_decimal_precision_context_only_applies_inside_the_context():
        original_precision = getcontext().prec
        with decimal_precision_context():
            assert getcontext().prec == DECIMAL_PRECISION
            assert Decimal(1) / Decimal(3) == Decimal("0.333333333333")
        assert getcontext().prec == original_precision
