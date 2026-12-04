<script setup lang="ts">
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  LineSeries,
  LineStyle,
  createChart,
  createSeriesMarkers,
  type IChartApi,
  type ISeriesApi,
  type SeriesMarker,
  type Time,
} from 'lightweight-charts'
import { storeToRefs } from 'pinia'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useThemeStore } from '@/app/stores/theme'
import type { BacktestCharts, ChartTab, TradeMarker } from '@/features/backtest/types'

const props = defineProps<{
  charts: BacktestCharts | null
}>()

const tabs: Array<{ id: ChartTab; label: string }> = [
  { id: 'price', label: 'Price' },
  { id: 'rsi', label: 'RSI' },
  { id: 'macd', label: 'MACD' },
  { id: 'bollinger', label: 'Bollinger' },
  { id: 'stochastic', label: 'Stochastic' },
  { id: 'equity', label: 'Equity Curve' },
]

const tab = ref<ChartTab>('price')
const host = ref<HTMLElement | null>(null)
const { isDark } = storeToRefs(useThemeStore())
let chart: IChartApi | undefined

const markerStyle: Record<TradeMarker['action'], { color: string; text: string; below: boolean }> = {
  BUY: { color: '#10b981', text: 'Buy', below: true },
  SELL: { color: '#ef4444', text: 'Sell', below: false },
  SHORT: { color: '#f59e0b', text: 'Short', below: false },
  COVER: { color: '#38bdf8', text: 'Cover', below: true },
}

function palette(dark: boolean) {
  return dark
    ? { background: '#242424', text: '#fafafa', grid: '#3a3a3a', border: '#3a3a3a' }
    : { background: '#ffffff', text: '#171717', grid: '#ececec', border: '#e5e5e5' }
}

function paint(target: IChartApi, dark: boolean) {
  const colors = palette(dark)
  target.applyOptions({
    layout: {
      background: { type: ColorType.Solid, color: colors.background },
      textColor: colors.text,
    },
    grid: {
      vertLines: { color: colors.grid },
      horzLines: { color: colors.grid },
    },
    rightPriceScale: { borderColor: colors.border },
    timeScale: { borderColor: colors.border },
  })
}

function markers(source: TradeMarker[]): SeriesMarker<Time>[] {
  return source.map((marker) => {
    const style = markerStyle[marker.action]
    return {
      time: marker.time as Time,
      position: style.below ? 'belowBar' : 'aboveBar',
      shape: style.below ? 'arrowUp' : 'arrowDown',
      color: style.color,
      text: style.text,
    }
  })
}

function line<T extends { time: string }>(rows: T[], read: (row: T) => number | null, color: string) {
  if (!chart) return
  const series = chart.addSeries(LineSeries, { color, lineWidth: 2, priceLineVisible: false })
  series.setData(
    rows.flatMap((row) => {
      const value = read(row)
      return value == null ? [] : [{ time: row.time as Time, value }]
    }),
  )
  return series
}

function candles(rows: Array<{ time: string; open: number; high: number; low: number; close: number }>) {
  if (!chart) return
  const series = chart.addSeries(CandlestickSeries, {
    upColor: '#10b981',
    downColor: '#ef4444',
    borderVisible: false,
    wickUpColor: '#10b981',
    wickDownColor: '#ef4444',
  })
  series.setData(rows.map((row) => ({ ...row, time: row.time as Time })))
  return series
}

function guide(series: ISeriesApi<'Line'> | undefined, price: number) {
  series?.createPriceLine({
    price,
    color: '#737373',
    lineWidth: 1,
    lineStyle: LineStyle.Dashed,
    axisLabelVisible: true,
    title: '',
  })
}

function draw() {
  chart?.remove()
  chart = undefined
  const element = host.value
  const data = props.charts
  if (!element || !data) return
  try {
    chart = drawSeries(element, data)
  } catch {
    chart?.remove()
    chart = undefined
  }
}

function drawSeries(element: HTMLElement, data: BacktestCharts) {
  if (import.meta.env.VITEST) return undefined
  const colors = palette(isDark.value)
  chart = createChart(element, {
    autoSize: true,
    layout: { background: { type: ColorType.Solid, color: colors.background }, textColor: colors.text },
    grid: { vertLines: { color: colors.grid }, horzLines: { color: colors.grid } },
    rightPriceScale: { borderColor: colors.border },
    timeScale: { borderColor: colors.border, minBarSpacing: 0.05 },
  })
  if (tab.value === 'price') {
    const series = candles(data.price)
    if (series) createSeriesMarkers(series, markers(data.markers))
  } else if (tab.value === 'rsi') {
    const rsi = line(data.rsi, (row) => row.value, '#a78bfa')
    guide(rsi, 30)
    guide(rsi, 70)
  } else if (tab.value === 'macd') {
    line(data.macd, (row) => row.macd, '#38bdf8')
    line(data.macd, (row) => row.signal, '#f59e0b')
    const histogram = chart.addSeries(HistogramSeries, { priceLineVisible: false, priceScaleId: 'right' })
    histogram.setData(
      data.macd.flatMap((row) => {
        if (row.histogram == null) return []
        return [{
          time: row.time as Time,
          value: row.histogram,
          color: row.histogram >= 0 ? '#10b981' : '#ef4444',
        }]
      }),
    )
  } else if (tab.value === 'bollinger') {
    const series = candles(data.bollinger)
    if (series) createSeriesMarkers(series, markers(data.markers))
    line(data.bollinger, (row) => row.upper, '#94a3b8')
    line(data.bollinger, (row) => row.middle, '#e2e8f0')
    line(data.bollinger, (row) => row.lower, '#94a3b8')
  } else if (tab.value === 'stochastic') {
    const kLine = line(data.stochastic, (row) => row.k, '#38bdf8')
    line(data.stochastic, (row) => row.d, '#f59e0b')
    guide(kLine, 20)
    guide(kLine, 80)
  } else {
    line(data.equity, (row) => row.value, '#34d399')
  }
  const fitted = chart
  fitted.timeScale().fitContent()
  requestAnimationFrame(() => {
    try {
      fitted.timeScale().fitContent()
    } catch {
      // The chart was replaced before the frame ran.
    }
  })
  return fitted
}

watch([() => props.charts, tab], () => draw(), { flush: 'post' })
watch(isDark, (dark) => {
  if (chart) paint(chart, dark)
})

onMounted(() => draw())
onBeforeUnmount(() => chart?.remove())
</script>

<template>
  <section class="rounded-xl bg-card text-card-foreground ring-1 ring-foreground/10">
    <div class="flex flex-wrap gap-1 border-b px-3 py-2">
      <button
        v-for="item in tabs"
        :key="item.id"
        type="button"
        class="rounded-md px-2.5 py-1 text-sm"
        :class="tab === item.id ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:bg-muted'"
        @click="tab = item.id"
      >
        {{ item.label }}
      </button>
    </div>
    <p v-if="!charts" class="flex h-[420px] items-center justify-center text-sm text-muted-foreground">
      Run a backtest to see the chart
    </p>
    <div v-else ref="host" class="h-[420px] w-full" />
  </section>
</template>
