import time
from typing import Any

import typer

from .client import BinanceClient
from .logging_config import get_logger


def place_market(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
) -> dict[str, Any]:
    logger = get_logger()
    params = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }
    logger.info("Market order request", extra={"params": params})
    response = client.request("POST", "/fapi/v1/order", params=params, signed=True)
    logger.info("Market order response", extra={"response": response})
    return response


def place_limit(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
) -> dict[str, Any]:
    logger = get_logger()
    params = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "timeInForce": "GTC",
        "quantity": quantity,
        "price": price,
    }
    logger.info("Limit order request", extra={"params": params})
    response = client.request("POST", "/fapi/v1/order", params=params, signed=True)
    logger.info("Limit order response", extra={"response": response})
    return response


def place_twap(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    slices: int,
    interval_seconds: int,
) -> list[dict[str, Any]]:
    logger = get_logger()
    slice_qty = round(quantity / slices, 3)
    responses = []

    for i in range(1, slices + 1):
        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": slice_qty,
        }
        logger.info(f"TWAP slice {i}/{slices} request", extra={"params": params})
        response = client.request("POST", "/fapi/v1/order", params=params, signed=True)
        logger.info(f"TWAP slice {i}/{slices} response", extra={"response": response})
        responses.append(response)

        if i < slices:
            typer.echo(f"Slice {i}/{slices} placed — waiting {interval_seconds}s...")
            time.sleep(interval_seconds)

    return responses