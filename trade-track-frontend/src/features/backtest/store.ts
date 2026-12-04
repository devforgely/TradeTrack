import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ApiError } from '@/api/client'
import { fetchCatalog, fetchPresets, fetchSymbols, runBacktest } from '@/features/backtest/api'
import { SMA_CROSSOVER } from '@/features/backtest/sample-script'
import type { BacktestCharts, BacktestMetrics, MarketSymbol, StrategyCatalog, StrategyPreset } from '@/features/backtest/types'

function messageFrom(error: unknown) {
  if (error instanceof ApiError) {
    const body = error.body as { errors?: Array<{ line: number; message: string }> }
    if (body.errors?.length) {
      return body.errors.map((item) => `Line ${item.line}: ${item.message}`).join('\n')
    }
    return error.message
  }
  return error instanceof Error ? error.message : 'Something went wrong'
}

export const useBacktestStore = defineStore('backtest', () => {
  const script = ref(SMA_CROSSOVER)
  const presets = ref<StrategyPreset[]>([])
  const categories = ref<string[]>([])
  const catalog = ref<StrategyCatalog | null>(null)
  const symbols = ref<MarketSymbol[]>([])
  const symbol = ref<MarketSymbol | null>(null)
  const symbolQuery = ref('')
  const capital = ref(10000)
  const positionSize = ref(100)
  const startYear = ref(2017)
  const endYear = ref(new Date().getFullYear())
  const running = ref(false)
  const error = ref('')
  const metrics = ref<BacktestMetrics | null>(null)
  const charts = ref<BacktestCharts | null>(null)
  const docsOpen = ref(false)

  async function load() {
    const [presetResult, catalogResult] = await Promise.allSettled([fetchPresets(), fetchCatalog()])
    if (presetResult.status === 'fulfilled') {
      presets.value = presetResult.value.presets
      categories.value = presetResult.value.categories
      const opening = presetResult.value.presets.find((item) => item.id === 'sma-crossover')
      if (opening && script.value === SMA_CROSSOVER) script.value = opening.script
    }
    if (catalogResult.status === 'fulfilled') catalog.value = catalogResult.value
    try {
      const found = await fetchSymbols('BTC')
      const match = found.symbols.find((item) => item.symbol === 'BTCUSDT') ?? found.symbols[0]
      if (match) selectSymbol(match)
    } catch (caught) {
      error.value = messageFrom(caught)
    }
  }

  async function searchSymbols(query: string) {
    symbolQuery.value = query
    try {
      const found = await fetchSymbols(query)
      if (symbolQuery.value === query) symbols.value = found.symbols
    } catch (caught) {
      symbols.value = []
      error.value = messageFrom(caught)
    }
  }

  function selectSymbol(item: MarketSymbol) {
    symbol.value = item
    symbolQuery.value = item.display
    symbols.value = []
    if (item.first_bar) startYear.value = Number(item.first_bar.slice(0, 4))
    if (item.last_bar) endYear.value = Number(item.last_bar.slice(0, 4))
  }

  function applyPreset(preset: StrategyPreset) {
    script.value = preset.script
  }

  async function run() {
    if (!symbol.value) {
      error.value = 'Choose a symbol before running a backtest.'
      return
    }
    running.value = true
    error.value = ''
    try {
      const result = await runBacktest({
        script: script.value,
        symbol: symbol.value.display,
        start: `${startYear.value}-01-01`,
        end: `${endYear.value}-12-31`,
        capital: capital.value,
        positionSize: positionSize.value,
      })
      metrics.value = result.metrics
      charts.value = result.charts
    } catch (caught) {
      metrics.value = null
      charts.value = null
      error.value = messageFrom(caught)
    } finally {
      running.value = false
    }
  }

  return {
    script,
    presets,
    categories,
    catalog,
    symbols,
    symbol,
    symbolQuery,
    capital,
    positionSize,
    startYear,
    endYear,
    running,
    error,
    metrics,
    charts,
    docsOpen,
    load,
    searchSymbols,
    selectSymbol,
    applyPreset,
    run,
  }
})
