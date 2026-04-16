# Binance Futures Trading Bot

CLI tool for trading on Binance Futures Testnet (USDT-M). Uses httpx for API calls (no python-binance), typer for CLI, rich for pretty output.

## Setup

1. Go to https://testnet.binancefuture.com and sign up
2. Generate API key + secret from account settings
3. Copy `.env.example` to `.env`:
   ```
   BINANCE_API_KEY=your_key_here
   BINANCE_API_SECRET=your_secret_here
   BINANCE_BASE_URL=https://testnet.binancefuture.com
   ```
4. Install stuff:
   ```
   pip install -r requirements.txt
   ```

## Commands

### Market Order
```
python cli.py market BTCUSDT BUY 0.01
python cli.py market ETHUSDT SELL 0.5
```
Executes immediately at whatever price is currently available.

### Limit Order
```
python cli.py limit BTCUSDT BUY 0.01 45000.00
python cli.py limit ETHUSDT SELL 0.1 2500.00
```
Waits until price hits your target. If it never does, order just sits there.

### TWAP (Time-Weighted Average Price)
```
python cli.py twap BTCUSDT BUY 0.1
python cli.py twap ETHUSDT SELL 1.0 --slices 10 --interval 60
```
Splits big orders into chunks spread out over time so you don't accidentally tank the price with a huge market buy. Each slice is a market order.

## Arguments

| Arg | Description |
|-----|-------------|
| SYMBOL | Trading pair, e.g. BTCUSDT, ETHUSDT, etc |
| SIDE | BUY or SELL |
| QUANTITY | How much to buy/sell |
| PRICE | Target price (limit orders only) |
| --slices | How many pieces to split TWAP into (2-20, default 5) |
| --interval | Seconds between TWAP slices (default 30) |

## Validation

- Symbol must be uppercase, match pattern like BTCUSDT, ETHUSDT
- Quantity must be > 0
- Limit orders need price > 0
- TWAP slices must be between 2 and 20

## What's the difference?

- **Market**: instant execution, whatever price is there
- **Limit**: set your price, wait for it
- **TWAP**: big order? don't blast the market, split it up

## Logs

JSON logs get written to `logs/trading_bot.log`. Looks like this:
```json
{"asctime": "2026-04-16 20:23:12,733", "levelname": "INFO", "name": "trading_bot", "message": "Market order request", "params": {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quantity": 0.01}}
```

Every request and response gets logged, so you can debug if something goes wrong.

## Tech Stack

- **httpx** - for making HTTP requests to Binance API
- **typer** - CLI framework
- **rich** - makes the terminal output look nice with colored tables
- **pydantic-settings** - reads config from .env
- **python-json-logger** - structured JSON logging

## Gotchas

- This is for testnet only (https://testnet.binancefuture.com)
- Not validating against Binance's LOT_SIZE filter because testnet is lenient
- TWAP uses MARKET orders for each slice, not limit
- All orders are "one-way mode" (not hedge mode)
- RecvWindow is not set, so it uses Binance default (5 seconds I think)

## Common Errors

- "Mandatory parameter 'timestamp' was missing" - signature wasn't in query string (fixed now but if you see it, check how signed requests are being sent)
- "API error: Limit price can't be lower than X" - price too far from current market
- "Slices must be between 2 and 20" - TWAP slice count out of range

## What's Missing (for now)

- No cancel order command
- No position/query commands
- No stop-loss/take-profit
- No OCO orders
- No testnet-specific rate limit handling
- No auto-retry on network failures

## Troubleshooting

If you get weird errors, check:
1. .env file has correct API key/secret
2. API key has permission for futures trading
3. Testnet URL is correct
4. Check logs/trading_bot.log for request/response details

## Example Output

```
+------------------------------- Order Request -------------------------------+
|                                                                             |
|    Symbol      BTCUSDT                                                      |
|    Side        BUY                                                          |
|    Quantity    0.01                                                         |
|                                                                             |
+-----------------------------------------------------------------------------+
+------------------------------ Order Response -------------------------------+
|                                                                             |
|    Order ID    13040027234                                                  |
|    Status      NEW                                                          |
|    Executed    0.0000                                                       |
|    Symbol      BTCUSDT                                                     |
|                                                                             |
+-----------------------------------------------------------------------------+
Success! Order placed.
```