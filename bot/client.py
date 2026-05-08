"""
Binance Futures Testnet REST client.

Handles authentication (HMAC-SHA256 signatures), request signing,
and low-level HTTP communication. No business logic here.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"

logger = setup_logger("trading_bot.client")


class BinanceAPIError(Exception):
    """Wraps an error response from the Binance REST API."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.

    Responsibilities:
    - Sign every private request with HMAC-SHA256.
    - Attach the API-Key header.
    - Raise BinanceAPIError on non-2xx responses or error payloads.
    - Log every outgoing request and incoming response at DEBUG level.
    """

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (base_url=%s)", BASE_URL)


    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Append a timestamp and HMAC-SHA256 signature to *params*."""
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        signature = hmac.new(self._api_secret, query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request and return the parsed JSON payload.

        Raises:
            BinanceAPIError: on Binance-level error responses.
            requests.RequestException: on network failures.
        """
        url = f"{BASE_URL}{path}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.debug("→ %s %s  params=%s", method.upper(), path, params)

        try:
            response = self._session.request(
                method,
                url,
                params=params if method.upper() == "GET" else None,
                data=params if method.upper() == "POST" else None,
                timeout=self._timeout,
            )
        except requests.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise
        except requests.Timeout:
            logger.error("Request timed out after %s seconds.", self._timeout)
            raise

        logger.debug(
            "← %s %s  status=%s  body=%s",
            method.upper(),
            path,
            response.status_code,
            response.text[:500],
        )

        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            raise

        # Binance returns errors as JSON with a "code" field (negative integer)
        if isinstance(data, dict) and data.get("code", 0) < 0:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        response.raise_for_status()
        return data


    def get_exchange_info(self) -> dict:
        """Fetch exchange info (symbol rules, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> dict:
        """Fetch account information (balances, positions)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **kwargs: Any) -> dict:
        """
        Place a futures order.

        Accepted kwargs mirror the Binance /fapi/v1/order endpoint:
        symbol, side, type, quantity, price, timeInForce, stopPrice, etc.
        """
        params = dict(kwargs)   

        logger.info(
            "Placing order: symbol=%s side=%s type=%s qty=%s price=%s",
            params.get("symbol"),
            params.get("side"),
            params.get("type"),          
            params.get("quantity"),
            params.get("price", "N/A"),
        )
        result = self._request("POST", "/fapi/v1/order", params=params, signed=True)
        logger.info(
            "Order placed successfully. orderId=%s status=%s",
            result.get("orderId"),
            result.get("status"),
        )
        return result

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query a specific order by ID."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )
