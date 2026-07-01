"""
Order placement logic. This is the layer between the CLI and the raw
Binance client -- it validates input, calls the client, and formats
results in a shape the CLI can print cleanly.
"""

from bot.client import FuturesTestnetClient, BinanceClientError
from bot.validators import validate_order_params, ValidationError
from bot.logging_config import setup_logger

logger = setup_logger(__name__)


class OrderResult:
    """Simple container for a completed (or failed) order attempt."""

    def __init__(self, success: bool, request: dict, response: dict = None, error: str = None):
        self.success = success
        self.request = request
        self.response = response or {}
        self.error = error

    def summary(self) -> str:
        lines = []
        lines.append("=" * 50)
        lines.append("ORDER REQUEST")
        lines.append("=" * 50)
        for key, value in self.request.items():
            if value is not None:
                lines.append(f"  {key:<12}: {value}")

        lines.append("-" * 50)

        if self.success:
            lines.append("ORDER RESPONSE")
            lines.append("-" * 50)
            lines.append(f"  orderId     : {self.response.get('orderId')}")
            lines.append(f"  status      : {self.response.get('status')}")
            lines.append(f"  executedQty : {self.response.get('executedQty')}")
            avg_price = self.response.get("avgPrice")
            if avg_price is not None:
                lines.append(f"  avgPrice    : {avg_price}")
            lines.append("-" * 50)
            lines.append("RESULT: SUCCESS")
        else:
            lines.append("RESULT: FAILED")
            lines.append(f"  reason: {self.error}")

        lines.append("=" * 50)
        return "\n".join(lines)


def place_order(client: FuturesTestnetClient, symbol, side, order_type, quantity,
                 price=None, stop_price=None) -> OrderResult:
    """
    Validates inputs, places the order via the client, and returns an
    OrderResult regardless of outcome (never raises -- caller just checks
    .success).
    """
    try:
        clean = validate_order_params(symbol, side, order_type, quantity, price, stop_price)
    except ValidationError as exc:
        logger.warning(f"Validation failed: {exc}")
        return OrderResult(
            success=False,
            request={"symbol": symbol, "side": side, "order_type": order_type,
                      "quantity": quantity, "price": price, "stop_price": stop_price},
            error=str(exc),
        )

    request_summary = {
        "symbol": clean["symbol"],
        "side": clean["side"],
        "order_type": clean["order_type"],
        "quantity": clean["quantity"],
        "price": clean["price"],
        "stop_price": clean["stop_price"],
    }

    try:
        response = client.place_order(
            symbol=clean["symbol"],
            side=clean["side"],
            order_type=clean["order_type"],
            quantity=clean["quantity"],
            price=clean["price"],
            stop_price=clean["stop_price"],
        )
        return OrderResult(success=True, request=request_summary, response=response)

    except BinanceClientError as exc:
        logger.error(f"Order placement failed: {exc}")
        return OrderResult(success=False, request=request_summary, error=str(exc))
