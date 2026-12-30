"""Helpers for energy calculations that should not accumulate floating point errors."""

from contextlib import contextmanager
from decimal import Context, Decimal, localcontext
from typing import Iterator, Union

# Has to be the same as the precision that gsy-e sets for its markets. Otherwise the residual
# energy of an order can differ between the matching algorithm and the market.
DECIMAL_PRECISION = 12

# Rates and prices can have more digits than the market precision, therefore they are calculated
# independently of the precision of the calling service.
_PRICE_CONTEXT = Context(prec=28)


def to_decimal(value: Union[int, float, str, Decimal]) -> Decimal:
    """Convert a number to Decimal, without exposing the binary representation of floats."""
    return value if isinstance(value, Decimal) else Decimal(str(value))


@contextmanager
def decimal_precision_context() -> Iterator[Context]:
    """Use the market precision, regardless of the Decimal settings of the calling service."""
    with localcontext() as context:
        context.prec = DECIMAL_PRECISION
        yield context


def divide_to_float(
    dividend: Union[int, float, Decimal], divisor: Union[int, float, Decimal]
) -> float:
    """Divide with Decimal and return a float, also if float and Decimal numbers are mixed."""
    return float(_PRICE_CONTEXT.divide(to_decimal(dividend), to_decimal(divisor)))


def subtract_to_float(
    minuend: Union[int, float, Decimal], subtrahend: Union[int, float, Decimal]
) -> float:
    """Subtract with Decimal and return a float, also if float and Decimal numbers are mixed."""
    return float(_PRICE_CONTEXT.subtract(to_decimal(minuend), to_decimal(subtrahend)))
