# Binance Futures Testnet Trading Bot

A clean, modular Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

## Features

- Place **MARKET**, **LIMIT**, and **STOP_MARKET** orders
- Supports **BUY** and **SELL** sides
- Full input validation with descriptive error messages
- Structured logging to file (rotating) and console
- Layered architecture: CLI → orders → client
- Zero external dependencies beyond `requests`

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order building and placement logic
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Rotating file + console logger setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   ├── market_order.log   # Sample MARKET order log
│   └── limit_order.log    # Sample LIMIT order log
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Navigate to **API Key** tab → generate a key pair
4. Copy your **API Key** and **Secret Key**

### 2. Clone / Download the Project

```bash
git clone <your-repo-url>
cd trading_bot
```

### 3. Create a Virtual Environment (recommended)

```bash
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Set Credentials

**Option A — Environment variables (recommended):**

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

**Option B — Pass as CLI flags:**

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET ...
```

---

## How to Run

### Place a MARKET order

```bash
# BUY 0.001 BTC at market price
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.01 ETH at market price
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a LIMIT order

```bash
# Sell 0.001 BTC when price hits 98000
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 98000

# Buy 0.01 ETH at a limit of 3200
python cli.py --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.01 --price 3200
```

### Place a STOP_MARKET order (bonus order type)

```bash
# Stop-market BUY triggered at 105000
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 105000
```

### Help

```bash
python cli.py --help
```

---

## Sample Output

```
────────────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────────
  Symbol        : BTCUSDT
  Side          : BUY
  Order Type    : MARKET
  Quantity      : 0.001

────────────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────────────
  Order ID      : 3851290471
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 96847.30

  ✅  Order placed successfully!
────────────────────────────────────────────────────────────
```

---

## Logging

All activity is written to `logs/trading_bot.log` automatically.

- **File log**: DEBUG level — full request/response details, signatures redacted in display only
- **Console**: INFO level — concise status messages
- **Rotation**: 5 MB max per file, 3 backup files kept

To view live logs:

```bash
tail -f logs/trading_bot.log
```

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing credentials | Prints guidance and exits with code 1 |
| Invalid symbol/side/type | ValidationError with clear message, exits code 2 |
| LIMIT order without `--price` | ValidationError, exits code 2 |
| STOP_MARKET without `--stop-price` | ValidationError, exits code 2 |
| Binance API rejection | Prints API error code + message, exits code 3 |
| Network timeout / failure | Prints error, exits code 4 |

---

## Assumptions

- The bot targets **USDT-M Futures Testnet** only (`https://testnet.binancefuture.com`).
- Quantity and price precision must comply with the symbol's exchange filters (e.g., `LOT_SIZE`, `PRICE_FILTER`). The testnet is generally lenient; on mainnet you would need to round to the symbol's `stepSize`/`tickSize`.
- `timeInForce` defaults to `GTC` (Good Till Cancelled) for LIMIT orders.
- No order management (cancel, query history) is included — this is a placement-only tool.

---

## Requirements

- Python 3.8+
- `requests` library (see `requirements.txt`)
