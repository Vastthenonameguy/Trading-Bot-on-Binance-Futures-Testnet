# Binance Futures Testnet — Trading Bot

A clean, modular Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Low-level REST client (HMAC signing, error handling)
│   ├── orders.py          # Order logic & typed dataclasses (OrderRequest / OrderResult)
│   ├── validators.py      # Input validation (symbol, side, type, quantity, price)
│   └── logging_config.py  # Structured logging — DEBUG to file, WARNING+ to stderr
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Sample log file from testnet runs
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Visit <https://testnet.binancefuture.com> and log in with a GitHub account
2. Click **API Key** in the top-right menu → **Generate Key**
3. Save the API Key and Secret (the secret is shown only once)

> Testnet accounts are pre-funded with paper USDT — no real money involved.

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt   # only needs: requests
```

Python 3.8 or newer required.

### 3. Set Credentials

**Option A — environment variables (recommended):**

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

**Option B — inline flags (shown below in examples).**

---

## How to Run

### Market Order

```bash
python cli.py place \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

### Limit Order

```bash
python cli.py place \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 70000
```

### Stop-Market Order *(bonus 3rd order type)*

```bash
python cli.py place \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 65000
```

### With explicit credentials & debug logging

```bash
python cli.py \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET \
  --log-level DEBUG \
  place --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
```

### Help

```bash
python cli.py --help
python cli.py place --help
```

---

## Sample Terminal Output

```
  ╔══════════════════════════════════════════════╗
  ║   Binance Futures Testnet  ·  Trading Bot    ║
  ╚══════════════════════════════════════════════╝

Order Request
──────────────────────────────────────────────────
  Symbol    : BTCUSDT
  Side      : BUY
  Type      : MARKET
  Quantity  : 0.001
──────────────────────────────────────────────────

Order Response
──────────────────────────────────────────────────
  Order ID     : 4751839201
  Symbol       : BTCUSDT
  Side         : BUY
  Type         : MARKET
  Status       : FILLED
  Orig Qty     : 0.001
  Executed Qty : 0.001
  Avg Price    : 67842.30000
──────────────────────────────────────────────────

✓  Order placed successfully!
```

---

## Logging

All API activity is logged to `logs/trading_bot.log`.

| Handler | Level | Purpose |
|---------|-------|---------|
| File    | DEBUG | Full request params, response bodies, info, errors |
| Console (stderr) | WARNING | Only warnings and errors — keeps stdout clean |

Sample log lines:
```
2025-06-10T14:02:11 | INFO     | trading_bot.orders | Order confirmed: orderId=4751839201 status=FILLED executedQty=0.001 avgPrice=67842.30
2025-06-10T14:11:27 | WARNING  | trading_bot.cli    | Validation error: Invalid side 'LONG': must be one of ['BUY', 'SELL'].
2025-06-10T14:12:55 | ERROR    | trading_bot.client | Binance API error: code=-2019 msg=Margin is insufficient.
```

---

## Validation & Error Handling

| Scenario | Behaviour |
|---|---|
| Invalid side (e.g. `LONG`) | `ValidationError` raised before any API call |
| Missing price for LIMIT | `ValidationError` with descriptive message |
| Missing stop-price for STOP_MARKET | `ValidationError` |
| Negative or zero quantity/price | `ValidationError` |
| Binance API error (e.g. insufficient margin) | Displays `[code]: message`, logged as ERROR |
| Network failure | `ConnectionError` caught, user-friendly message |
| Request timeout | `TimeoutError` caught, user-friendly message |
| Non-JSON response | Logged, HTTP status raised |

---

## Assumptions

- Targets **USDT-M Futures Testnet only** (`https://testnet.binancefuture.com`)
- Quantity precision must match the symbol's lot-size filter on Binance (e.g. BTCUSDT minimum is 0.001)
- `timeInForce` defaults to `GTC` for LIMIT orders; override with `--tif IOC` or `--tif FOK`
- No pre-order balance checks — Binance returns a clear error if margin is insufficient
- Signatures use server-synced timestamps; if your system clock is far off, add an `recvWindow` param to `client.py`

---

## Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP calls to Binance REST API |

Everything else uses Python standard library: `hmac`, `hashlib`, `argparse`, `decimal`, `logging`, `dataclasses`.
