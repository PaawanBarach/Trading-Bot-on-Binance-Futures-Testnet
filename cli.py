import sys

import httpx
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from pydantic_settings import BaseSettings, SettingsConfigDict

from bot.client import BinanceClient, BinanceAPIError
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
    except httpx.NetworkError as e:
        console.print(f"[bold red]Error:[/bold red] Network error: {e}")
        raise sys.exit(1)
    except BinanceAPIError as e:
        console.print(f"[bold red]Error:[/bold red] API error: {e}")
        raise sys.exit(1)
    except typer.BadParameter as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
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
    except httpx.NetworkError as e:
        console.print(f"[bold red]Error:[/bold red] Network error: {e}")
        raise sys.exit(1)
    except BinanceAPIError as e:
        console.print(f"[bold red]Error:[/bold red] API error: {e}")
        raise sys.exit(1)
    except typer.BadParameter as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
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
    except httpx.NetworkError as e:
        console.print(f"[bold red]Error:[/bold red] Network error: {e}")
        raise sys.exit(1)
    except BinanceAPIError as e:
        console.print(f"[bold red]Error:[/bold red] API error: {e}")
        raise sys.exit(1)
    except typer.BadParameter as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] Validation: {e}")
        raise sys.exit(1)


if __name__ == "__main__":
    app()