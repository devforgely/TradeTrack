export interface CatalogFunction {
  name: string
  group: string
  signature: string
  description: string
  detail: string
  params: Array<{
    name: string
    type: string
    default: number
    min: number | null
    max: number | null
  }>
}

export interface StrategyCatalog {
  syntax: string
  groups: string[]
  functions: CatalogFunction[]
  actions: Array<{ name: string; description: string; detail: string }>
  concepts: Array<{ title: string; body: string }>
}

export interface StrategyPreset {
  id: string
  name: string
  description: string
  category: string
  script: string
}

export interface MarketSymbol {
  venue: string
  symbol: string
  display: string
  name: string | null
  asset_class: string
  currency: string
  calendar: string
  status: string
  figi: string | null
  sector: string | null
  industry: string | null
  listed_on: string | null
  base_asset: string | null
  quote_asset: string | null
  first_bar: string | null
  last_bar: string | null
}

export interface BacktestMetrics {
  total_return: number | null
  sharpe_ratio: number | null
  max_drawdown: number | null
  win_rate: number | null
  profit_factor: number | null
  cagr: number | null
  volatility: number | null
  exposure: number | null
  trades: number
  win: number
  loss: number
  avg_win: number | null
}

export interface PriceBar {
  time: string
  open: number
  high: number
  low: number
  close: number
}

export interface TradeMarker {
  time: string
  action: 'BUY' | 'SELL' | 'SHORT' | 'COVER'
  price: number
}

export interface LinePoint {
  time: string
  value: number | null
}

export interface MacdPoint {
  time: string
  macd: number | null
  signal: number | null
  histogram: number | null
}

export interface BollingerBar extends PriceBar {
  upper: number | null
  middle: number | null
  lower: number | null
}

export interface StochPoint {
  time: string
  k: number | null
  d: number | null
}

export interface BacktestCharts {
  price: PriceBar[]
  markers: TradeMarker[]
  rsi: LinePoint[]
  macd: MacdPoint[]
  bollinger: BollingerBar[]
  stochastic: StochPoint[]
  equity: LinePoint[]
}

export interface BacktestResponse {
  metrics: BacktestMetrics
  charts: BacktestCharts
}

export type ChartTab = 'price' | 'rsi' | 'macd' | 'bollinger' | 'stochastic' | 'equity'

export const SMA_CROSSOVER = `# SMA Crossover
IF SMA(20) > SMA(50) THEN BUY
IF SMA(20) < SMA(50) THEN SELL
STOPLOSS 5%
TAKEPROFIT 10%
`
