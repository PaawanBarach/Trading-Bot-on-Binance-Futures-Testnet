# Commands & Usage

## Setup First

```bash
# 1. Create virtual env (optional but recommended)
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# 2. Install deps
pip install -r requirements.txt

# 3. Configure your keys
cp .env.example .env
# Edit .env with your Binance Testnet API key and secret
```

## All Commands

### Market Order

Executes immediately at current market price.

```bash
python cli.py market BTCUSDT BUY 0.01
python cli.py market ETHUSDT SELL 0.5
```

### Limit Order

Executes when price reaches your target.

```bash
python cli.py limit BTCUSDT BUY 0.01 45000.00
python cli.py limit ETHUSDT SELL 0.1 3000.50
```

### TWAP Order

Splits a large order into multiple slices over time to reduce market impact.

```bash
# Default: 5 slices, 30 seconds apart
python cli.py twap BTCUSDT BUY 0.1

# Custom slices and interval
python cli.py twap ETHUSDT SELL 1.0 --slices 10 --interval 60
```

## Common Options

| Flag | Description | Default |
|------|-------------|---------|
| --slices | Number of TWAP slices | 5 |
| --interval | Seconds between slices | 30 |

## Running from Anywhere

Add the trading_bot folder to your PATH, or just run from the folder:

```bash
cd /path/to/trading_bot
python cli.py market BTCUSDT BUY 0.01
```

## Need Help?

```bash
python cli.py --help
python cli.py market --help
python cli.py limit --help
python cli.py twap --help
```
