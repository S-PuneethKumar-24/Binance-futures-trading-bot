"""
Thin wrapper around python-binance's Client, scoped to USDT-M Futures
Testnet. Keeps all Binance-specific plumbing (auth, base URL, error
translation) in one place so orders.py and cli.py don't need to know
anything about the underlying SDK.
"""

import os

from binance import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from bot.logging_config import setup_logger

logger = setup_logger(__name__)

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised for anything that goes wrong talking to Binance (auth, network, API errors)."""
    pass


class FuturesTestnetClient:
    """
    Wraps python-binance's Client, pinned to the Futures Testnet.
    Credentials are read from env vars BINANCE_API_KEY / BINANCE_API_SECRET
    unless passed explicitly.
    """

    def __init__(self, api_key: str = None, api_secret: str = None):
        self.api_key = api_key or os.getenv("BINANCE_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET")

        if not self.api_key or not self.api_secret:
            raise BinanceClientError(
                "Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET "
                "(env vars or a .env file) before running the bot."
            )

        try:
            self.client = Client(self.api_key, self.api_secret, testnet=True, ping=False)
            # python-binance sometimes still needs this set explicitly for futures endpoints
            self.client.FUTURES_URL = TESTNET_BASE_URL + "/fapi"
            logger.info("Initialized Binance Futures Testnet client.")
        except Exception as exc:
            logger.error(f"Failed to initialize Binance client: {exc}")
            raise BinanceClientError(f"Could not initialize client: {exc}") from exc

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float,
                     price: float = None, stop_price: float = None):
        """
        Places an order on Futures Testnet. Returns the raw response dict
        from Binance on success. Raises BinanceClientError on failure.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type if order_type != "STOP_LIMIT" else "STOP",
            "quantity": quantity,
        }

        if order_type in ("LIMIT", "STOP_LIMIT"):
            params["price"] = price
            params["timeInForce"] = "GTC"

        if order_type == "STOP_LIMIT":
            params["stopPrice"] = stop_price

        logger.info(f"Sending order request: {params}")

        try:
            response = self.client.futures_create_order(**params)
            logger.info(f"Order response: {response}")
            return response

        except BinanceAPIException as exc:
            # Binance rejected the request (bad symbol, insufficient balance, etc.)
            logger.error(f"Binance API error placing order {params}: {exc}")
            raise BinanceClientError(f"Binance API error: {exc.message} (code {exc.code})") from exc

        except BinanceRequestException as exc:
            # malformed request on our end
            logger.error(f"Binance request error placing order {params}: {exc}")
            raise BinanceClientError(f"Request error: {exc}") from exc

        except Exception as exc:
            # network issues, timeouts, DNS, etc.
            logger.error(f"Unexpected error placing order {params}: {exc}")
            raise BinanceClientError(f"Network or unexpected error: {exc}") from exc

    def get_symbol_price(self, symbol: str):
        """Convenience helper, not required by the core task but useful for sanity checks."""
        try:
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            return float(ticker["price"])
        except Exception as exc:
            logger.error(f"Failed to fetch price for {symbol}: {exc}")
            raise BinanceClientError(f"Could not fetch price for {symbol}: {exc}") from exc
