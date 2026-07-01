"""
CLI entry point for the trading bot.

Examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
"""

import argparse
import sys

from dotenv import load_dotenv

from bot.client import FuturesTestnetClient, BinanceClientError
from bot.orders import place_order
from bot.logging_config import setup_logger

load_dotenv()
logger = setup_logger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET / LIMIT / STOP_LIMIT orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, type=str.upper, choices=["BUY", "SELL"],
                         help="Order side")
    parser.add_argument("--type", required=True, dest="order_type", type=str.upper,
                         choices=["MARKET", "LIMIT", "STOP_LIMIT"],
                         help="Order type")
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument("--price", type=float, default=None,
                         help="Limit price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument("--stop-price", type=float, default=None,
                         help="Stop trigger price (required for STOP_LIMIT)")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    logger.info(f"CLI invoked with args: {vars(args)}")

    try:
        client = FuturesTestnetClient()
    except BinanceClientError as exc:
        print(f"[FAILED] Could not start client: {exc}")
        logger.error(f"Startup failed: {exc}")
        sys.exit(1)

    result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )

    print(result.summary())

    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
