CREATE TABLE IF NOT EXISTS instruments (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    venue text NOT NULL,
    symbol text NOT NULL,
    asset_class text NOT NULL,
    currency text NOT NULL,
    name text,
    figi text,
    sector text,
    industry text,
    listed_on date,
    calendar text NOT NULL,
    status text NOT NULL,
    first_bar date,
    last_bar date,
    UNIQUE (venue, symbol),
    CHECK (asset_class IN (
        'equity', 'etf', 'mutual_fund', 'bond',
        'option', 'future', 'future_continuous', 'cfd',
        'forex', 'commodity_spot', 'crypto_spot', 'crypto_perpetual'
    ))
);

CREATE INDEX IF NOT EXISTS instruments_symbol_idx ON instruments (symbol);

CREATE TABLE IF NOT EXISTS pair_listings (
    instrument_id bigint PRIMARY KEY REFERENCES instruments (id),
    base_asset text NOT NULL,
    quote_asset text NOT NULL
);

CREATE TABLE IF NOT EXISTS perpetual_contracts (
    instrument_id bigint PRIMARY KEY REFERENCES instruments (id),
    base_asset text NOT NULL,
    quote_asset text NOT NULL,
    funding_interval interval NOT NULL
);

CREATE TABLE IF NOT EXISTS bond_issues (
    instrument_id bigint PRIMARY KEY REFERENCES instruments (id),
    coupon numeric,
    maturity date NOT NULL,
    frequency int,
    day_count text
);

CREATE TABLE IF NOT EXISTS option_contracts (
    instrument_id bigint PRIMARY KEY REFERENCES instruments (id),
    underlying_id bigint NOT NULL REFERENCES instruments (id),
    expiry date NOT NULL,
    strike numeric NOT NULL,
    right_side text NOT NULL,
    style text NOT NULL,
    multiplier numeric NOT NULL,
    CHECK (right_side IN ('call', 'put')),
    CHECK (style IN ('american', 'european'))
);

CREATE TABLE IF NOT EXISTS future_contracts (
    instrument_id bigint PRIMARY KEY REFERENCES instruments (id),
    root text NOT NULL,
    expiry date,
    multiplier numeric NOT NULL,
    tick_size numeric NOT NULL
);

CREATE TABLE IF NOT EXISTS cfd_contracts (
    instrument_id bigint PRIMARY KEY REFERENCES instruments (id),
    underlying_id bigint REFERENCES instruments (id),
    contract_size numeric NOT NULL
);

CREATE TABLE IF NOT EXISTS bars (
    instrument_id bigint NOT NULL REFERENCES instruments (id),
    timeframe text NOT NULL,
    open_time timestamptz NOT NULL,
    open numeric NOT NULL,
    high numeric NOT NULL,
    low numeric NOT NULL,
    close numeric NOT NULL,
    volume numeric NOT NULL DEFAULT 0,
    PRIMARY KEY (instrument_id, timeframe, open_time)
);

CREATE TABLE IF NOT EXISTS adjustments (
    instrument_id bigint NOT NULL REFERENCES instruments (id),
    ex_date date NOT NULL,
    kind text NOT NULL,
    factor numeric NOT NULL,
    cash numeric,
    PRIMARY KEY (instrument_id, ex_date, kind),
    CHECK (kind IN ('split', 'dividend', 'roll'))
);
