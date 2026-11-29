import type {
  BacktestResponse,
  MarketSymbol,
  StrategyCatalog,
  StrategyPreset,
} from '@/types/strategy'

const baseUrl = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:5205'

export class ApiError extends Error {
  status: number
  body: unknown

  constructor(message: string, status: number, body: unknown) {
    super(message)
    this.status = status
    this.body = body
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...init?.headers,
    },
  })
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    const record = body as { detail?: unknown; errors?: Array<{ message?: string }> }
    const detail = typeof record.detail === 'string' ? record.detail : record.errors?.[0]?.message
    throw new ApiError(detail || response.statusText, response.status, body)
  }
  return body as T
}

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
