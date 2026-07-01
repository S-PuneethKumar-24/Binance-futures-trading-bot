"""
Input validation for order requests. Kept separate from the CLI so it can
be reused (tests, future API layer, etc.) without dragging argparse in.
"""

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


class ValidationError(Exception):
    """Raised when user-supplied order parameters are invalid."""
    pass


def validate_symbol(symbol: str) -> str:
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol cannot be empty.")

    symbol = symbol.strip().upper()

    if not symbol.isalnum():
        raise ValidationError(f"Symbol '{symbol}' looks malformed (alphanumeric only).")

    if len(symbol) < 5:
        raise ValidationError(f"Symbol '{symbol}' is too short to be a valid futures pair.")

    return symbol


def validate_side(side: str) -> str:
    side = (side or "").strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = (order_type or "").strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'.")
    return order_type


def validate_quantity(quantity) -> float:
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")

    if qty <= 0:
        raise ValidationError("Quantity must be greater than 0.")

    return qty


def validate_price(price, order_type: str):
    """Price is required for LIMIT / STOP_LIMIT, ignored for MARKET."""
    if order_type == "MARKET":
        return None

    if price is None:
        raise ValidationError(f"Price is required for {order_type} orders.")

    try:
        price_val = float(price)
    except (TypeError, ValueError):
        raise ValidationError(f"Price must be a number, got '{price}'.")

    if price_val <= 0:
        raise ValidationError("Price must be greater than 0.")

    return price_val


def validate_stop_price(stop_price, order_type: str):
    if order_type != "STOP_LIMIT":
        return None

    if stop_price is None:
        raise ValidationError("Stop price is required for STOP_LIMIT orders.")

    try:
        stop_val = float(stop_price)
    except (TypeError, ValueError):
        raise ValidationError(f"Stop price must be a number, got '{stop_price}'.")

    if stop_val <= 0:
        raise ValidationError("Stop price must be greater than 0.")

    return stop_val


def validate_order_params(symbol, side, order_type, quantity, price=None, stop_price=None):
    """
    Runs all validators and returns a clean dict of normalized params.
    Raises ValidationError on the first problem found.
    """
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_side(side)
    clean_type = validate_order_type(order_type)
    clean_qty = validate_quantity(quantity)
    clean_price = validate_price(price, clean_type)
    clean_stop = validate_stop_price(stop_price, clean_type)

    return {
        "symbol": clean_symbol,
        "side": clean_side,
        "order_type": clean_type,
        "quantity": clean_qty,
        "price": clean_price,
        "stop_price": clean_stop,
    }
