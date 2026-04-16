# Binance Futures Trading Bot

CLI tool for trading on Binance Futures Testnet (USDT-M).

## Quick Start

1. Sign up at https://testnet.binancefuture.com
2. Get your API keys from the account settings
3. Copy `.env.example` to `.env` and fill in your keys
4. Install deps:
   ```
   pip install -r requirements.txt
   ```

## Commands

```bash
# Market order - executes right now at current price
python cli.py market BTCUSDT BUY 0.01

# Limit order - executes when price hits your target
python cli.py limit ETHUSDT SELL 0.1 2500.00

# TWAP - splits big orders into chunks over time
python cli.py twap BTCUSDT BUY 0.1 --slices 5 --interval 30
```

### Args

| Arg | What it does |
|-----|--------------|
| SYMBOL | Pair like BTCUSDT, ETHUSDT |
| SIDE | BUY or SELL |
| QUANTITY | How much |
| PRICE | Target price (for limit orders) |
| --slices | TWAP chunks (2-20, default 5) |
| --interval | Seconds between TWAP slices (default 30) |

## What's the difference?

- **Market** - just buy/sell right now at whatever price is there
- **Limit** - wait until price hits what you want
- **TWAP** - big order? split it up over time so you don't move the market

## Logs

JSON logs go to `logs/trading_bot.log` if you need to debug something.

## Notes

- Only works with USDT-M futures (testnet)
- Not validating against Binance's LOT_SIZE filter since it's testnet
- TWAP just uses market orders for each slice
