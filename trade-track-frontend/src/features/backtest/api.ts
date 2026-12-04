import { request } from '@/api/client'
import type {
  BacktestResponse,
  MarketSymbol,
  StrategyCatalog,
  StrategyPreset,
} from '@/features/backtest/types'

export function fetchCatalog() {
  return request<StrategyCatalog>('/strategy/catalog')
}

export function fetchPresets() {
  return request<{ categories: string[]; presets: StrategyPreset[] }>('/strategy/presets')
}

export function fetchSymbols(query: string) {
  const params = new URLSearchParams({ q: query })
  return request<{ symbols: MarketSymbol[] }>(`/market/symbols?${params}`)
}

export function runBacktest(input: {
  script: string
  symbol: string
  start: string
  end: string
  capital: number
  positionSize: number
}) {
  return request<BacktestResponse>('/backtests/run', {
    method: 'POST',
    body: JSON.stringify({
      script: input.script,
      symbol: input.symbol,
      start: input.start,
      end: input.end,
      capital: input.capital,
      position_size_pct: input.positionSize,
    }),
  })
}
