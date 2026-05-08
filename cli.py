#!/usr/bin/env python3

from __future__ import annotations

import argparse
import os
import sys
import textwrap
from pathlib import Path


def _load_dotenv(path: Path = Path(".env")) -> None:
    if not path.is_file():
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)

_load_dotenv()


from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logger
from bot.orders import OrderResult, place_order
from bot.validators import ValidationError

logger = setup_logger("trading_bot.cli")

DIVIDER = "─" * 60


def _section(title: str) -> None:
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def print_request_summary(args: argparse.Namespace) -> None:
    _section("ORDER REQUEST SUMMARY")
    rows = [
        ("Symbol", args.symbol.upper()),
        ("Side", args.side.upper()),
        ("Order Type", args.type.upper()),
        ("Quantity", args.quantity),
    ]
    if args.price is not None:
        rows.append(("Price", args.price))
    if args.stop_price is not None:
        rows.append(("Stop Price", args.stop_price))
    for label, value in rows:
        print(f"  {label:<14}: {value}")


def print_order_result(result: OrderResult) -> None:
    _section("ORDER RESPONSE")
    rows = [
        ("Order ID", result.order_id),
        ("Symbol", result.symbol),
        ("Side", result.side),
        ("Type", result.order_type),
        ("Status", result.status),
        ("Orig Qty", result.orig_qty),
        ("Executed Qty", result.executed_qty),
        ("Avg Price", result.avg_price),
    ]
    if result.order_type == "LIMIT":
        rows.append(("Limit Price", result.price))
    for label, value in rows:
        print(f"  {label:<14}: {value}")


def print_success() -> None:
    print(f"\n   Order placed successfully!\n{DIVIDER}\n")


def print_failure(reason: str) -> None:
    print(f"\n   Order failed: {reason}\n{DIVIDER}\n", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=textwrap.dedent(
            """\
            Binance Futures Testnet — Order Placement CLI
            ─────────────────────────────────────────────
            Place MARKET, LIMIT, or STOP_MARKET orders on the USDT-M testnet.

            Credentials are loaded automatically from a .env file.
            Copy .env.example to .env and fill in your testnet API keys.
            """
        ),
        epilog=textwrap.dedent(
            """\
            Examples:
              python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
              python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3200
              python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 105000
            """
        ),
    )

    creds = parser.add_argument_group("credentials (override .env)")
    creds.add_argument("--api-key", default=None, help="Binance API key")
    creds.add_argument("--api-secret", default=None, help="Binance API secret")

    order = parser.add_argument_group("order parameters")
    order.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    order.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order side: BUY or SELL",
    )
    order.add_argument(
        "--type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    order.add_argument("--quantity", required=True, type=float, help="Order quantity (e.g. 0.001)")
    order.add_argument("--price", type=float, default=None, help="Limit price (required for LIMIT orders)")
    order.add_argument("--stop-price", type=float, default=None, dest="stop_price",
                       help="Stop trigger price (required for STOP_MARKET orders)")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    api_key = args.api_key or os.environ.get("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.environ.get("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        print_failure(
            "API credentials not found.\n"
            "  Create a .env file from .env.example and fill in your testnet keys,\n"
            "  or pass --api-key and --api-secret flags."
        )
        logger.error("Missing API credentials.")
        sys.exit(1)

    print_request_summary(args)

    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
        result = place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        print_failure(f"Validation error — {exc}")
        logger.error("Validation error: %s", exc)
        sys.exit(2)
    except BinanceAPIError as exc:
        print_failure(f"Binance API error {exc.code} — {exc.message}")
        logger.error("BinanceAPIError: code=%s msg=%s", exc.code, exc.message)
        sys.exit(3)
    except Exception as exc:
        print_failure(f"Unexpected error — {exc}")
        logger.exception("Unexpected error in CLI: %s", exc)
        sys.exit(4)

    print_order_result(result)
    print_success()


if __name__ == "__main__":
    main()