"""Helpers for energy calculations that should not accumulate floating point errors."""

from contextlib import contextmanager
from decimal import Context, Decimal, localcontext
from typing import Iterator, Union

# Has to be the same as the precision that gsy-e sets for its markets. Otherwise the residual
# energy of an order can differ between the matching algorithm and the market.
DECIMAL_PRECISION = 12


def to_decimal(value: Union[int, float, str, Decimal]) -> Decimal:
    """Convert a number to Decimal, without exposing the binary representation of floats."""
    return value if isinstance(value, Decimal) else Decimal(str(value))


@contextmanager
def decimal_precision_context() -> Iterator[Context]:
    """Use the market precision, regardless of the Decimal settings of the calling service."""
    with localcontext() as context:
        context.prec = DECIMAL_PRECISION
        yield context
