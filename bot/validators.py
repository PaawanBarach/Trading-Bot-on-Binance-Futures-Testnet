import re

import typer


def validate_symbol(symbol: str) -> str:
    symbol = symbol.upper()
    if not re.match(r"^[A-Z]{2,10}USDT$", symbol):
        raise typer.BadParameter("Symbol must match pattern like BTCUSDT, ETHUSDT, etc.")
    return symbol


def validate_quantity(qty: float) -> float:
    if qty <= 0:
        raise typer.BadParameter("Quantity must be greater than 0")
    return qty


def validate_price(price: float | None, order_type: str) -> float | None:
    if order_type == "LIMIT":
        if price is None:
            raise typer.BadParameter("Price is required for LIMIT orders")
        if price <= 0:
            raise typer.BadParameter("Price must be greater than 0")
    return price


def validate_slices(slices: int) -> int:
    if slices < 2 or slices > 20:
        raise typer.BadParameter("Slices must be between 2 and 20")
    return slices