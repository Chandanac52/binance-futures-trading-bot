"""
Input validation for order parameters.
All validation is centralised here so CLI and any future UI share the same rules.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


class ValidationError(ValueError):
    """Raised when user-supplied order parameters fail validation."""


def validate_symbol(symbol: str) -> str:
    """Return uppercased symbol or raise ValidationError."""
    s = symbol.strip().upper()
    if not s or not s.isalpha():
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Must be alphabetic (e.g. BTCUSDT)."
        )
    return s


def validate_side(side: str) -> str:
    """Return uppercased side or raise ValidationError."""
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Choose from: {', '.join(sorted(VALID_SIDES))}."
        )
    return s


def validate_order_type(order_type: str) -> str:
    """Return uppercased order type or raise ValidationError."""
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Choose from: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return t


def validate_quantity(quantity: str | float) -> Decimal:
    """Return a positive Decimal quantity or raise ValidationError."""
    try:
        q = Decimal(str(quantity))
    except InvalidOperation:
        raise ValidationError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if q <= 0:
        raise ValidationError(f"Quantity must be greater than zero, got {q}.")
    return q


def validate_price(price: str | float | None, order_type: str) -> Decimal | None:
    """
    Validate price field.
    - LIMIT orders require a positive price.
    - MARKET orders must not supply a price.
    - STOP_MARKET requires a stop price (handled separately; price here is None).
    """
    ot = order_type.strip().upper()

    if ot == "LIMIT":
        if price is None:
            raise ValidationError("Price is required for LIMIT orders.")
        try:
            p = Decimal(str(price))
        except InvalidOperation:
            raise ValidationError(f"Invalid price '{price}'. Must be a positive number.")
        if p <= 0:
            raise ValidationError(f"Price must be greater than zero, got {p}.")
        return p

    # MARKET / STOP_MARKET — price not applicable
    if price is not None:
        raise ValidationError(f"Price should not be provided for {ot} orders.")
    return None


def validate_stop_price(stop_price: str | float | None, order_type: str) -> Decimal | None:
    """Validate stopPrice — required only for STOP_MARKET orders."""
    ot = order_type.strip().upper()
    if ot == "STOP_MARKET":
        if stop_price is None:
            raise ValidationError("--stop-price is required for STOP_MARKET orders.")
        try:
            sp = Decimal(str(stop_price))
        except InvalidOperation:
            raise ValidationError(f"Invalid stop price '{stop_price}'. Must be a positive number.")
        if sp <= 0:
            raise ValidationError(f"Stop price must be greater than zero, got {sp}.")
        return sp
    return None
