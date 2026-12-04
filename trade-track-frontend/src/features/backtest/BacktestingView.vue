<script setup lang="ts">
import { onMounted } from 'vue'
import { ChartLine } from 'lucide-vue-next'
import DocsPanel from '@/features/backtest/components/DocsPanel.vue'
import MetricGrid from '@/features/backtest/components/MetricGrid.vue'
import PresetMenu from '@/features/backtest/components/PresetMenu.vue'
import ScriptEditor from '@/features/backtest/components/ScriptEditor.vue'
import StudyChart from '@/features/backtest/components/StudyChart.vue'
import PageHeader from '@/components/shared/PageHeader.vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { useBacktestStore } from '@/features/backtest/store'

const store = useBacktestStore()
let searchTimer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  void store.load()
})

function onSymbolInput(event: Event) {
  const value = (event.target as HTMLInputElement).value
  store.symbolQuery = value
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => {
    void store.searchSymbols(value)
  }, 200)
}
</script>

<template>
  <div class="flex flex-col gap-6">
    <PageHeader title="Backtesting" :icon="ChartLine">
      <template #actions>
        <Button type="button" data-testid="run-backtest" :disabled="store.running" @click="store.run()">
          {{ store.running ? 'Running…' : 'Run Backtest' }}
        </Button>
      </template>
    </PageHeader>

    <p v-if="store.error" class="whitespace-pre-wrap text-sm text-destructive">{{ store.error }}</p>
    <p v-else-if="!store.metrics" class="text-sm text-muted-foreground">Run a backtest to see metrics</p>

    <MetricGrid :metrics="store.metrics" />
    <StudyChart :charts="store.charts" />

    <div class="grid items-start gap-6 xl:grid-cols-[minmax(0,1.4fr)_22rem]">
      <Card class="overflow-visible">
        <CardHeader>
          <div class="flex items-center justify-between gap-3">
            <CardTitle>Strategy</CardTitle>
            <div class="flex gap-2">
              <PresetMenu :presets="store.presets" :categories="store.categories" @select="store.applyPreset" />
              <Button type="button" variant="outline" size="sm" @click="store.docsOpen = true">Docs</Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <ScriptEditor
            :model-value="store.script"
            :names="store.catalog?.functions.map((item) => item.name) ?? []"
            @update:model-value="store.script = $event"
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Backtest Config</CardTitle>
        </CardHeader>
        <CardContent class="flex flex-col gap-4">
          <label class="flex flex-col gap-1.5 text-sm">
            <span class="text-muted-foreground">Symbol</span>
            <Input
              :model-value="store.symbolQuery"
              placeholder="BTC/USDT"
              @input="onSymbolInput"
            />
            <div v-if="store.symbols.length" class="max-h-48 overflow-auto rounded-lg border">
              <button
                v-for="item in store.symbols"
                :key="item.symbol"
                type="button"
                class="block w-full px-3 py-2 text-left text-sm hover:bg-accent"
                @click="store.selectSymbol(item)"
              >
                {{ item.display }}
              </button>
            </div>
            <span v-if="store.symbol" class="text-xs text-muted-foreground">
              {{ store.symbol.first_bar ?? '—' }} to {{ store.symbol.last_bar ?? '—' }}
            </span>
            <span v-else class="text-xs text-muted-foreground">
              No market data yet. Start Postgres and run the backfill.
            </span>
          </label>
          <div class="grid grid-cols-2 gap-3">
            <label class="flex flex-col gap-1.5 text-sm">
              <span class="text-muted-foreground">From</span>
              <Input v-model.number="store.startYear" type="number" min="2000" />
            </label>
            <label class="flex flex-col gap-1.5 text-sm">
              <span class="text-muted-foreground">To</span>
              <Input v-model.number="store.endYear" type="number" min="2000" />
            </label>
          </div>
          <label class="flex flex-col gap-1.5 text-sm">
            <span class="text-muted-foreground">Capital ($)</span>
            <Input v-model.number="store.capital" type="number" min="1" />
          </label>
          <label class="flex flex-col gap-1.5 text-sm">
            <span class="text-muted-foreground">Position size (%)</span>
            <Input v-model.number="store.positionSize" type="number" min="1" max="100" />
          </label>
        </CardContent>
      </Card>
    </div>

    <DocsPanel v-if="store.docsOpen" :catalog="store.catalog" @close="store.docsOpen = false" />
  </div>
</template>
