"""
Order placement logic.

This layer sits between the CLI and the raw BinanceClient.
It validates inputs, constructs the correct payload per order type,
calls the client, and returns a normalised result dict.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logger
from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = setup_logger("trading_bot.orders")


@dataclass
class OrderRequest:
    """Validated, normalised representation of an order before submission."""

    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    stop_price: Decimal | None = None
    time_in_force: str = "GTC"

    def to_api_params(self) -> dict[str, Any]:
        """Convert to the flat dict expected by BinanceClient.place_order."""
        params: dict[str, Any] = {
            "symbol": self.symbol,
            "side": self.side,
            "type": self.order_type,
            "quantity": str(self.quantity),
        }
        if self.order_type == "LIMIT":
            params["price"] = str(self.price)
            params["timeInForce"] = self.time_in_force
        if self.order_type == "STOP_MARKET" and self.stop_price:
            params["stopPrice"] = str(self.stop_price)
        return params


@dataclass
class OrderResult:
    """Normalised response returned to the CLI layer."""

    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    price: str
    raw: dict = field(repr=False, default_factory=dict)

    @classmethod
    def from_response(cls, data: dict) -> "OrderResult":
        return cls(
            order_id=data.get("orderId", 0),
            symbol=data.get("symbol", ""),
            side=data.get("side", ""),
            order_type=data.get("type", ""),
            status=data.get("status", ""),
            orig_qty=data.get("origQty", "0"),
            executed_qty=data.get("executedQty", "0"),
            avg_price=data.get("avgPrice", "0") or data.get("price", "0"),
            price=data.get("price", "0"),
            raw=data,
        )


def build_order_request(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> OrderRequest:
    """
    Validate all user inputs and return a ready-to-submit OrderRequest.

    Raises:
        ValidationError: if any parameter is invalid.
    """
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    qty = validate_quantity(quantity)
    prc = validate_price(price, order_type)
    stp = validate_stop_price(stop_price, order_type)

    return OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=qty,
        price=prc,
        stop_price=stp,
    )


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> OrderResult:
    """
    High-level entry point: validate → build request → submit → return result.

    Raises:
        ValidationError: on bad inputs.
        BinanceAPIError: on API-level rejections.
        requests.RequestException: on network failures.
    """
    logger.debug(
        "build_order_request called: symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )
    order_req = build_order_request(symbol, side, order_type, quantity, price, stop_price)
    params = order_req.to_api_params()

    logger.debug("Submitting order params: %s", params)
    try:
        response = client.place_order(**params)
    except BinanceAPIError:
        logger.error(
            "API rejected order: symbol=%s side=%s type=%s qty=%s price=%s",
            symbol, side, order_type, quantity, price,
        )
        raise
    except Exception:
        logger.exception("Unexpected error while placing order.")
        raise

    result = OrderResult.from_response(response)
    logger.info(
        "Order result: orderId=%s status=%s executedQty=%s avgPrice=%s",
        result.order_id, result.status, result.executed_qty, result.avg_price,
    )
    return result
