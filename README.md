# Trading Bot — Binance Futures Testnet (USDT-M)

A small CLI tool to place MARKET, LIMIT, and STOP_LIMIT orders on Binance
Futures Testnet. Built with `python-binance`, structured so the CLI, order
logic, validation, and API client are all separate and independently
testable.

## Project structure

```
trading_bot/
  bot/
    __init__.py
    client.py         # wraps python-binance, pinned to futures testnet
    orders.py          # validates + places orders, formats results
    validators.py       # standalone input validation, no CLI dependency
    logging_config.py   # shared logger, writes to logs/trading_bot.log
  cli.py               # argparse entry point
  requirements.txt
  README.md
```

## Setup

### 1. Create a Binance Futures Testnet account

- Go to https://testnet.binancefuture.com
- Log in with GitHub (no separate registration needed)
- Once logged in, go to **API Key** in the account menu and generate a key/secret pair
- Note: testnet accounts and balances reset periodically — if orders start
  failing with balance errors, check your testnet dashboard and top up the
  mock USDT balance (there's a faucet button on the site).

### 2. Clone and install

```bash
git clone <your-repo-url>
cd trading_bot
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure credentials

Create a `.env` file in the project root:

```
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
```

`.env` is loaded automatically via `python-dotenv` when `cli.py` runs. Never
commit this file — it's already in `.gitignore`.

### 4. Run

```bash
# Market order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit order
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

# Stop-limit order (bonus order type)
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 64000 --stop-price 64500
```

Each run prints a request summary and either the order response
(`orderId`, `status`, `executedQty`, `avgPrice`) or a failure reason.
Everything is also written to `logs/trading_bot.log`.

### 5. Generate the required log files

Run one MARKET and one LIMIT order against your own testnet account (as
above). `logs/trading_bot.log` will contain both request and response for
each — that log file is what should go in your submission alongside the
code. If you want separate files per order type for the deliverable, just
copy the relevant lines out, or `mv logs/trading_bot.log` between runs.

## CLI reference

| Flag | Required | Notes |
|---|---|---|
| `--symbol` | yes | e.g. `BTCUSDT` |
| `--side` | yes | `BUY` or `SELL` |
| `--type` | yes | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | yes | must be > 0 |
| `--price` | for LIMIT/STOP_LIMIT | limit price |
| `--stop-price` | for STOP_LIMIT | trigger price |

## Error handling

- **Invalid input** (bad symbol, negative quantity, missing price on a
  LIMIT order, etc.) is caught in `validators.py` before any network call
  is made, and printed/logged as a validation failure.
- **API errors** (bad symbol on exchange, insufficient testnet balance,
  precision/lot-size errors) are caught around the `python-binance` call
  and surfaced with Binance's error code and message.
- **Network errors** (timeouts, DNS failures, connectivity issues) are
  caught separately and reported without a stack trace dump to the user;
  full detail goes to the log file.
- The CLI never crashes with an unhandled traceback — every path ends in
  either a printed success summary or a printed failure reason, with a
  non-zero exit code on failure (useful if you're scripting around this).

## Assumptions

- This targets **USDT-M Futures** only (not Coin-M, not Spot).
- `STOP_LIMIT` is implemented as a `STOP` order type on Binance Futures
  (limit price + stop trigger price), which is the futures equivalent of a
  spot stop-limit order.
- Orders use `GTC` (Good-Til-Cancelled) time-in-force for LIMIT and
  STOP_LIMIT orders — this isn't currently exposed as a CLI flag since it
  wasn't in the requirements, but it's an easy addition in `client.py` if
  needed.
- Quantity and price precision/step size validation is left to Binance's
  own API response (it will reject with a clear error, e.g.
  "Precision is over the maximum defined for this asset") rather than
  duplicating exchange-specific `LOT_SIZE` filter logic client-side. This
  keeps validation logic simple and avoids it going stale if Binance
  changes filter rules.
- No order cancellation / position management commands are included —
  scope was limited to placing orders per the task requirements.

## Known limitation

`python-binance`'s `Client` pings the **spot** testnet on initialization by
default. Since this bot only uses futures endpoints, that ping is disabled
(`ping=False` in `client.py`) so client startup doesn't depend on spot
testnet availability at all.
