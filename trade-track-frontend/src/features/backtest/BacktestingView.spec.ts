import { flushPromises, mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import BacktestingView from '@/features/backtest/BacktestingView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [{ path: '/backtesting', name: 'backtesting', component: BacktestingView }],
})

const catalog = {
  syntax: 'IF condition THEN BUY',
  groups: ['Moving Averages'],
  functions: [
    {
      name: 'SMA',
      group: 'Moving Averages',
      signature: 'SMA(period)',
      description: 'Simple Moving Average',
      detail: 'Average close.',
      params: [],
    },
  ],
  actions: [],
  concepts: [{ title: 'Total Return', body: 'Profit as a percentage.' }],
}

const presets = {
  categories: ['Trend', 'Mean Reversion', 'Momentum', 'Breakout', 'Multi-Indicator'],
  presets: [
    {
      id: 'sma-crossover',
      name: 'SMA Crossover',
      description: 'Moving average crossover - buy when fast crosses above slow',
      category: 'Trend',
      script: 'IF SMA(20) > SMA(50) THEN BUY',
    },
  ],
}

const symbol = {
  symbol: 'BTCUSDT',
  display: 'BTC/USDT',
  base_asset: 'BTC',
  quote_asset: 'USDT',
  first_bar: '2017-08-17',
  last_bar: '2026-11-28',
}

function json(body: unknown) {
  return Promise.resolve({
    ok: true,
    status: 200,
    json: async () => body,
  })
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('BacktestingView', () => {
  it('loads presets and runs a backtest', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      if (url.includes('/strategy/presets')) return json(presets)
      if (url.includes('/strategy/catalog')) return json(catalog)
      if (url.includes('/market/symbols')) return json({ symbols: [symbol] })
      if (url.includes('/backtests/run') && init?.method === 'POST') {
        return json({
          metrics: {
            total_return: 12.5,
            sharpe_ratio: 1.2,
            max_drawdown: -8,
            win_rate: 50,
            profit_factor: 1.4,
            cagr: 6,
            volatility: 15,
            exposure: 40,
            trades: 4,
            win: 2,
            loss: 2,
            avg_win: 3.5,
          },
          charts: {
            price: [{ time: '2024-01-01', open: 1, high: 2, low: 1, close: 2 }],
            markers: [],
            rsi: [{ time: '2024-01-01', value: 55 }],
            macd: [{ time: '2024-01-01', macd: 1, signal: 0.5, histogram: 0.5 }],
            bollinger: [{ time: '2024-01-01', open: 1, high: 2, low: 1, close: 2, upper: 3, middle: 2, lower: 1 }],
            stochastic: [{ time: '2024-01-01', k: 20, d: 18 }],
            equity: [{ time: '2024-01-01', value: 10000 }],
          },
        })
      }
      return json({})
    })
    vi.stubGlobal('fetch', fetchMock)

    await router.push('/backtesting')
    await router.isReady()
    const wrapper = mount(BacktestingView, {
      global: { plugins: [createPinia(), router] },
    })
    await flushPromises()

    expect(wrapper.text()).toContain('Backtesting')
    expect(wrapper.text()).toContain('Run Backtest')
    expect(wrapper.text()).toContain('Total Return')
    expect(wrapper.text()).toContain('2017-08-17 to 2026-11-28')

    await wrapper.get('[data-testid="run-backtest"]').trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('+12.50%')
    expect(wrapper.text()).toContain('Sharpe Ratio')
    expect(wrapper.text()).toContain('Equity Curve')
  })
})
