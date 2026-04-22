#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
Market buy:
    python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

Limit sell:
    python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

Stop-Market sell (bonus 3rd order type):
    python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 65000

Credentials can be supplied as flags or environment variables:
    BINANCE_API_KEY, BINANCE_API_SECRET
"""
from __future__ import annotations

import argparse
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import setup_logging, get_logger
from bot.orders import build_order_request, execute_order
from bot.validators import ValidationError

# ── terminal colour helpers (graceful fallback) ──────────────────────────────
_COLOUR = sys.stdout.isatty()


def _c(code: str, text: str) -> str:
    return f"[{code}m{text}[0m" if _COLOUR else text


def green(t: str) -> str:  return _c("32;1", t)
def red(t: str) -> str:    return _c("31;1", t)
def cyan(t: str) -> str:   return _c("36;1", t)
def bold(t: str) -> str:   return _c("1", t)
def dim(t: str) -> str:    return _c("2", t)


BANNER = textwrap.dedent("""
  ╬══════════════════════════════════════════════╬
  ║   Binance Futures Testnet  ·  Trading Bot    ║
  ╩══════════════════════════════════════════════╩
""")

SEP = dim("─" * 50)


# ── argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """            Examples:
              Market buy   : python cli.py place --symbol BTCUSDT --side BUY  --type MARKET     --quantity 0.001
              Limit sell   : python cli.py place --symbol BTCUSDT --side SELL --type LIMIT       --quantity 0.001 --price 70000
              Stop-Market  : python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 65000

            Env vars (alternative to flags):
              BINANCE_API_KEY      your testnet API key
              BINANCE_API_SECRET   your testnet API secret
            """
        ),
    )

    parser.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY", ""),
        metavar="KEY",
        help="Testnet API key (or set BINANCE_API_KEY).",
    )
    parser.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET", ""),
        metavar="SECRET",
        help="Testnet API secret (or set BINANCE_API_SECRET).",
    )
    parser.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        metavar="URL",
        help="Testnet base URL.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Log file verbosity (default: INFO).",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    place = sub.add_parser("place", help="Place a new futures order.")
    place.add_argument("--symbol",     required=True, metavar="SYM",
                       help="Trading pair, e.g. BTCUSDT.")
    place.add_argument("--side",       required=True, choices=["BUY", "SELL"],
                       help="Order direction.")
    place.add_argument("--type",       dest="order_type", required=True,
                       choices=["MARKET", "LIMIT", "STOP_MARKET"],
                       help="Order type.")
    place.add_argument("--quantity",   required=True, metavar="QTY",
                       help="Base asset quantity.")
    place.add_argument("--price",      default=None, metavar="PRC",
                       help="Limit price (required for LIMIT).")
    place.add_argument("--stop-price", default=None, metavar="STP",
                       help="Stop trigger price (required for STOP_MARKET).")
    place.add_argument("--tif",        default="GTC",
                       choices=["GTC", "IOC", "FOK"],
                       help="Time-in-force for LIMIT orders (default: GTC).")

    return parser


# ── command handler ───────────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace, logger) -> int:
    # 1. Validate inputs
    try:
        req = build_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.tif,
        )
    except ValidationError as exc:
        print(red(f"✗  Validation error: {exc}"))
        logger.warning("Validation error: %s", exc)
        return 1

    # 2. Print request summary
    print(bold("Order Request"))
    print(SEP)
    print(req.summary())
    print(SEP)
    print()

    # 3. Send order
    client = BinanceFuturesClient(
        api_key=args.api_key,
        api_secret=args.api_secret,
        base_url=args.base_url,
    )

    try:
        result = execute_order(client, req)
    except BinanceAPIError as exc:
        print(red(f"✗  Binance API error [{exc.code}]: {exc.msg}"))
        logger.error("Binance API error: code=%s msg=%s", exc.code, exc.msg)
        return 1
    except ConnectionError as exc:
        print(red(f"✗  Network error: {exc}"))
        return 1
    except TimeoutError as exc:
        print(red(f"✗  Timeout: {exc}"))
        return 1
    except Exception as exc:
        print(red(f"✗  Unexpected error: {exc}"))
        logger.exception("Unexpected error during order placement.")
        return 1

    # 4. Print response
    print(bold("Order Response"))
    print(SEP)
    print(result.summary())
    print(SEP)
    print()
    print(green("✓  Order placed successfully!"))
    return 0


# ── entry point ───────────────────────────────────────────────────────────────

def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    setup_logging(args.log_level)
    logger = get_logger("cli")

    print(cyan(BANNER))

    if not args.api_key or not args.api_secret:
        print(red("✗  API credentials missing."))
        print("   Provide via --api-key/--api-secret or BINANCE_API_KEY/BINANCE_API_SECRET env vars.")
        return 1

    if args.command == "place":
        return cmd_place(args, logger)

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
