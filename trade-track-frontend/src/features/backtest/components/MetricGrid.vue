<script setup lang="ts">
import type { BacktestMetrics } from '@/features/backtest/types'

defineProps<{
  metrics: BacktestMetrics | null
}>()

const fields: Array<{
  key: keyof BacktestMetrics
  label: string
  kind: 'percent' | 'number' | 'count'
}> = [
  { key: 'total_return', label: 'Total Return', kind: 'percent' },
  { key: 'sharpe_ratio', label: 'Sharpe Ratio', kind: 'number' },
  { key: 'max_drawdown', label: 'Max Drawdown', kind: 'percent' },
  { key: 'win_rate', label: 'Win Rate', kind: 'percent' },
  { key: 'profit_factor', label: 'Profit Factor', kind: 'number' },
  { key: 'cagr', label: 'CAGR', kind: 'percent' },
  { key: 'volatility', label: 'Volatility', kind: 'percent' },
  { key: 'exposure', label: 'Exposure', kind: 'percent' },
  { key: 'trades', label: 'Trades', kind: 'count' },
  { key: 'win', label: 'Win', kind: 'count' },
  { key: 'loss', label: 'Loss', kind: 'count' },
  { key: 'avg_win', label: 'Avg Win', kind: 'percent' },
]

function text(value: number | null, kind: 'percent' | 'number' | 'count') {
  if (value == null || Number.isNaN(value)) return '—'
  if (kind === 'count') return String(value)
  if (kind === 'percent') return `${value > 0 ? '+' : ''}${value.toFixed(2)}%`
  return value.toFixed(2)
}

function tone(key: keyof BacktestMetrics, value: number | null) {
  if (value == null) return ''
  if (key === 'total_return' || key === 'cagr' || key === 'avg_win' || key === 'max_drawdown') {
    return value > 0 ? 'text-green-500' : value < 0 ? 'text-red-500' : ''
  }
  return ''
}
</script>

<template>
  <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
    <div v-for="field in fields" :key="field.key" class="rounded-xl bg-card px-3 py-3 ring-1 ring-foreground/10">
      <p class="text-xs text-muted-foreground">{{ field.label }}</p>
      <p class="mt-1 text-lg font-semibold tabular-nums" :class="metrics ? tone(field.key, metrics[field.key]) : ''">
        {{ metrics ? text(metrics[field.key], field.kind) : '—' }}
      </p>
    </div>
  </div>
</template>
