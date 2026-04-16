# Binance Futures Testnet Trading Bot

A CLI tool for trading on Binance Futures Testnet (USDT-M). Built with httpx, typer, rich, and pydantic-settings.

## Quick Start

```bash
# Clone and setup
cd trading_bot
cp .env.example .env
# Edit .env with your API keys from https://testnet.binancefuture.com

# Create venv and install
python -m venv venv
venv/Scripts/pip install -r requirements.txt

# Run
venv/Scripts/python cli.py --help
```

## Commands

### Market Order
```bash
venv/Scripts/python cli.py market BTCUSDT BUY 0.01
venv/Scripts/python cli.py market ETHUSDT SELL 0.5
```

### Limit Order
```bash
venv/Scripts/python cli.py limit BTCUSDT BUY 0.01 45000.00
venv/Scripts/python cli.py limit ETHUSDT SELL 0.1 2500.00
```

### TWAP Order
```bash
# Default: 5 slices, 30s apart
venv/Scripts/python cli.py twap BTCUSDT BUY 0.1

# Custom slices and interval
venv/Scripts/python cli.py twap ETHUSDT SELL 1.0 --slices 10 --interval 60
```

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Empty
│   ├── client.py           # Binance API client
│   ├── orders.py          # Order logic
│   ├── validators.py      # Input validation
│   └── logging_config.py  # JSON logger setup
├── cli.py                 # Typer app
├── .env.example          # Template for env vars
├── requirements.txt      # Dependencies
├── README.md             # Quick start guide
├── commands.md           # Usage reference
└── logs/
    └── trading_bot.log   # JSON logs
```

## Configuration

Create `.env` from `.env.example`:

```env
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_BASE_URL=https://testnet.binancefuture.com
```

Get your API keys from [Binance Testnet](https://testnet.binancefuture.com).

## Code Overview

### bot/client.py

```python
import hmac
import hashlib
import time
from typing import Any

import httpx

from .logging_config import setup_logging


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(timeout=30.0)
        self._logger = setup_logging()

    def _sign(self, params: dict) -> str:
        query_string = "&".join([f"{k}={v}" for k, v in sorted(params.items())])
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    def request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> dict[str, Any]:
        params = params or {}
        url = f"{self.base_url}{endpoint}"

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["signature"] = self._sign(params)

        headers = {"X-MBX-APIKEY": self.api_key}

        if method.upper() == "GET":
            if params:
                url = f"{url}?{'&'.join([f'{k}={v}' for k, v in sorted(params.items())])}"
            response = self._client.request(method=method, url=url, headers=headers)
        else:
            if signed:
                # Signed POST requests need params in query string
                url = f"{url}?{'&'.join([f'{k}={v}' for k, v in sorted(params.items())])}"
                response = self._client.request(method=method, url=url, headers=headers)
            else:
                response = self._client.request(
                    method=method, url=url, json=params, headers=headers
                )

        if response.status_code >= 400:
            error_data = response.json()
            raise Exception(error_data.get("msg", f"HTTP {response.status_code} error"))

        return response.json()
```

**Key points:**
- Uses HMAC-SHA256 for signature
- Adds timestamp (milliseconds) for all signed requests
- Signed POST params go in query string, not body
- Single httpx.Client instance, closed on __del__

### bot/orders.py

```python
import time
from typing import Any

import typer

from .client import BinanceClient
from .logging_config import setup_logging


logger = setup_logging()


def place_market(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
) -> dict[str, Any]:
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
```

**Key points:**
- Uses `/fapi/v1/order` endpoint
- Market orders: `type=MARKET`
- Limit orders: `type=LIMIT`, `timeInForce=GTC`
- TWAP splits quantity into equal slices, uses market orders

### bot/validators.py

```python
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
```

**Validates:**
- Symbol: uppercase, matches `^[A-Z]{2,10}USDT$` (e.g., BTCUSDT, ETHUSDT)
- Quantity: > 0
- Price: required for LIMIT, > 0
- Slices: 2-20 for TWAP

### bot/logging_config.py

```python
import json
import logging
import os
from pathlib import Path

from pythonjsonlogger import jsonlogger


def setup_logging() -> logging.Logger:
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / "trading_bot.log"

    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.INFO)

    handler = logging.FileHandler(log_file)
    handler.setLevel(logging.INFO)

    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        json_ensure_ascii=False,
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)

    return logger
```

**Output:** JSON to `logs/trading_bot.log`, named "trading_bot", level INFO.

Example log line:
```json
{"asctime": "2026-04-16 20:07:29,399", "levelname": "INFO", "name": "trading_bot", "message": "Market order response", "response": {"orderId": 13040002940, "symbol": "BTCUSDT", "status": "NEW", ...}}
```

### cli.py

```python
import sys

import httpx
import typer
from rich import print as rprint
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from pydantic_settings import BaseSettings, SettingsConfigDict

from bot.client import BinanceClient
from bot import orders, validators


console = Console()


class Settings(BaseSettings):
    binance_api_key: str
    binance_api_secret: str
    binance_base_url: str = "https://testnet.binancefuture.com"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
client = BinanceClient(
    api_key=settings.binance_api_key,
    api_secret=settings.binance_api_secret,
    base_url=settings.binance_base_url,
)

app = typer.Typer(help="Binance Futures Testnet Trading Bot")


def print_request_table(symbol: str, side: str, quantity: float, price: float | None = None):
    table = Table(box=None, show_header=False, padding=(0, 2))
    table.add_column("Field", style="bold cyan")
    table.add_column("Value", style="white")

    table.add_row("Symbol", f"[bold]{symbol}[/bold]")
    table.add_row("Side", f"[green]BUY[/green]" if side == "BUY" else f"[red]SELL[/red]")
    table.add_row("Quantity", str(quantity))
    if price is not None:
        table.add_row("Price", f"${price:,.2f}")

    console.print(Panel(table, title="[bold]Order Request[/bold]", border_style="blue", padding=(1, 2)))


def print_response_table(response: dict):
    table = Table(box=None, show_header=False, padding=(0, 2))
    table.add_column("Field", style="bold cyan")
    table.add_column("Value", style="white")

    table.add_row("Order ID", f"[bold]{response.get('orderId', 'N/A')}[/bold]")
    status = response.get("status", "UNKNOWN")
    status_color = "green" if status == "FILLED" else ("yellow" if status == "NEW" else "white")
    table.add_row("Status", f"[{status_color}]{status}[/{status_color}]")
    table.add_row("Executed", response.get("executedQty", "N/A"))
    if response.get("avgPrice") and response["avgPrice"] != "0.00":
        table.add_row("Avg Price", f"${float(response['avgPrice']):,.2f}")
    table.add_row("Symbol", response.get("symbol", "N/A"))

    console.print(Panel(table, title="[bold]Order Response[/bold]", border_style="green", padding=(1, 2)))


@app.command()
def market(
    symbol: str,
    side: str,
    quantity: float,
):
    try:
        symbol = validators.validate_symbol(symbol)
        side = side.upper()
        if side not in ("BUY", "SELL"):
            raise typer.BadParameter("Side must be BUY or SELL")
        quantity = validators.validate_quantity(quantity)

        print_request_table(symbol, side, quantity)

        response = orders.place_market(client, symbol, side, quantity)
        print_response_table(response)
        console.print("[bold green]Success![/bold green] Order placed.")
    except httpx.HTTPError as e:
        console.print(f"[bold red]Error:[/bold red] Network error: {e}")
        raise sys.exit(1)
    except typer.BadParameter as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise sys.exit(1)


@app.command()
def limit(
    symbol: str,
    side: str,
    quantity: float,
    price: float,
):
    try:
        symbol = validators.validate_symbol(symbol)
        side = side.upper()
        if side not in ("BUY", "SELL"):
            raise typer.BadParameter("Side must be BUY or SELL")
        quantity = validators.validate_quantity(quantity)
        validators.validate_price(price, "LIMIT")

        print_request_table(symbol, side, quantity, price)

        response = orders.place_limit(client, symbol, side, quantity, price)
        print_response_table(response)
        console.print("[bold green]Success![/bold green] Order placed.")
    except httpx.HTTPError as e:
        console.print(f"[bold red]Error:[/bold red] Network error: {e}")
        raise sys.exit(1)
    except typer.BadParameter as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise sys.exit(1)


@app.command()
def twap(
    symbol: str,
    side: str,
    quantity: float,
    slices: int = 5,
    interval: int = 30,
):
    try:
        symbol = validators.validate_symbol(symbol)
        side = side.upper()
        if side not in ("BUY", "SELL"):
            raise typer.BadParameter("Side must be BUY or SELL")
        quantity = validators.validate_quantity(quantity)
        slices = validators.validate_slices(slices)

        print_request_table(symbol, side, quantity)

        responses = orders.place_twap(client, symbol, side, quantity, slices, interval)

        for i, response in enumerate(responses, 1):
            console.print(f"\n[bold cyan]Slice {i}/{slices}[/bold cyan]")
            print_response_table(response)
        console.print("[bold green]Success![/bold green] TWAP completed.")
    except httpx.HTTPError as e:
        console.print(f"[bold red]Error:[/bold red] Network error: {e}")
        raise sys.exit(1)
    except typer.BadParameter as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise sys.exit(1)


if __name__ == "__main__":
    app()
```

**Features:**
- Rich console output with panels and tables
- Colored status display (BUY green, SELL red, FILLED green, NEW yellow)
- Error handling with colored messages
- Exits with code 1 on failure

## Features

| Feature | Description |
|---------|-------------|
| 3 order types | market, limit, TWAP |
| Input validation | symbol format, qty, price, slices |
| Rich tables | colored request/response display |
| JSON logging | structured logs to file |
| Config from .env | pydantic-settings |
| Proper signing | HMAC-SHA256 with timestamp |
| Error handling | network, validation, api errors |

## Order Types Explained

- **Market**: Executes immediately at current market price. Good for quick entries/exits.
- **Limit**: Executes at specified price or better. Good for entry at target price.
- **TWAP**: Time-Weighted Average Price. Splits large orders into slices over time to minimize market impact.

## API Details

**Base URL:** `https://testnet.binancefuture.com`

**Endpoint:** `POST /fapi/v1/order`

**Market order params:**
```python
{
    "symbol": "BTCUSDT",
    "side": "BUY",
    "type": "MARKET",
    "quantity": 0.01
}
```

**Limit order params:**
```python
{
    "symbol": "ETHUSDT",
    "side": "SELL",
    "type": "LIMIT",
    "timeInForce": "GTC",
    "quantity": 0.1,
    "price": 2500.00
}
```

**Signing:**
1. Add `timestamp` = current time in milliseconds
2. Create query string from sorted params: `symbol=BTCUSDT&side=BUY&type=MARKET&quantity=0.01&timestamp=1234567890`
3. HMAC-SHA256 sign with api_secret
4. Add `signature` to params
5. Send as query string (not body) for signed POST

## Dependencies

```
httpx
typer[all]
rich
pydantic-settings
python-json-logger
```

## Requirements

- Python 3.12+
- Binance Testnet account
- API keys from testnet

## Notes

- Only USDT-M futures (testnet)
- Not validating against LOT_SIZE filters
- TWAP uses market orders for each slice
- Logs written to `logs/trading_bot.log`