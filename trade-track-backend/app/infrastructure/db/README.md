# Market database

Postgres holds every instrument the backtest can trade, and the daily prices for those instruments. `schema.sql` is the definition. `connection.py` applies it on startup.

One row in `instruments` is one listing on one venue. `NVDA` on Nasdaq and `BTCUSDT` on Binance are both rows in that table. A table below it exists only when that kind of listing has contract terms the shared row does not. Prices for every asset class go in `bars`.

## instruments

The tradable thing a backtest selects. `venue` is the listing venue (`XNYS`, `XNAS`, `ARCX`, `TXSE`, `binance`), and `symbol` is the ticker there. Together they are unique.

`asset_class` says how it trades: equity, ETF, mutual fund, bond, option, future, continuous future, CFD, forex, commodity spot, crypto spot, or crypto perpetual. `currency` is the currency the price is quoted in. `calendar` chooses the annualization factor (`us_equity` is 252 sessions, `crypto_24_7` is 365). `name`, `figi`, `sector`, `industry`, and `listed_on` identify the listing when a ticker changes or a search is for the company rather than the symbol. `status` is `TRADING` or `DELISTED`. `first_bar` and `last_bar` are the dates of the stored daily candles.

Stocks, ETFs, and mutual funds need no further table. A fund's daily NAV is stored as a candle whose open, high, and low equal the close.

## pair_listings

Base and quote for a pair: forex (`EUR`/`USD`), crypto spot (`BTC`/`USDT`), and commodity spot (`XAU`/`USD`). The backtest display for these rows is `base/quote`.

## perpetual_contracts

A crypto perpetual: the same base and quote as a spot pair, plus how often funding is charged. Funding itself is not a candle.

## bond_issues

Coupon, maturity, payment frequency, and day-count convention for one bond. Clean price still lives in `bars`.

## option_contracts

One listed contract: the underlying instrument, expiry, strike, call or put, American or European style, and the multiplier. `underlying_id` points at another row in `instruments`, usually the stock.

## future_contracts

Root, contract multiplier, and tick size. `expiry` is set for a dated contract such as `CLZ26` and empty for a continuous series such as `CL1`.

## cfd_contracts

A broker contract for difference. `instruments.venue` is the broker. `contract_size` is the units per contract, and `underlying_id` points at the listed instrument the CFD tracks when that instrument is also stored.

## bars

Daily (or other) open, high, low, close, and volume for every asset class. The key is the instrument, the timeframe, and the bar open time. Volume is whatever that venue reports: shares, base-asset quantity, or contracts. A mutual-fund NAV uses `0` for volume.

The backtest reads this table by symbol and date range. It does not branch by asset class.

## adjustments

Corporate actions that change the price series. `kind` is `split`, `dividend`, or `roll`. `ex_date` is when the price starts trading without the action. `factor` scales older prices, and `cash` is the dividend per share when there is one. Raw candles stay in `bars`. A total-return backtest applies these rows on top.
