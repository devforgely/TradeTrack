<script setup lang="ts">
import { ChartLine } from 'lucide-vue-next'
import PageHeader from '@/components/shared/PageHeader.vue'
import PlaceholderView from '@/components/shared/PlaceholderView.vue'
import { Button } from '@/components/ui/button'
</script>

<template>
  <div class="flex flex-col gap-6">
    <PageHeader title="Backtesting" :icon="ChartLine" />
    <PlaceholderView
      title="Strategy Backtesting"
      description="Replay historical market data against your strategies to measure performance, drawdown, and risk before going live."
      :icon="ChartLine"
      icon-class="bg-emerald-500/10 text-emerald-500 size-20"
    >
      <Button class="mt-8 shadow-lg shadow-primary/20">Run Backtest</Button>
    </PlaceholderView>
  </div>
</template>
